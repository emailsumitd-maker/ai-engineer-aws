"""A one-page scoping sheet for an agent project, and a checker for it.

The sheet forces the questions that sink agent projects when they are asked late: what decision
is supported, how long it takes TODAY (the baseline), what number would count as success, what
the agent may and may not do, who approves, and where the data may go. The checker is not smart;
it refuses empty and vague answers so the conversation with the customer happens now.
"""
import re

import yaml

# [snip:fields]
REQUIRED = ("customer", "owner", "decision", "users", "volume_per_day", "minutes_per_item_today",
            "baseline_source", "success_metric", "allowed_actions", "forbidden_actions",
            "approver", "data_sources", "hosting", "failure_cost")
VAGUE = ("improve", "optimi", "enhance", "streamline", "leverage", "efficien", "better")
SENSITIVITY = {"public", "internal", "confidential", "regulated"}
# [/snip]


def load(path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def check_scope(sheet: dict) -> dict:
    """Return {'errors': [...], 'warnings': [...]}. Errors block the start of the build."""
    errors, warnings = [], []
    for key in REQUIRED:
        if sheet.get(key) in (None, "", [], {}):
            errors.append(f"{key}: not filled in")
    for key in ("volume_per_day", "minutes_per_item_today"):
        value = sheet.get(key)
        if value not in (None, "") and not isinstance(value, (int, float)):
            errors.append(f"{key}: must be a number, not {value!r}")
    decision = str(sheet.get("decision", "")).lower()
    if any(word in decision for word in VAGUE) and len(decision.split()) < 12:
        warnings.append("decision sounds like a slogan: name the decision a person makes")
    # [snip:metric]
    metric = sheet.get("success_metric") or {}
    if isinstance(metric, dict):
        if not re.search(r"\d", str(metric.get("target", ""))):
            errors.append("success_metric.target: needs a number (for example 'under 3 minutes')")
        if not metric.get("measured_how"):
            errors.append("success_metric.measured_how: who measures it, from what")
    else:
        errors.append("success_metric: must have name, target and measured_how")
    # [/snip]
    if sheet.get("baseline_source") and re.search(r"guess|estimate|feel", str(
            sheet["baseline_source"]).lower()):
        warnings.append("baseline is a guess: time ten real cases before promising a saving")
    allowed = {str(a).lower() for a in sheet.get("allowed_actions") or []}
    if allowed & {"delete", "write", "send", "execute", "approve"} and not sheet.get("approver"):
        errors.append("an action that changes things is allowed but no approver is named")
    # [snip:regulated]
    regulated = False
    for src in sheet.get("data_sources") or []:
        if src.get("sensitivity") not in SENSITIVITY:
            errors.append(f"data source {src.get('name')!r}: sensitivity must be one of "
                          f"{sorted(SENSITIVITY)}")
        if src.get("sensitivity") == "regulated":
            regulated = True
            if src.get("can_leave_account", True):
                errors.append(f"data source {src.get('name')!r} is regulated: "
                              "can_leave_account must be false")
    hosting = sheet.get("hosting") or {}
    if regulated and not hosting.get("region"):
        errors.append("hosting.region: required when regulated data is involved")
    # [/snip]
    return {"errors": errors, "warnings": warnings}
