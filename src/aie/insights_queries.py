"""Saved CloudWatch Logs Insights queries for the API's JSON log lines. Each query is plain text
that you can paste into Logs Insights."""

QUERIES = {
    # [snip:queries]
    "aie slowest runs": (
        'fields @timestamp, run_id, duration_ms\n'
        '| filter event = "run_finished"\n'
        '| sort duration_ms desc\n'
        '| limit 20'),
    # [/snip]
    "aie errors by type": (
        'fields @timestamp, event, error_type, run_id\n'
        '| filter level = "error" or event = "run_rejected"\n'
        '| stats count(*) as n by event, error_type\n'
        '| sort n desc'),
    "aie runs per hour": (
        'filter event = "run_started"\n'
        '| stats count(*) as runs, count_distinct(user) as users by bin(1h)'),
    "aie rejected sign-ins": (
        'fields @timestamp, detail\n'
        '| filter event = "auth"\n'
        '| stats count(*) as n by bin(15m)'),
    "aie approvals": (
        'fields @timestamp, run_id, approved, approver\n'
        '| filter event = "run_resumed"\n'
        '| sort @timestamp desc\n'
        '| limit 50'),
}
