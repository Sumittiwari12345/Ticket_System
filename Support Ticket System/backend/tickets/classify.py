"""
LLM-based ticket classification. Falls back to rule-based classifier if LLM is unavailable.
Prompt is included for review as per assignment requirements.
"""
import json
import os
import re
from django.conf import settings

# --- LLM PROMPT (included for review) ---
CLASSIFY_PROMPT = """You are a support ticket classification engine. Analyze the user's support ticket description and respond with ONLY valid JSON, no other text.

RULES:
- category: exactly one of: billing, technical, account, general
  - billing: payment failures, refunds, invoices, subscription issues, charges, pricing
  - technical: bugs, crashes, errors, performance, API failures, system issues
  - account: login, password reset, account lock, authentication, profile
  - general: inquiries, feedback, feature requests, or unclear

- priority: exactly one of: low, medium, high, critical
  - low: minor, no urgency, informational
  - medium: affects usage but workaround exists
  - high: blocks important functionality or impacts many users
  - critical: system unusable, financial loss, security breach, severe outage

Respond with ONLY this JSON (lowercase values, no markdown, no code fences):
{"category": "<one of billing|technical|account|general>", "priority": "<one of low|medium|high|critical>"}
"""


def classify_with_llm(description: str) -> dict | None:
    """Call LLM API. Returns {"suggested_category": "...", "suggested_priority": "..."} or None on failure."""
    api_key = getattr(settings, "LLM_API_KEY", None) or os.environ.get("LLM_API_KEY")
    if not api_key or not description or not description.strip():
        return None
    provider = getattr(settings, "LLM_PROVIDER", "openai") or os.environ.get("LLM_PROVIDER", "openai")
    try:
        if provider == "openai":
            return _classify_openai(api_key, description.strip())
        return None
    except Exception:
        return None


def _classify_openai(api_key: str, description: str) -> dict | None:
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": CLASSIFY_PROMPT},
                {"role": "user", "content": description},
            ],
            max_tokens=80,
        )
        text = (resp.choices[0].message.content or "").strip()
        text = re.sub(r"^```\w*\n?", "", text).strip()
        text = re.sub(r"\n?```\s*$", "", text).strip()
        data = json.loads(text)
        cat = (data.get("category") or "").lower()
        prio = (data.get("priority") or "").lower()
        valid_cat = cat in ("billing", "technical", "account", "general")
        valid_prio = prio in ("low", "medium", "high", "critical")
        if valid_cat and valid_prio:
            return {"suggested_category": cat, "suggested_priority": prio}
    except Exception:
        pass
    return None


# --- Rule-based fallback (no API key or LLM failure) ---
def _match_any(text: str, patterns: list) -> bool:
    lower = text.lower().strip()
    return any(re.search(p, lower, re.I) for p in patterns)

BILLING = [r"payment\s*fail", r"refund", r"invoice", r"subscription", r"charge", r"transaction", r"pricing", r"billing"]
TECHNICAL = [r"bug", r"crash", r"error", r"performance", r"slow", r"API\s*fail", r"broken", r"not\s*working", r"freeze"]
ACCOUNT = [r"login", r"password\s*reset", r"account\s*lock", r"authentication", r"can't\s*log\s*in"]
CRITICAL_S = [r"system\s*down", r"outage", r"security\s*breach", r"unusable", r"emergency"]
HIGH_S = [r"block", r"urgent", r"major\s*issue", r"cannot\s*work"]
LOW_S = [r"inquiry", r"feedback", r"suggestion", r"minor", r"no\s*rush"]


def classify_fallback(description: str) -> dict:
    """Rule-based classification when LLM is unavailable."""
    d = (description or "").strip()
    if not d:
        return {"suggested_category": "general", "suggested_priority": "medium"}
    if _match_any(d, BILLING):
        category = "billing"
    elif _match_any(d, ACCOUNT):
        category = "account"
    elif _match_any(d, TECHNICAL):
        category = "technical"
    else:
        category = "general"
    if _match_any(d, CRITICAL_S):
        priority = "critical"
    elif _match_any(d, HIGH_S):
        priority = "high"
    elif _match_any(d, LOW_S):
        priority = "low"
    else:
        priority = "high" if category != "general" else "medium"
    return {"suggested_category": category, "suggested_priority": priority}
