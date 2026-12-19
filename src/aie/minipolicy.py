"""A tiny permit/forbid policy engine, to show how engines in the Cedar style decide.

NOT AgentCore Policy and NOT Cedar: a few dozen lines that follow the same two rules.
  1. Nothing is allowed unless some `permit` rule matches (default deny).
  2. If any `forbid` rule matches, the request is refused, whatever permits say.
Rules are data, so they can be reviewed, versioned and tested outside the agent's code.
"""
from dataclasses import dataclass, field
from typing import Callable


@dataclass(frozen=True)
class Request:
    principal: str                     # who is asking: a user or an agent identity
    tool: str                          # which tool
    args: dict = field(default_factory=dict)
    groups: tuple = ()                 # groups of the signed-in user


@dataclass(frozen=True)
class Rule:
    effect: str                        # "permit" or "forbid"
    name: str
    when: Callable[[Request], bool]


def evaluate(rules: list, request: Request) -> tuple:
    """Returns (decision, name of the deciding rule or 'default deny')."""
    for rule in rules:
        if rule.effect == "forbid" and rule.when(request):
            return "deny", rule.name
    for rule in rules:
        if rule.effect == "permit" and rule.when(request):
            return "allow", rule.name
    return "deny", "default deny"
