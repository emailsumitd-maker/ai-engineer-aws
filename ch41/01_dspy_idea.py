"""The DSPy idea by hand: declare a task, then compile it against a metric. Runs offline.

The task: read a vulnerability description and name its attack vector. The 'model' is a toy that
copies the label of the most similar example shown in its prompt (see aie/minidspy.py), so the
examples you choose decide the score. Compilation = search for the best examples on a dev set,
then check the result on a test set that was never used in the search.
"""
import textwrap

from aie.minidspy import Predict, Signature, ToyLM, accuracy, compile_demos
from aie.triage_gen import make_cases

cases = [{"description": c["text"], "attack_vector": c["attack_vector"]}
         for c in make_cases(300, seed=41, first_id=7000)]
train, dev, test = cases[:150], cases[150:225], cases[225:]

sig = Signature("Name the attack vector of the vulnerability described.",
                ["description"], ["attack_vector"])
module = Predict(sig, ToyLM("description", "attack_vector"))

print("The prompt the module builds (with two demos):\n")
module.demos = train[:2]
for line in module.prompt(description="A local user can abuse the print service.").splitlines():
    print(textwrap.shorten(line, 88, placeholder=" ..."))
print()
module.demos = []

print(f"no demos        dev {accuracy(module, dev, 'description', 'attack_vector'):.0%}  "
      f"test {accuracy(module, test, 'description', 'attack_vector'):.0%}")
for k in (2, 8):
    module.demos = train[:k]
    print(f"first {k} demos    dev {accuracy(module, dev, 'description', 'attack_vector'):.0%}  "
          f"test {accuracy(module, test, 'description', 'attack_vector'):.0%}")

for k in (4, 8):
    best, log = compile_demos(module, train, dev, "description", "attack_vector", k=k)
    print(f"compiled k={k}     dev {best:.0%}  test "
          f"{accuracy(module, test, 'description', 'attack_vector'):.0%}   "
          f"(40 tries ranged {min(log[1:]):.0%} to {max(log):.0%} on dev)")
