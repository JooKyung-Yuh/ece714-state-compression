"""Fixed tool-call parser and deterministic answer checker.

The parser never repairs output. Error categories (mutually exclusive):
  correct, no_call, format_error, wrong_tool, stale_value, wrong_arg
`stale_value` = target argument equals the earlier value (invalidated target
value when o=1, unrelated distractor value when o=0).
"""
import json
import re

from sc import domains as D

CALL_RE = re.compile(r"<tool_call>(.*?)</tool_call>", re.S)
CATEGORIES = ["correct", "no_call", "format_error", "wrong_tool", "stale_value", "wrong_arg"]


def parse_calls(text):
    """Return (calls, status): status in {'ok', 'no_call', 'format_error'}."""
    if "<tool_call>" not in text:
        return [], "no_call"                                  # plain text answer
    if text.count("<tool_call>") != text.count("</tool_call>"):
        return [], "format_error"                             # unclosed tag (e.g. truncated)
    calls = []
    for body in CALL_RE.findall(text):
        try:
            obj = json.loads(body.strip())
        except json.JSONDecodeError:
            return [], "format_error"                         # not valid JSON
        if not isinstance(obj, dict) or not isinstance(obj.get("name"), str) \
                or not isinstance(obj.get("arguments"), dict):
            return [], "format_error"                         # missing name / arguments object
        calls.append({"name": obj["name"], "arguments": obj["arguments"]})
    return calls, "ok"


def _type_ok(value, json_type):
    """JSON-schema type check for the two types we use."""
    if json_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, str)


def _norm(v):
    """Comparison form: strings case/space-insensitive, ints as is."""
    return v.strip().casefold() if isinstance(v, str) else v


def args_match(call, expected):
    """True iff the call has exactly the expected argument names, types and values."""
    params = D.TOOLS[expected["name"]][1]
    args = call["arguments"]
    if set(args) != set(params):
        return False
    for k, v in args.items():
        if not _type_ok(v, params[k][0]) or _norm(v) != _norm(expected["arguments"][k]):
            return False
    return True


def classify(text, rec):
    """Category of a single next-command output plus diagnostic fields."""
    calls, status = parse_calls(text)
    out = {"n_calls": len(calls), "target_value": None}
    if status != "ok":
        return {**out, "category": status}
    first = calls[0]                                          # the evaluated next command
    exp = rec["expected"]
    tv = first["arguments"].get(rec["target_arg"])
    out["target_value"] = tv if isinstance(tv, (str, int)) else None
    if first["name"] != exp["name"]:
        return {**out, "category": "wrong_tool"}
    if args_match(first, exp):
        return {**out, "category": "correct"}
    if tv is not None and _norm(str(tv)) == _norm(rec["old"]):
        return {**out, "category": "stale_value"}            # used the earlier value
    return {**out, "category": "wrong_arg"}
