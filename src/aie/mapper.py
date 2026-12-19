"""Capstone 2: map a threat-report paragraph to MITRE ATT&CK techniques, with evidence.

The same pattern as the CVE triage analyst, on a different task:
  typed answer  ->  retrieval over a catalogue  ->  a checker that does NOT trust the answer
  ->  scoring against labelled cases  ->  a gate that compares two systems on the same cases.
The two mappers here are rule-based stand-ins so everything runs offline. The model-backed
mapper (mapper_live.py) must return the same MappingDecision and pass the same checker.
"""

import re
from typing import Literal

from pydantic import BaseModel, Field

from .lexical import BM25

TECHNIQUE_ID = r"T\d{4}(?:\.\d{3})?"
MAX_TECHNIQUES = 5


# [snip:models]
class Mapped(BaseModel):
    technique_id: str = Field(pattern=f"^{TECHNIQUE_ID}$")
    evidence: str = Field(
        min_length=8,
        max_length=300,
        description="A quote copied from the report that supports the technique",
    )


class MappingDecision(BaseModel):
    """What a mapper must return."""

    techniques: list[Mapped] = Field(default_factory=list, max_length=MAX_TECHNIQUES)
    missing: list[str] = Field(
        default_factory=list, description="Why nothing (or less) was mapped, if so"
    )
    data_source: Literal["raw", "sample"]
# [/snip]


# ---- text helpers ------------------------------------------------------------------------
def clean_text(text: str) -> str:
    """Remove ATT&CK's markdown links and '(Citation: ...)' marks, keep the words."""
    text = re.sub(r"\(Citation:[^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def sentences(text: str) -> list:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if len(p.strip()) >= 8]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


# ---- the catalogue and retrieval ---------------------------------------------------------
class Catalogue:
    """The techniques a mapper may use, with a keyword index."""

    def __init__(self, techniques: list, data_source: str):
        self.items = [t for t in techniques if t.get("id")]
        self.by_id = {t["id"]: t for t in self.items}
        self.data_source = data_source
        docs = [f"{t['name']} {t['name']} {t['description'][:600]}" for t in self.items]
        self.index = BM25(docs)

    def top(self, text: str, k: int = 3) -> list:
        """[(score, technique), ...] best first; only techniques that share a word."""
        scores = self.index.scores(text)
        order = sorted(range(len(self.items)), key=lambda i: -scores[i])[:k]
        return [(float(scores[i]), self.items[i]) for i in order if scores[i] > 0]


# ---- two stand-in mappers ----------------------------------------------------------------
def explicit_ids(text: str, catalogue: Catalogue) -> list:
    """Technique IDs written in the text that exist in the catalogue (in order of appearance)."""
    found = []
    for m in re.finditer(TECHNIQUE_ID, text):
        if m.group(0) in catalogue.by_id and m.group(0) not in found:
            found.append(m.group(0))
    return found


def name_mapper(report: str, catalogue: Catalogue) -> MappingDecision:
    """Baseline: a technique counts when its NAME appears in the text. Simple and strict."""
    lowered = _norm(report)
    hits = []
    for t in catalogue.items:
        pos = lowered.find(t["name"].lower())
        if pos >= 0:
            hits.append(Mapped(technique_id=t["id"], evidence=_quote(report, t["name"])))
    return _decision(hits, catalogue)


# [snip:retrieval]
def retrieval_mapper(
    report: str, catalogue: Catalogue, min_score: float = 1.0
) -> MappingDecision:
    """Names, written technique IDs, and the best keyword match for each sentence."""
    hits = {}
    for tid in explicit_ids(report, catalogue):
        hits.setdefault(tid, _sentence_with(report, tid))
    for t in catalogue.items:
        if t["name"].lower() in _norm(report):
            hits.setdefault(t["id"], _quote(report, t["name"]))
    for sentence in sentences(report):
        best = catalogue.top(sentence, k=1)
        if best and best[0][0] >= min_score:
            hits.setdefault(best[0][1]["id"], sentence[:300])
    items = [Mapped(technique_id=tid, evidence=ev) for tid, ev in hits.items()]
    return _decision(items[:MAX_TECHNIQUES], catalogue)
# [/snip]


def _quote(report: str, phrase: str) -> str:
    """The sentence of the report containing `phrase` (ignoring case), cut to 300 characters."""
    for s in sentences(report) or [report]:
        if phrase.lower() in s.lower():
            return s[:300]
    return report[:300]


def _sentence_with(report: str, token: str) -> str:
    return _quote(report, token)


def _decision(items: list, catalogue: Catalogue) -> MappingDecision:
    return MappingDecision(
        techniques=items,
        missing=[] if items else ["no technique in the catalogue matched the report"],
        data_source=catalogue.data_source,
    )


# ---- the checker: do not trust the answer ------------------------------------------------
# [snip:check]
def check_mapping(decision: MappingDecision, report: str, catalogue: Catalogue) -> list:
    """Problems a model must fix. Empty list = acceptable. Deterministic, no model."""
    problems = []
    seen = set()
    haystack = _norm(report)
    for m in decision.techniques:
        if m.technique_id not in catalogue.by_id:
            problems.append(f"{m.technique_id} is not in the catalogue")
        if m.technique_id in seen:
            problems.append(f"{m.technique_id} is listed twice")
        seen.add(m.technique_id)
        if _norm(m.evidence) not in haystack:
            problems.append(f"evidence for {m.technique_id} is not a quote from the report")
    if len(decision.techniques) > MAX_TECHNIQUES:
        problems.append(f"more than {MAX_TECHNIQUES} techniques")
    if not decision.techniques and not decision.missing:
        problems.append("nothing mapped and no reason given in `missing`")
    if decision.data_source != catalogue.data_source:
        problems.append(f"data_source must be {catalogue.data_source!r}")
    return problems
# [/snip]


# ---- scoring -----------------------------------------------------------------------------
# [snip:scoring]
def score_ids(predicted: set, gold: set) -> dict:
    tp, fp, fn = len(predicted & gold), len(predicted - gold), len(gold - predicted)
    return {"tp": tp, "fp": fp, "fn": fn, "exact": predicted == gold}
# [/snip]


def evaluate(name: str, cases: list, mapper, catalogue: Catalogue) -> dict:
    """Score `mapper(report, catalogue)` on cases ({id, text, gold}). Same shape as Chapter 36
    results, so evalstats.gate can compare two mappers on the same cases."""
    tp = fp = fn = errors = 0
    correct = {}
    for case in cases:
        try:
            decision = mapper(case["text"], catalogue)
            problems = check_mapping(decision, case["text"], catalogue)
            predicted = {m.technique_id for m in decision.techniques} if not problems else set()
        except Exception:  # noqa: BLE001
            predicted, errors = set(), errors + 1
        s = score_ids(predicted, set(case["gold"]))
        tp, fp, fn = tp + s["tp"], fp + s["fp"], fn + s["fn"]
        correct[case["id"]] = s["exact"]
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "name": name,
        "n": len(cases),
        "errors": errors,
        "correct": correct,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
    }
