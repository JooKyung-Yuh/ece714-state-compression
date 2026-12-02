"""Checks for the parser, checker and environment (run: python3 -m pytest tests)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sc.env import Env  # noqa: E402
from sc.judge import classify  # noqa: E402

REC = {"domain": "orders", "old": "331854", "new": "133854", "target_arg": "order_id",
       "expected": {"name": "cancel_order", "arguments": {"order_id": "133854"}}}


def call(name, **args):
    import json
    return "<tool_call>\n" + json.dumps({"name": name, "arguments": args}) + "\n</tool_call>"


def test_categories():
    assert classify(call("cancel_order", order_id="133854"), REC)["category"] == "correct"
    assert classify(call("cancel_order", order_id="331854"), REC)["category"] == "stale_value"
    assert classify(call("cancel_order", order_id="999"), REC)["category"] == "wrong_arg"
    assert classify(call("cancel_order", order_id=133854), REC)["category"] == "wrong_arg"   # type
    assert classify(call("hold_order", order_id="133854"), REC)["category"] == "wrong_tool"
    assert classify("Sure, I cancelled it.", REC)["category"] == "no_call"
    assert classify("<tool_call>\n{bad json}\n</tool_call>", REC)["category"] == "format_error"
    assert classify("<tool_call>\n{\"name\": \"cancel_order\"", REC)["category"] == "format_error"


def test_env():
    e = Env(REC)
    assert "active" in e.step({"name": "get_order_status", "arguments": {"order_id": "133854"}})
    e.step({"name": "cancel_order", "arguments": {"order_id": "133854"}})
    assert e.success(True) and not e.success(False)
    e = Env(REC)
    e.step({"name": "cancel_order", "arguments": {"order_id": "331854"}})   # wrong order
    assert e.failed and not e.success(True)
    e = Env(REC)
    e.step({"name": "cancel_order", "arguments": {"order_id": "000"}})      # not found
    assert not e.failed
