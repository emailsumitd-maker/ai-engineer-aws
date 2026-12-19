"""The smallest tool, and what the model will actually see of it."""
from langchain.tools import tool


# [snip:tool]
@tool
def add_days(date_iso: str, days: int) -> str:
    """Add a number of days to an ISO date (YYYY-MM-DD) and return the new ISO date."""
    import datetime as dt
    return (dt.date.fromisoformat(date_iso) + dt.timedelta(days=days)).isoformat()
# [/snip]


print("name       :", add_days.name)
print("description:", add_days.description)
print("arguments  :", add_days.args)
print("call it    :", add_days.invoke({"date_iso": "2099-01-05", "days": 21}))
