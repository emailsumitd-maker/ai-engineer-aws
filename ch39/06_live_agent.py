"""Ask a question in words; Bedrock writes the SQL, the checker guards it, Athena runs it.

    uv run python ch39/06_live_agent.py "Which team has the most open critical findings?"
Cost: one to three model calls (a few hundred tokens each) plus one to three Athena queries.
"""
import sys

import boto3

from aie import config
from aie.models import chat
from aie.sqlagent import AthenaExecutor, answer, format_rows

NOTES = ("Engine: Amazon Athena (Trino SQL). Dates are text YYYY-MM-DD: use date(col) and "
         "date_diff('day', date(a), date(b)). Unfixed findings have an empty fixed_on.")
model = chat("smart")


def ask_model(prompt: str) -> str:
    return model.invoke(prompt).content


executor = AthenaExecutor(boto3.client("athena", region_name=config.AWS_REGION),
                          "aie-text-to-sql", "aie")
question = " ".join(sys.argv[1:]) or "How many open critical findings does each team have?"
out = answer(question, ask_model, executor, database="aie", notes=NOTES)

for h in out["history"]:
    print(f"try {h['try']}: {h['problem'] or 'ran'}\n{h['sql']}\n")
if out["status"] == "ok":
    print(format_rows(out["result"]))
    print(f"\nbytes scanned: {out['result'].scanned_bytes:,}")
else:
    print("the model could not produce a query that passed the checks")
