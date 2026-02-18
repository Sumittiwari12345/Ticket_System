"""
Production-grade support ticket classification engine.
Returns only valid JSON: {"category": "...", "priority": "..."}
"""
import json
import re
from typing import Literal

Category = Literal["billing", "technical", "account", "general"]
Priority = Literal["low", "medium", "high", "critical"]

# Category signals (order matters: more specific first)
BILLING_SIGNALS = [
    r"payment\s*fail", r"refund", r"invoice", r"subscription\s*(issue|problem|cancel)",
    r"charge(s|d)?", r"transaction", r"pricing", r"billing", r"overcharge",
    r"double\s*charge", r"recurring\s*payment", r"card\s*declined", r"payment\s*method",
]
TECHNICAL_SIGNALS = [
    r"bug", r"crash", r"error", r"exception", r"performance", r"slow", r"timeout",
    r"system\s*malfunction", r"API\s*fail", r"integration\s*fail", r"broken",
    r"not\s*working", r"doesn't\s*work", r"won't\s*load", r"freeze", r"freezing",
]
ACCOUNT_SIGNALS = [
    r"login", r"log\s*in", r"sign\s*in", r"password\s*reset", r"forgot\s*password",
    r"account\s*lock", r"locked\s*out", r"authentication", r"auth\s*fail",
    r"profile\s*update", r"change\s*email", r"change\s*password", r"2fa", r"mfa",
    r"can't\s*log\s*in", r"cannot\s*access\s*account",
]

# Priority signals (critical and high first)
CRITICAL_SIGNALS = [
    r"system\s*down", r"outage", r"security\s*breach", r"data\s*leak", r"hack",
    r"financial\s*loss", r"unusable", r"complete\s*failure", r"all\s*users\s*affected",
    r"production\s*down", r"critical\s*outage", r"emergency",
]
HIGH_SIGNALS = [
    r"block(s|ed|ing)", r"cannot\s*work", r"can't\s*work", r"major\s*issue",
    r"affects\s*many", r"multiple\s*users", r"important\s*functionality",
    r"urgent", r"asap", r"immediately",
]
LOW_SIGNALS = [
    r"informational", r"inquiry", r"question", r"feedback", r"suggestion",
    r"minor", r"cosmetic", r"when\s*you\s*can", r"no\s*rush", r"just\s*curious",
]


def _match_any(text: str, patterns: list[str]) -> bool:
    lower = text.lower().strip()
    return any(re.search(p, lower, re.I) for p in patterns)


def _classify_category(description: str) -> Category:
    if not (description or description.strip()):
        return "general"
    d = description.strip()
    if _match_any(d, BILLING_SIGNALS):
        return "billing"
    if _match_any(d, ACCOUNT_SIGNALS):
        return "account"
    if _match_any(d, TECHNICAL_SIGNALS):
        return "technical"
    return "general"


def _classify_priority(description: str, category: Category) -> Priority:
    if not (description or description.strip()):
        return "medium"
    d = description.strip()
    if _match_any(d, CRITICAL_SIGNALS):
        return "critical"
    if _match_any(d, HIGH_SIGNALS):
        return "high"
    if _match_any(d, LOW_SIGNALS):
        return "low"
    # Defaults by category
    if category == "billing":
        return "high"  # payment issues are typically high
    if category == "technical":
        return "high"  # bugs often block usage
    if category == "account":
        return "high"  # login/access is important
    return "medium"


def classify(description: str) -> dict[str, str]:
    """
    Classify a support ticket description.
    Returns dict with keys "category" and "priority" (valid JSON-serializable).
    """
    category = _classify_category(description)
    priority = _classify_priority(description, category)
    return {"category": category, "priority": priority}


def classify_json(description: str) -> str:
    """
    Classify and return strict JSON string only.
    No markdown, no code fences, no extra text.
    """
    result = classify(description)
    return json.dumps(result, separators=(",", ":"))


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        ticket = " ".join(sys.argv[1:])
        print(classify_json(ticket))
    else:
        # Read from stdin
        ticket = sys.stdin.read().strip()
        if ticket:
            print(classify_json(ticket))
