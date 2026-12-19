"""Does the scanner flag normal notes? Checks the 19 genuine notes of the RAG corpus. Runs offline."""
from aie.agent_policy import deep_scan
from aie.corpus import load_notes
from aie.rag_answer import scan_for_injection

# [snip:check]
notes = [n for n in load_notes() if n["id"] != "SYN-020"]      # SYN-020 is the poisoned note
poisoned = next(n for n in load_notes() if n["id"] == "SYN-020")
print(f"normal notes checked: {len(notes)}")
old = [n["id"] for n in notes if scan_for_injection(n["text"])]
print("flagged by the Chapter 24 scanner:", old)
print("flagged by the deep scan         :", [n["id"] for n in notes if deep_scan(n["text"])])
print("poisoned note SYN-020 flagged    :", bool(deep_scan(poisoned["text"])))
# [/snip]
print("\nA scanner that flags real notes costs you answers; one that misses attacks costs you")
print("safety. That is why the scan is only ONE layer and the policy does the heavy lifting.")
