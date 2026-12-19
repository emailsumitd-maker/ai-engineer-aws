"""Tests for aie.trace using simple stand-ins for LangChain messages."""
from types import SimpleNamespace as NS

from aie.trace import describe


def test_trace_shows_tool_request_result_and_answer():
    msgs = [
        NS(type="human", content="Patch CVE-2099-0001?"),
        NS(type="ai", content="", tool_calls=[{"name": "kev_lookup",
                                               "args": {"cve_id": "CVE-2099-0001"}}]),
        NS(type="tool", name="kev_lookup", content='{"in_kev": true}'),
        NS(type="ai", content=[{"type": "text", "text": "Urgent: in KEV."}], tool_calls=[]),
    ]
    lines = describe(msgs)
    assert lines[0].startswith(" 0 HUMAN")
    assert "asks for: kev_lookup" in lines[1]
    assert lines[2].startswith(" 2 TOOL kev_lookup") and "in_kev" in lines[2]
    assert "Urgent: in KEV." in lines[3]


def test_long_lines_are_cut():
    assert len(describe([NS(type="human", content="x" * 500)], width=60)[0]) == 60
