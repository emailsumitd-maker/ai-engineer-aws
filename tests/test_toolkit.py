import copy
import shutil
from pathlib import Path

import pytest
import yaml

from aie import costmodel
from aie.data_audit import audit_rows, read_rows
from aie.readiness import check_project, check_runbook, scan_secrets
from aie.scope import check_scope, load

ROOT = Path(__file__).resolve().parents[1]
SHEET = load(ROOT / "docs" / "scope_example.yaml")


# ---------- scoping sheet ---------------------------------------------------------------------
def test_the_example_sheet_is_complete():
    assert check_scope(SHEET) == {"errors": [], "warnings": []}


@pytest.mark.parametrize("mutate, expect", [
    (lambda s: s.pop("approver"), "approver: not filled in"),
    (lambda s: s.update(volume_per_day="a lot"), "must be a number"),
    (lambda s: s["success_metric"].update(target="much faster"), "needs a number"),
    (lambda s: s["success_metric"].pop("measured_how"), "measured_how"),
    (lambda s: s["data_sources"][2].update(sensitivity="secret-ish"), "sensitivity must be"),
    (lambda s: s["data_sources"][2].update(sensitivity="regulated", can_leave_account=True),
     "regulated"),
    (lambda s: s.update(success_metric="faster"), "must have name"),
], ids=["approver", "volume", "target", "measured", "sensitivity", "regulated", "metric_text"])
def test_vague_or_missing_answers_are_errors(mutate, expect):
    sheet = copy.deepcopy(SHEET)
    mutate(sheet)
    assert any(expect in e for e in check_scope(sheet)["errors"])


def test_slogans_and_guessed_baselines_are_warnings_not_errors():
    sheet = copy.deepcopy(SHEET)
    sheet.update(decision="Improve efficiency", baseline_source="my estimate")
    verdict = check_scope(sheet)
    assert verdict["errors"] == [] and len(verdict["warnings"]) == 2


# ---------- data audit ------------------------------------------------------------------------
ROWS = [
    {"id": "1", "opened": "2026-01-05", "note": "mail bob@example.org", "owner": ""},
    {"id": "1", "opened": "5/1/2026", "note": "call +44 20 7946 0123", "owner": ""},
    {"id": "2", "opened": "05-Jan-2026", "note": "key AKIAABCDEFGHIJKLMNOP", "owner": ""},
    {"id": "3", "opened": "2026-01-06", "note": "caf\u00c3\u00a9", "owner": " x"},
]


def test_audit_finds_the_planted_problems():
    r = audit_rows(ROWS, key="id")
    text = " | ".join(r["problems"])
    assert r["rows"] == 4 and r["duplicate_keys"] == 1
    assert "3 different formats" in text and "owner: 75.0% empty" in text
    assert "AWS access key" in text and "personal data" in text and "wrong encoding" in text
    assert r["sensitive_hits"] == {"email": 1, "phone": 1, "aws_access_key": 1}
    assert r["columns"]["owner"]["padded_values"] == 1


def test_dates_and_ids_are_not_mistaken_for_phone_numbers():
    rows = [{"opened": "2026-03-14", "id": "T-1000", "note": "ticket 2026 03 14"}]
    assert audit_rows(rows)["sensitive_hits"] == {}


def test_a_clean_table_has_no_problems():
    rows = [{"id": str(i), "opened": "2026-01-05", "note": "fine"} for i in range(5)]
    assert audit_rows(rows, key="id")["problems"] == []


def test_files_are_read_as_csv_or_jsonl(tmp_path):
    (tmp_path / "a.csv").write_text("id,x\n1,a\n2,b\n", encoding="utf-8")
    (tmp_path / "b.jsonl").write_text('{"id": 1}\n{"id": 2}\n', encoding="utf-8")
    assert len(read_rows(tmp_path / "a.csv")) == 2 and len(read_rows(tmp_path / "b.jsonl")) == 2


# ---------- cost model ------------------------------------------------------------------------
BASE = dict(runs_per_day=40, tokens_in=3000, tokens_out=300, price_in_per_1k=0.002,
            price_out_per_1k=0.01, minutes_today=12, review_rate=0.25, review_minutes=3,
            hourly_cost=30, fixed_monthly=100)          # EXAMPLE numbers, not real prices


def test_the_arithmetic_is_what_you_would_do_by_hand():
    r = costmodel.monthly(BASE)
    per_run = 3 * 0.002 + 0.3 * 0.01                        # 0.009
    assert r["items_per_month"] == 880
    assert r["model_cost"] == pytest.approx(880 * per_run)
    assert r["minutes_saved_per_item"] == pytest.approx(12 - 0.25 * 3)
    assert r["value"] == pytest.approx(880 * (11.25 / 60) * 30)
    assert r["net"] == pytest.approx(r["value"] - r["total_cost"])
    assert r["break_even_items"] == pytest.approx(100 / (11.25 / 60 * 30 - per_run))


def test_a_missing_price_is_an_error_not_a_default():
    broken = {k: v for k, v in BASE.items() if k != "price_in_per_1k"}
    with pytest.raises(ValueError, match="price_in_per_1k"):
        costmodel.monthly(broken)
    with pytest.raises(ValueError):
        costmodel.monthly(dict(BASE, review_rate=1.5))


def test_no_break_even_when_each_item_loses_money():
    r = costmodel.monthly(dict(BASE, minutes_today=0.1, review_rate=0))
    assert r["break_even_items"] is None or r["net"] < 0


def test_review_rate_moves_the_result_more_than_the_price_of_the_model():
    price = dict(costmodel.sensitivity(BASE, "price_out_per_1k", [1, 4]))
    review = dict(costmodel.sensitivity(BASE, "review_rate", [1, 4]))
    assert price[1] - price[4] < review[1] - review[4]


# ---------- readiness -------------------------------------------------------------------------
def test_the_course_project_passes_everything_except_the_runbook_blanks():
    failed = [name for name, ok, _ in check_project(ROOT) if not ok]
    assert failed == ["Runbook has every section"]


def test_a_filled_runbook_passes():
    text = (ROOT / "docs" / "runbook_cve_triage.md").read_text(encoding="utf-8")
    filled = text.replace("(name and channel go here)", "(Dana, #triage-oncall)").replace(
        "Fill both in before go-live.", "").replace(
        "fill in before go-live", "see the contact sheet")
    assert check_runbook(filled) == []


def test_template_and_missing_sections_are_caught():
    template = (ROOT / "docs" / "runbook_template.md").read_text(encoding="utf-8")
    assert check_runbook(template) == []                    # sections complete, no blanks
    assert any("missing section" in p for p in check_runbook("# R\n## Purpose\nx\n"))


def test_a_real_looking_key_is_found_and_documented_examples_are_not(tmp_path):
    (tmp_path / "ok.txt").write_text("AKIAIOSFODNN7EXAMPLE", encoding="utf-8")
    (tmp_path / "bad.py").write_text("KEY = 'AKIAQWERTYUIOPASDFGH'", encoding="utf-8")
    assert scan_secrets(tmp_path) == ["bad.py"]


def test_readiness_fails_when_pieces_are_missing(tmp_path):
    shutil.copy(ROOT / "docs" / "scope_example.yaml", tmp_path / "scope.yaml")
    failed = {n for n, ok, _ in check_project(tmp_path, scope_path=tmp_path / "scope.yaml")
              if not ok}
    assert {"Pipeline signs in without stored keys and needs approval", "Tests exist",
            "Runbook has every section"} <= failed
