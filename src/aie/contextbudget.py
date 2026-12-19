"""Input tokens sent to the model: reading documents inline versus through a sub-agent."""


# [snip:inline]
def inline_cost(steps: int, docs: int, doc_tokens: int, base: int = 1500) -> int:
    """One agent reads every document itself; each result stays in its context to the end."""
    sent, context = 0, base
    for step in range(steps):
        sent += context
        if step < docs:
            context += doc_tokens            # this step's tool result joins the context
    return sent
# [/snip]


# [snip:delegated]
def delegated_cost(steps: int, docs: int, doc_tokens: int, summary_tokens: int = 250,
                   base: int = 1500) -> dict:
    """A sub-agent reads the documents; the main agent only receives a short summary."""
    sub = inline_cost(docs + 1, docs, doc_tokens, base)    # the sub-agent's own run
    main, context = 0, base
    for step in range(steps):
        main += context
        if step == 0:
            context += summary_tokens        # the summary comes back after the first step
    return {"main": main, "sub": sub, "total": main + sub}
# [/snip]
