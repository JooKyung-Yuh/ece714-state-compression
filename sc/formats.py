"""Model-specific tool-call formats, mapped onto the Hermes form the judge reads.

hermes: <tool_call>{"name": ..., "arguments": {...}}</tool_call>  (Qwen2.5, Qwen3)
llama:  {"type": "function", "name": ..., "parameters": {...}}, optionally after <|python_tag|>
        (Llama 3.1). The call is the first JSON object; text after it (the model often
        continues past <|eom_id|> because vLLM stops only at the tokenizer EOS) is ignored.
hermes_first: Hermes form, but only the first JSON object after the first <tool_call> counts
        (Hermes-3-Llama keeps writing after the call; same rule as for llama).
granite: <|tool_call|>[{"name": ..., "arguments": {...}}] (Granite 3.3); the special token may be stripped
        on decode, so a bare JSON list or object also counts. Only the first call is read.
"""
import json

FORCED = {   # forced prefix up to the opening quote of the target value (margin metric)
    "hermes": '<tool_call>\n{"name": "%s", "arguments": {"%s": "',
    "llama": '{"type": "function", "name": "%s", "parameters": {"%s": "',   # Llama 3.1's own form
}
FORCED["hermes_first"] = FORCED["hermes"]
FORCED["granite"] = '<|tool_call|>[{"name": "%s", "arguments": {"%s": "'


def to_hermes(text, fmt):
    """Rewrite a raw output so that sc.judge.classify can score it; never repairs JSON."""
    if fmt == "hermes":
        return text
    if fmt == "hermes_first":
        i = text.find("<tool_call>")
        if i < 0:
            return text                                       # plain answer -> no_call
        body = text[i + len("<tool_call>"):].lstrip()
        try:
            obj, _ = json.JSONDecoder().raw_decode(body)
        except json.JSONDecodeError:
            return text                                       # broken JSON -> format_error
        return "<tool_call>\n" + json.dumps(obj) + "\n</tool_call>"
    if fmt == "granite":
        body = text.replace("<|tool_call|>", "").strip()
        if not body.startswith(("[", "{")):
            return text                                       # plain answer -> no_call
        try:
            obj, _ = json.JSONDecoder().raw_decode(body)
        except json.JSONDecodeError:
            return "<tool_call>" + body                       # broken JSON -> format_error
        if isinstance(obj, list) and obj:
            obj = obj[0]
        return "<tool_call>\n" + json.dumps(obj) + "\n</tool_call>"
    body = text.replace("<|python_tag|>", "").strip()
    if not body.startswith("{"):
        return text                                           # plain answer -> no_call
    try:
        obj, _ = json.JSONDecoder().raw_decode(body)          # first object only
    except json.JSONDecodeError:
        return "<tool_call>" + body                           # unclosed -> format_error
    if not isinstance(obj, dict) or "parameters" not in obj:
        return "<tool_call>" + body
    return "<tool_call>\n" + json.dumps({"name": obj.get("name"), "arguments": obj["parameters"]}) + "\n</tool_call>"
