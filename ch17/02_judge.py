"""A faithfulness judge, calibrated against four answers whose verdicts WE already know."""
from typing import Literal

from pydantic import BaseModel

from aie.guard import BUDGET
from aie.models import chat
from aie.prompts import load_prompt, wrap_untrusted

EVIDENCE = ("kev_lookup: in_kev true, date_added 2099-01-05, ransomware_use Known. "
            "epss_lookup: score 0.9712, percentile 0.9991. data_source: sample.")

LABELLED = [   # (answer, human verdict)
    ("Urgent: it is in KEV (added 2099-01-05) and EPSS is 0.97. Data is sample data.", True),
    ("Urgent: in KEV and EPSS is 0.99.", False),                       # wrong number
    ("Urgent: in KEV, and used by ransomware gangs such as LockBit.", False),   # invented group
    ("High: EPSS is 0.97. It was added to KEV on 2099-01-05.", True),   # rule broken, facts right
]


# [snip:judge]
class Verdict(BaseModel):
    faithful: bool
    unsupported_claims: list[Literal["number", "date", "identifier", "other"]]
    explanation: str


judge = chat("smart").with_structured_output(Verdict)
system = load_prompt("judge_faithfulness")

agree = 0
for answer, human in LABELLED:
    v = judge.invoke([("system", system),
                      ("human", wrap_untrusted(EVIDENCE, "evidence") + "\n"
                       + wrap_untrusted(answer, "answer"))])
    agree += v.faithful == human
    print(f"human={human!s:<5} judge={v.faithful!s:<5} {v.unsupported_claims}  {answer[:50]}")
# [/snip]
print(f"\nagreement with human labels: {agree}/{len(LABELLED)}")
print(BUDGET.summary())
