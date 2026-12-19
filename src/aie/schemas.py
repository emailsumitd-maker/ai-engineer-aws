"""Pydantic schemas shared by the course. A schema is both documentation and a validator."""
from typing import Literal

from pydantic import BaseModel, Field


# [snip:triage]
class TriageNote(BaseModel):
    """Facts extracted from the text of one vulnerability description."""

    cve_id: str = Field(pattern=r"^CVE-\d{4}-\d{4,}$", description="The CVE identifier")
    attack_vector: Literal["network", "adjacent", "local", "physical", "unknown"] = Field(
        description="Where the attacker must be to exploit it"
    )
    needs_login: Literal["yes", "no", "unknown"] = Field(
        description="Whether the attacker must authenticate first"
    )
    impact: list[Literal[
        "code_execution", "data_theft", "denial_of_service", "privilege_escalation", "other"
    ]] = Field(description="What an attacker gains")
    one_line: str = Field(max_length=200, description="Plain-language summary, one sentence")
# [/snip]
