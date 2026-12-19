"""Two small guards every agent loop needs: a stop sequence and a loop detector."""
import json


# [snip:stop]
def cut_at_stop(text, stops=("\nObservation:",)):
    """Text ReAct: the model must stop BEFORE the tool result. If it keeps writing,
    it is inventing the observation, so we cut the reply at the stop marker."""
    cut = len(text)
    for marker in stops:
        i = text.find(marker)
        if i != -1:
            cut = min(cut, i)
    return text[:cut]
# [/snip]


# [snip:detector]
class LoopDetector:
    """Notices an agent that keeps asking for the same thing."""

    def __init__(self, max_repeats=2):
        self.max_repeats, self.seen = max_repeats, {}

    def check(self, name, args):
        key = name + json.dumps(args, sort_keys=True)
        self.seen[key] = self.seen.get(key, 0) + 1
        if self.seen[key] > self.max_repeats:
            return (f"STOP: you have called {name} with these exact arguments "
                    f"{self.seen[key]} times and the result will not change. "
                    "Use what you already have, or try a different tool.")
        return None
# [/snip]
