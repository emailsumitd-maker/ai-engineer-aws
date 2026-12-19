from aie.guard import CallBudget, BudgetExceeded

# [snip:demo]
budget = CallBudget(max_calls=3, max_tokens=1000)
try:
    for i in range(10):
        budget.before_call()
        budget.after_call(input_tokens=120, output_tokens=80, label=f"call {i}")
        print("made call", i + 1)
except BudgetExceeded as err:
    print("stopped:", err)
print(budget.summary())
# [/snip]
