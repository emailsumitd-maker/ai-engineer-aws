"""Live check: the real agent flags a KEV-listed sample CVE as urgent. Costs a few cents."""
import pytest

pytestmark = pytest.mark.live


def test_agent_marks_kev_listed_cve_urgent():
    from langchain.agents import create_agent
    from langchain.agents.structured_output import ToolStrategy

    from aie.data import dossier
    from aie.decision import TriageDecision, check_decision
    from aie.lc_tools import CVE_TOOLS
    from aie.models import chat
    from aie.prompts import load_prompt

    agent = create_agent(chat("smart"), CVE_TOOLS, system_prompt=load_prompt("analyst_system"),
                         response_format=ToolStrategy(TriageDecision))
    out = agent.invoke({"messages": [{"role": "user", "content": "Triage CVE-2099-0001."}]})
    assert check_decision(out["structured_response"], dossier("CVE-2099-0001")) == []
