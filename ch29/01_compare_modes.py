"""Single try, retry with feedback, and Reflexion with memory, on four sample CVEs. Offline."""
from aie.reflexion import LessonMemory, run_task, stand_in_generator

IDS = ["CVE-2099-0001", "CVE-2099-0002", "CVE-2099-0003", "CVE-2099-0004"]

# [snip:compare]
for mode in ("single", "retry", "reflexion"):
    memory = LessonMemory()                                 # one shared memory per experiment
    outcomes = [run_task(c, stand_in_generator, mode, memory) for c in IDS]
    passed = sum(o.ok for o in outcomes)
    print(f"{mode:<10} passed {passed}/4   tries per CVE {[o.tries for o in outcomes]}"
          f"   calls {sum(o.model_calls for o in outcomes)}"
          f" + {sum(o.reflections for o in outcomes)} reflections")
print("\nlessons kept by Reflexion:")
print(memory.as_prompt())
# [/snip]
