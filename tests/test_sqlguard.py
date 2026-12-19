import pytest

from aie.sqlguard import check_sql, mask

ALLOWED = {"findings", "kev_flags", "epss_scores"}


def ok(sql, **kw):
    return check_sql(sql, ALLOWED, **kw)


def test_a_plain_select_is_accepted_and_gets_a_limit():
    r = ok("SELECT team, count(*) FROM findings GROUP BY team;")
    assert r.ok and r.sql.endswith("\nLIMIT 100") and ";" not in r.sql and r.tables == ["findings"]


def test_a_large_limit_is_lowered_and_a_small_one_kept():
    assert ok("SELECT asset FROM findings LIMIT 5000").sql.endswith("LIMIT 100")
    assert ok("SELECT asset FROM findings LIMIT 7").sql.endswith("LIMIT 7")


def test_a_limit_inside_a_subquery_does_not_count_as_the_outer_limit():
    r = ok("SELECT asset FROM (SELECT asset FROM findings LIMIT 5) t")
    assert r.ok and r.sql.endswith("\nLIMIT 100")


@pytest.mark.parametrize("sql", [
    "DELETE FROM findings", "UPDATE findings SET status='x'", "DROP TABLE findings",
    "INSERT INTO findings VALUES (1)", "CREATE TABLE t AS SELECT 1 FROM findings",
    "UNLOAD (SELECT * FROM findings) TO 's3://b/p'", "SELECT asset INTO t FROM findings",
])
def test_writes_and_exports_are_refused(sql):
    assert not ok(sql).ok


def test_two_statements_are_refused():
    r = ok("SELECT 1 FROM findings; SELECT 2 FROM findings")
    assert "only one statement is allowed" in r.problems


@pytest.mark.parametrize("sql", ["SELECT a FROM findings -- x", "SELECT a /* x */ FROM findings"])
def test_comments_are_refused(sql):
    assert "comments are not allowed" in ok(sql).problems


def test_words_inside_quotes_are_ignored():
    assert ok("SELECT asset FROM findings WHERE team = 'drop; delete -- zone'").ok
    assert "_" in mask("a 'drop' b") and "drop" not in mask("a 'drop' b")


def test_tables_outside_the_list_are_refused_including_comma_joins_and_schemas():
    assert not ok("SELECT * FROM secrets").ok
    assert not ok("SELECT * FROM findings, secrets").ok
    assert not ok("SELECT * FROM information_schema.tables", database="aie").ok
    assert ok("SELECT * FROM aie.findings", database="aie").ok
    assert not ok("SELECT * FROM other.findings", database="aie").ok


def test_cte_names_and_aliases_are_not_mistaken_for_tables():
    r = ok("WITH k AS (SELECT cve_id FROM kev_flags) "
           "SELECT f.asset FROM findings f JOIN k ON f.cve_id = k.cve_id")
    assert r.ok and sorted(r.tables) == ["findings", "kev_flags"]


def test_an_empty_or_nonsense_string_is_refused():
    assert not ok("").ok and not ok("hello there").ok
