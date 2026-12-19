"""A citation can be real and still not support the claim. Offline."""
from aie.rag_answer import Answer, Claim, check_citations, support_share
from aie.ragkit import build
from aie.retrieval import hybrid_search

_, vec, kw = build()
retrieved = hybrid_search(vec, kw, "How can defenders detect cron-based persistence?", k=3)
note = next(c for c in retrieved if c.doc_id == "SYN-003")
quote = note.text[note.text.index("Alert on"):].split(".")[0]
print("the real quote:", repr(quote), "\n")

claims = {
    "supported": "Defenders should alert on new cron entries.",
    "stretched": "Cron entries prove that the host was breached by a state actor.",
    "unrelated": "Rotate every password in the company immediately.",
}
for name, text in claims.items():
    answer = Answer(claims=[Claim(text=text, sources=[note.id], quote=quote)])
    problems = check_citations(answer, retrieved)
    share = support_share(text, quote)
    print(f"{name:<10} citation check: {problems or 'OK':<4} support share: {share}")
