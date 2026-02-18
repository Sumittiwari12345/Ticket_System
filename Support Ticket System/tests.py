"""Tests for the ticket classification engine."""
import json
from classifier import classify, classify_json


def test_output_format():
    desc = "App keeps crashing on startup."
    r = classify(desc)
    assert "category" in r and "priority" in r
    assert r["category"] in ("billing", "technical", "account", "general")
    assert r["priority"] in ("low", "medium", "high", "critical")
    parsed = json.loads(classify_json(desc))
    assert parsed == r


def test_billing():
    assert classify("I was charged twice")["category"] == "billing"
    assert classify("Refund request for order #123")["category"] == "billing"
    assert classify("Payment failed with card declined")["category"] == "billing"


def test_technical():
    assert classify("The app crashes when I open settings")["category"] == "technical"
    assert classify("API returns 500 error")["category"] == "technical"
    assert classify("Performance is very slow")["category"] == "technical"


def test_account():
    assert classify("I cannot log in to my account")["category"] == "account"
    assert classify("Password reset not working")["category"] == "account"
    assert classify("Account locked after wrong password")["category"] == "account"


def test_general():
    assert classify("Where is the documentation?")["category"] == "general"
    assert classify("Feature request: dark mode")["category"] == "general"


def test_priority_critical():
    r = classify("System down for all users, production outage")
    assert r["priority"] == "critical"


def test_json_only():
    out = classify_json("Login failed")
    assert out.startswith("{") and out.endswith("}")
    assert "\n" not in out
    assert "```" not in out
    json.loads(out)


if __name__ == "__main__":
    for name in dir():
        if name.startswith("test_"):
            fn = globals()[name]
            if callable(fn):
                fn()
    print("All tests passed.")
