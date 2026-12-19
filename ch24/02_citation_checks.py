"""Show the citation checker catching four kinds of bad answer. Runs offline.

The 'answers' are written by hand, standing in for what a model might return.
"""
from aie.access import access_filter
from aie.rag_answer import Answer, Claim, check_citations
from aie.ragkit import build
from aie.retrieval import hybrid_search

_, vec, kw = build()
question = "How can defenders detect a cron-based persistence mechanism on Linux?"
retrieved = hybrid_search(vec, kw, question, k=3, flt=access_filter("analyst"))
print("retrieved:", [c.id for c in retrieved])
real = next(c for c in retrieved if c.doc_id == "SYN-003")
real_quote = " ".join(real.text.split()[8:15])

answers = {
    "good": Answer(claims=[Claim(text="Watch for new cron entries.", sources=[real.id],
                                 quote=real_quote)]),
    "invented id": Answer(claims=[Claim(text="Use tool X.", sources=["SYN-099#0"],
                                        quote="use tool x")]),
    "fake quote": Answer(claims=[Claim(text="Cron is always malicious.", sources=[real.id],
                                       quote="cron is always malicious")]),
    "no source": Answer(claims=[Claim(text="Probably fine.", sources=[], quote="")]),
}
for name, ans in answers.items():
    print(f"{name:<12}", check_citations(ans, retrieved) or "OK")
