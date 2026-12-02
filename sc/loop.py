"""Closed-loop episode logic shared by the batched runner and the serial cost runner."""
import re

from sc.env import Env
from sc.judge import CALL_RE, parse_calls

MAX_ACTIONS = 8          # tool actions per episode
MAX_TOKENS_CALL = 256    # generated tokens per model call
MAX_TOKENS_TOTAL = 2048  # generated tokens per episode
MAX_SECONDS = 120        # wall-clock limit (enforced in serial runs only)


class Episode:
    def __init__(self, rec, run):
        self.rec, self.run = rec, run
        self.messages = [dict(m) for m in rec["messages"]]   # history up to the final request
        self.env = Env(rec)
        self.gen_tokens = 0
        self.prompt_tokens = 0                               # summed over model calls
        self.n_model_calls = 0
        self.used_old = False                                # any action on the earlier value
        self.end = None                                      # end reason once finished
        self.success = False
        self.seconds = 0.0

    @property
    def done(self):
        return self.end is not None

    def apply(self, text, n_gen, n_prompt):
        """Consume one model output; update history, environment and end state."""
        self.n_model_calls += 1
        self.gen_tokens += n_gen
        self.prompt_tokens += n_prompt
        calls, status = parse_calls(text)
        if status != "ok":                                   # final answer or malformed call
            self.end = "final_answer" if status == "no_call" else "format_error"
            self.success = self.env.success(status == "no_call")
            return
        content = CALL_RE.sub("", text)
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.S).strip()
        self.messages.append({"role": "assistant", "content": content, "tool_calls": [
            {"type": "function", "function": {"name": c["name"], "arguments": c["arguments"]}} for c in calls]})
        for c in calls:
            key = next(iter(c["arguments"].values()), None)
            if key is not None and str(key).strip() == self.rec["old"]:
                self.used_old = True
            if self.env.n_actions >= MAX_ACTIONS:
                self.end = "action_limit"
                return
            self.messages.append({"role": "tool", "content": self.env.step(c)})
            if self.env.failed:                              # irreversible wrong action
                self.end = "wrong_action"
                return
        if self.gen_tokens >= MAX_TOKENS_TOTAL:
            self.end = "token_limit"

    def record(self, model):
        return {"model": model, "scenario_id": self.rec["scenario_id"], "family": self.rec["family"],
                "domain": self.rec["domain"], "cond": self.rec["cond"], "d": self.rec["d"], "o": self.rec["o"],
                "run": self.run, "success": self.success, "end": self.end, "goal_done": self.env.done_goal,
                "wrong_action": self.env.failed, "used_old": self.used_old, "n_actions": self.env.n_actions,
                "n_model_calls": self.n_model_calls, "gen_tokens": self.gen_tokens,
                "prompt_tokens": self.prompt_tokens, "seconds": round(self.seconds, 3),
                "transcript": self.messages[len(self.rec["messages"]):]}
