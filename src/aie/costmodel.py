"""Will the agent pay for itself? A model with NO built-in prices.

You pass the prices of your model (from your own AWS pricing page), your fixed monthly cost
(from the Cost Explorer of Chapter 3) and your analysts' hourly cost. Nothing here is a price
list: a number nobody entered is an error, not a default.

Value is the time saved per item, minus the time people still spend reviewing. Reviews are the
part that surprises: the review rate usually matters more than the model's price.
"""
REQUIRED = ("runs_per_day", "tokens_in", "tokens_out", "price_in_per_1k", "price_out_per_1k",
            "minutes_today", "review_rate", "review_minutes", "hourly_cost", "fixed_monthly")


def monthly(inputs: dict, work_days: int = 22) -> dict:
    missing = [k for k in REQUIRED if inputs.get(k) is None]
    if missing:
        raise ValueError(f"missing inputs: {', '.join(missing)}")
    i = inputs
    if not 0 <= i["review_rate"] <= 1:
        raise ValueError("review_rate must be between 0 and 1")
    # [snip:model]
    runs = i["runs_per_day"] * work_days * (1 + i.get("retry_rate", 0.0))
    per_run_model = (i["tokens_in"] / 1000 * i["price_in_per_1k"]
                     + i["tokens_out"] / 1000 * i["price_out_per_1k"])
    model_cost = runs * per_run_model
    minutes_left = i["review_rate"] * i["review_minutes"]
    minutes_saved_per_item = i["minutes_today"] - minutes_left
    value_per_item = minutes_saved_per_item / 60 * i["hourly_cost"]
    items = i["runs_per_day"] * work_days
    value = items * value_per_item
    total = model_cost + i["fixed_monthly"]
    margin_per_item = value_per_item - per_run_model * (1 + i.get("retry_rate", 0.0))
    # [/snip]
    return {
        "items_per_month": items, "model_cost": model_cost, "fixed_cost": i["fixed_monthly"],
        "total_cost": total, "minutes_saved_per_item": minutes_saved_per_item,
        "hours_saved": items * minutes_saved_per_item / 60, "value": value, "net": value - total,
        "break_even_items": (i["fixed_monthly"] / margin_per_item
                             if margin_per_item > 0 else None),
    }


# [snip:sensitivity]
def sensitivity(inputs: dict, key: str, factors) -> list:
    """Net monthly benefit when one input is multiplied by each factor."""
    rows = []
    for f in factors:
        changed = dict(inputs, **{key: inputs[key] * f})
        rows.append((f, monthly(changed)["net"]))
    return rows
# [/snip]
