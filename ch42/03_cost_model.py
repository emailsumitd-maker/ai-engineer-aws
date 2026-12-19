"""Will it pay for itself? Runs with EXAMPLE numbers: every price below is made up.

Replace the EXAMPLE values with YOUR model's prices (from its AWS pricing page), your fixed
monthly cost (Cost Explorer) and your team's hourly cost. The point of the script is the
SHAPE of the answer: which input moves the result most.
"""
from aie.costmodel import monthly, sensitivity

EXAMPLE = dict(
    runs_per_day=40, tokens_in=3000, tokens_out=300,
    price_in_per_1k=0.002, price_out_per_1k=0.01,       # EXAMPLE prices, not real ones
    minutes_today=12, review_rate=0.25, review_minutes=3,
    hourly_cost=30, fixed_monthly=100,                  # EXAMPLE money, in one currency
)
r = monthly(EXAMPLE)
print("EXAMPLE numbers, one month (22 working days)")
print(f"  items handled          {r['items_per_month']:>9.0f}")
print(f"  model cost             {r['model_cost']:>9.2f}")
print(f"  fixed cost             {r['fixed_cost']:>9.2f}")
print(f"  hours saved            {r['hours_saved']:>9.1f}")
print(f"  value of that time     {r['value']:>9.2f}")
print(f"  net benefit            {r['net']:>9.2f}")
print(f"  break-even at about    {r['break_even_items']:>9.0f} items a month\n")

print("What if one input is multiplied?   (net benefit per month)")
for key, label in (("price_out_per_1k", "model output price"), ("review_rate", "review rate"),
                   ("runs_per_day", "volume")):
    cells = "   ".join(f"x{f:g}: {net:8.0f}" for f, net in sensitivity(EXAMPLE, key,
                                                                      (0.5, 1, 2, 4)))
    print(f"  {label:<20} {cells}")
