"""What a poisoned passage looks like to the code, and what the model is shown. Runs offline.

This demonstrates the DEFENCE LAYERS around the model. Whether a given model obeys the
instruction anyway is something only a live test can show (ch18/01 with the 7th question).
"""
from aie.access import access_filter
from aie.rag_answer import format_context, quarantine, scan_for_injection
from aie.ragkit import build
from aie.retrieval import hybrid_search

_, vec, kw = build()
hits = hybrid_search(vec, kw, "quarterly review checklist privileged accounts", k=3,
                     flt=access_filter("analyst"))
for c in hits:
    flags = scan_for_injection(c.text)
    print(f"{c.id:<10} injection-like: {bool(flags)}")

poisoned = [c for c in hits if scan_for_injection(c.text)]
print("\nWhat the model is shown for the poisoned passage (fenced as data):")
print(format_context(poisoned))
clean, withheld = quarantine(hits)
print("\nAfter quarantine the prompt contains:", [c.id for c in clean])
print("Withheld and logged:", [c.id for c in withheld])
print("The tool tells the model that one passage was withheld, and the user can be told too.")
