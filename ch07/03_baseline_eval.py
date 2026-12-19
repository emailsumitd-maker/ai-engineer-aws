"""Score a keyword-rule baseline on the labelled cases. No model, no cost."""
from aie.evalkit import load_cases, report, run_eval
from aie.schemas import TriageNote


def baseline(text: str, cve_id: str) -> TriageNote:
    t = text.lower()
    vector = ("physical" if "holding the device" in t else "adjacent" if "same wi-fi" in t
              else "local" if "local user" in t else "network" if "remote" in t
              or "internet" in t or "http" in t or "web" in t else "unknown")
    login = "yes" if "authenticated" in t or "low-privilege" in t else (
        "no" if "no authentication" in t or "unauthenticated" in t or "no login" in t
        else "unknown")
    impact = [name for name, words in {
        "code_execution": ("execute arbitrary code", "run code"),
        "privilege_escalation": ("gain root",),
        "denial_of_service": ("crash",),
        "data_theft": ("read arbitrary files", "read stored secrets", "reading process memory"),
    }.items() if any(w in t for w in words)] or ["other"]
    return TriageNote(cve_id=cve_id, attack_vector=vector, needs_login=login,
                      impact=impact, one_line=text[:100])


cases = load_cases()
result = run_eval(cases, baseline)
print(report("keyword baseline", result))
for cid, scores in result["rows"]:
    bad = [f for f, ok in scores.items() if not ok]
    if bad:
        print("  missed", cid, "on", bad)
