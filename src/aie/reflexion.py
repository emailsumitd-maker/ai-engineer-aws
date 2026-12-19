"""Reflection and Reflexion for the triage task.

The signal that makes reflection work is a CHECK THAT IS NOT THE MODEL: check_decision()
compares the draft with the evidence and the policy in plain code. A reflection step turns
the checker's complaints into short lessons; Reflexion keeps those lessons in memory so the
next task starts with them.

The generator used in the offline demos is a scripted stand-in with two known bugs that
specific lessons fix. It shows the MECHANISM. How well a real model uses lessons is
something you measure on your own cases.
"""
import re
from dataclasses import dataclass, field

from .data import dossier
from .decision import TriageDecision, check_decision, policy_priority

MAX_LESSONS = 6          # lessons are re-sent on every call, so keep the list short
MAX_LESSON_CHARS = 160


# [snip:memory]
@dataclass
class LessonMemory:
    """A short list of lessons. Bounded, de-duplicated, and sanitised before it is stored."""

    lessons: list = field(default_factory=list)

    def add(self, text: str) -> bool:
        clean = re.sub(r"[^\w .,;:'()%/=>-]", "", " ".join(str(text).split()))[:MAX_LESSON_CHARS]
        if not clean or clean in self.lessons:
            return False
        self.lessons.append(clean)
        del self.lessons[:-MAX_LESSONS]          # oldest lessons fall off the front
        return True

    def as_prompt(self) -> str:
        return "\n".join(f"- {x}" for x in self.lessons)
# [/snip]


# [snip:reflect]
def reflect(problems: list) -> list:
    """Turn the checker's complaints into short instructions for the next attempt.

    Here this is a table lookup. In production a model writes the lesson from the attempt and
    the problems, but its output must pass the same filter (LessonMemory.add)."""
    lessons = []
    for p in problems:
        if "policy says" in p:
            lessons.append(PRIORITY_LESSON)
        elif "data_source" in p:
            lessons.append("Copy data_source exactly from the evidence.")
        elif "decision is about" in p:
            lessons.append("Copy cve_id from the evidence; answer about that CVE only.")
        else:
            lessons.append("Avoid this problem: " + p[:100])
    return lessons
# [/snip]


def stand_in_generator(evidence: dict, hints: list) -> dict:
    """A scripted 'model' with two bugs. A hint that mentions KEV fixes the first; a hint that
    mentions data_source fixes the second. Real models are less predictable."""
    text = " ".join(hints)
    epss = (evidence.get("epss") or {}).get("score") or 0
    if "KEV" in text:
        priority = policy_priority(evidence)[0]
    else:
        priority = "high" if epss > 0.5 else "low"
    source = evidence["data_source"] if "data_source" in text else "raw"
    return {"cve_id": evidence["cve_id"], "priority": priority, "summary": "stand-in draft",
            "reasons": [{"fact": "stand-in", "source": "kev_lookup"}], "missing": [],
            "data_source": source}


# Lessons that code wrote itself. Anything else needs a human before it is shared.
PRIORITY_LESSON = "Priority: follow the policy. In KEV means urgent; check KEV first."
TRUSTED = {
    PRIORITY_LESSON,
    "Copy data_source exactly from the evidence.",
    "Copy cve_id from the evidence; answer about that CVE only.",
}


def is_trusted(lesson: str) -> bool:
    return lesson in TRUSTED


@dataclass
class Outcome:
    cve_id: str
    ok: bool
    tries: int
    model_calls: int          # generation calls
    reflections: int = 0      # extra calls if a model writes the lessons


# [snip:loop]
def run_task(cve_id, generate, mode="reflexion", memory=None, max_tries=3):
    """mode: 'single' (one try), 'retry' (problems fed back within this task only),
    'reflexion' (lessons also saved in `memory` for the next task)."""
    evidence, hints, calls, reflections = dossier(cve_id), [], 0, 0
    if mode == "reflexion" and memory:
        hints = list(memory.lessons)                       # start with what we already learned
    for attempt in range(1, (1 if mode == "single" else max_tries) + 1):
        calls += 1
        decision = TriageDecision(**generate(evidence, hints))
        problems = check_decision(decision, evidence)
        if not problems:
            return Outcome(cve_id, True, attempt, calls, reflections)
        reflections += mode == "reflexion"
        lessons = reflect(problems) if mode == "reflexion" else problems
        for lesson in lessons:
            if mode == "reflexion":
                memory.add(lesson)
            hints.append(lesson)
    return Outcome(cve_id, False, attempt, calls, reflections)
# [/snip]
