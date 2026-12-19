"""model.with_structured_output(): the LangChain version of Chapter 6's extract()."""
from aie.guard import BUDGET
from aie.models import chat
from aie.prompts import load_prompt, wrap_untrusted
from aie.schemas import TriageNote

# [snip:structured]
structured = chat("fast").with_structured_output(TriageNote)  # returns a TriageNote

text = "CVE-2099-0002: An authenticated user can read arbitrary files through path traversal."
note = structured.invoke(
    [
        ("system", load_prompt("triage_b")),
        ("human", wrap_untrusted(text)),
    ]
)
print(type(note).__name__, note.model_dump_json(indent=2))
# [/snip]

# include_raw=True also returns the raw message and any parsing error, for debugging.
debug = chat("fast").with_structured_output(TriageNote, include_raw=True).invoke(
    [("system", load_prompt("triage_b")), ("human", wrap_untrusted(text))]
)
print("parsing_error:", debug["parsing_error"], "| tokens:", debug["raw"].usage_metadata)
print(BUDGET.summary())
