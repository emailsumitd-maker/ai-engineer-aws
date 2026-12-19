"""Generator of synthetic vulnerability descriptions with known answers (templates, seeded).

Used by scripts/make_triage_eval.py (the 240 evaluation cases of Chapter 36) and by Chapter 40
(training cases with other seeds). Invented CVE-2099 ids and made-up wording: nothing is real.
"""
import random

COMPONENTS = ["admin API", "mail relay", "VPN gateway", "file server", "print service",
              "update agent", "web console", "backup daemon", "license server", "DNS forwarder"]

VECTORS = {
    "network": ["A remote attacker can send a crafted request to the {c}",
                "A flaw in the {c} is reachable over the network",
                "A malformed HTTP message sent to the {c} can be abused"],
    "local": ["A local user on the host can abuse the {c}",
              "An attacker with a shell on the machine can misuse the {c} locally",
              "A local attacker can tamper with files used by the {c}"],
    "adjacent": ["An attacker on the same network segment as the {c} can abuse it",
                 "An attacker joined to the same Wi-Fi can reach the {c}",
                 "A host on the same subnet can send frames to the {c}"],
    "physical": ["An attacker with physical access to the device can abuse the {c}",
                 "An attacker holding the device can use the debug port of the {c}",
                 "Plugging a USB stick into the machine running the {c} triggers the flaw"],
}
LOGIN = {
    "no": ["No authentication is required.", "The attacker does not need credentials.",
           "This works without logging in."],
    "yes": ["The attacker must first log in with a valid account.",
            "A valid account is required to reach the flaw.",
            "Only authenticated users can trigger it."],
    "unknown": [""],
}
IMPACT = {
    "code_execution": "and run arbitrary code.", "data_theft": "and read stored secrets.",
    "denial_of_service": "and crash the service.", "privilege_escalation": "and gain root.",
    "other": "and cause unexpected behaviour.",
}
DISTRACTORS = [
    "The vendor advisory is available to authenticated customers.",
    "Patched versions can be downloaded from the internet.",
    "This does not require physical access to the building.",
    "Support is available by remote session for licensed users.",
    "The fix was tested on a local lab network.",
]


def make_cases(n: int, seed: int, first_id: int) -> list:
    rng = random.Random(seed)
    rows = []
    for number in range(n):
        vector = rng.choice(list(VECTORS))
        login = rng.choices(["no", "yes", "unknown"], weights=[4, 4, 2])[0]
        impact = rng.choice(list(IMPACT))
        parts = [VECTORS[vector][rng.randrange(3)].format(c=rng.choice(COMPONENTS)),
                 IMPACT[impact]]
        text = " ".join(parts) + " " + rng.choice(LOGIN[login])
        if rng.random() < 0.35:
            text += " " + rng.choice(DISTRACTORS)
        rows.append({"id": f"CVE-2099-{first_id + number}", "text": text.strip(),
                     "attack_vector": vector, "needs_login": login, "impact": [impact]})
    return rows
