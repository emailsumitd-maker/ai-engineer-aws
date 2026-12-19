"""The idea of DSPy in sixty lines: a signature, a module that builds the prompt, and an optimiser.

DSPy (a Python framework) lets you DECLARE a task (inputs and outputs) and then COMPILE it: an
optimiser tries variations (examples to show, wording) and keeps what scores best on a metric.
Here the model is a toy that copies the answer of the most similar example it finds in the prompt.
It is not a language model. It only makes the examples matter, which is the lever the optimiser pulls.
"""
import random
import re
from dataclasses import dataclass, field


@dataclass
class Signature:
    instructions: str
    inputs: list
    outputs: list


# [snip:predict]
@dataclass
class Predict:
    sig: Signature
    lm: object
    demos: list = field(default_factory=list)       # examples shown in the prompt

    def prompt(self, **inputs) -> str:
        def block(values, with_outputs):
            keys = self.sig.inputs + (self.sig.outputs if with_outputs else [])
            return "\n".join(f"{k}: {values.get(k, '')}" for k in keys)
        parts = [self.sig.instructions] + [block(d, True) for d in self.demos]
        parts.append(block(inputs, False) + f"\n{self.sig.outputs[0]}:")
        return "\n\n".join(parts)

    def __call__(self, **inputs) -> dict:
        reply = self.lm(self.prompt(**inputs)).strip()
        return {self.sig.outputs[0]: reply}
# [/snip]


class ToyLM:
    """Answers with the output of the demo whose input shares most words; 'unknown' if none."""

    def __init__(self, input_key: str, output_key: str, min_overlap: float = 0.2):
        self.ik, self.ok, self.min = input_key, output_key, min_overlap

    def __call__(self, prompt: str) -> str:
        blocks = prompt.split("\n\n")
        question = dict(re.findall(r"^(\w+): ?(.*)$", blocks[-1], re.M))
        words = set(question.get(self.ik, "").lower().split())
        best, best_score = "unknown", self.min
        for block in blocks[1:-1]:
            demo = dict(re.findall(r"^(\w+): ?(.*)$", block, re.M))
            dw = set(demo.get(self.ik, "").lower().split())
            score = len(words & dw) / max(1, len(words | dw))
            if score > best_score:
                best, best_score = demo.get(self.ok, "unknown"), score
        return best


def accuracy(module, examples, in_key, out_key) -> float:
    return sum(module(**{in_key: e[in_key]})[out_key] == e[out_key]
               for e in examples) / len(examples)


# [snip:compile]
def compile_demos(module, trainset, devset, in_key, out_key, k=4, tries=40, seed=0):
    """Try `tries` random sets of k demos; keep the set that scores best on the dev set."""
    rng = random.Random(seed)
    best_demos, best = [], accuracy(module, devset, in_key, out_key)
    log = [best]
    for _ in range(tries):
        module.demos = rng.sample(trainset, k)
        score = accuracy(module, devset, in_key, out_key)
        log.append(score)
        if score > best:
            best, best_demos = score, list(module.demos)
    module.demos = best_demos
    return best, log
# [/snip]
