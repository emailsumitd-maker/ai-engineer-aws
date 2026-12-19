"""Two rule-based readers of a vulnerability description, as stand-ins for 'two systems'.

They are deliberately simple. v1 looks for words; v2 also understands a few negations
('no authentication is required', 'does not need physical access'). Neither is a model.
Real systems (Bedrock models) are compared with exactly the same tools in ch36/07.
"""
import re
from collections import namedtuple

Prediction = namedtuple("Prediction", "attack_vector needs_login impact")


def _any(text, words):
    return any(w in text for w in words)


def v1(text: str, cve_id: str = "") -> Prediction:
    t = text.lower()
    vector = ("physical" if "physical" in t
              else "adjacent" if _any(t, ("same network", "wi-fi", "subnet"))
              else "network" if _any(t, ("remote", "network", "http", "internet"))
              else "local" if "local" in t else "unknown")
    login = "yes" if _any(t, ("authenticated", "login", "account", "credentials")) else \
        "no" if _any(t, ("unauthenticated", "no authentication", "no login")) else "unknown"
    return Prediction(vector, login, _impact(t))


# [snip:v2]
def v2(text: str, cve_id: str = "") -> Prediction:
    t = text.lower()
    t = re.sub(r"(does not|doesn't|no|without)\s+(need|require|requires|needing)?\s*"
               r"physical access", " ", t)
    t = re.sub(r"advisory[^.]*\.", " ", t)                     # advisories are not the flaw
    vector = ("physical" if _any(t, ("physical access", "holding the device", "usb",
                                     "debug port"))
              else "adjacent" if _any(t, ("same network", "wi-fi", "subnet", "same lan"))
              else "local" if _any(t, ("local user", "local attacker", "on the host", "locally"))
              else "network" if _any(t, ("remote", "network", "http", "internet", "request"))
              else "unknown")
    if _any(t, ("no authentication", "no login", "unauthenticated", "without logging in",
                "no credentials", "without credentials")):
        login = "no"
    elif _any(t, ("authenticated", "logged-in", "logged in", "valid account", "valid credentials",
                  "low-privilege account", "must log in", "requires an account")):
        login = "yes"
    else:
        login = "unknown"
    return Prediction(vector, login, _impact(t))
# [/snip]


def _impact(t: str) -> list:
    found = []
    if _any(t, ("execute", "run code", "code execution", "arbitrary code")):
        found.append("code_execution")
    if _any(t, ("read", "steal", "disclos", "secrets", "leak")):
        found.append("data_theft")
    if _any(t, ("crash", "denial of service", "exhaust", "hang")):
        found.append("denial_of_service")
    if _any(t, ("gain root", "elevate", "privilege")):
        found.append("privilege_escalation")
    return found or ["other"]


def v3(text: str, cve_id: str = "") -> Prediction:
    """v2 plus one more phrase ('does not need credentials') and a hasty change: any mention of
    'authenticated' now means login is needed, even in a sentence about the vendor advisory."""
    t = text.lower()
    fixed = v2(text, cve_id)
    login = fixed.needs_login
    if "does not need credentials" in t:
        login = "no"
    if "authenticated" in t and "unauthenticated" not in t:
        login = "yes"
    return Prediction(fixed.attack_vector, login, fixed.impact)
