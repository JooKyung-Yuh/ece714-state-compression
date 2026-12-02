"""Resettable synthetic tool environment for closed-loop runs.

Both the earlier value and the valid value exist as entities, so acting on the
wrong one "succeeds" at the software level but fails the task. Any mutating
action other than the requested one on the right entity is irreversible and
ends the episode as a failure.
"""
import json

from sc import domains as D
from sc.judge import args_match


class Env:
    def __init__(self, rec):
        self.rec = rec
        self.exp = rec["expected"]
        self.ids = {rec["old"], rec["new"]}                  # both entities exist
        self.done_goal = False                               # requested action applied correctly
        self.failed = False                                  # irreversible wrong action happened
        self.n_actions = 0

    def step(self, call):
        """Apply one parsed call; returns the tool result as a JSON string."""
        self.n_actions += 1
        name, args = call["name"], call["arguments"]
        if name not in D.DOMAIN_TOOLS[self.rec["domain"]]:
            return json.dumps({"error": f"unknown tool {name}"})
        desc, params, mutating = D.TOOLS[name]
        missing = [p for p in params if p not in args]
        if missing:
            return json.dumps({"error": f"missing arguments: {missing}"})
        key = next(iter(params))                              # first param = entity key
        ent = str(args[key]).strip()
        if not mutating:                                      # read-only lookup
            if ent in self.ids:
                return json.dumps({key: ent, "status": "active"})
            return json.dumps({"error": f"{key} {ent} not found"})
        if ent not in self.ids:
            return json.dumps({"error": f"{key} {ent} not found"})   # no state change
        if name == self.exp["name"] and args_match(call, self.exp):
            already = self.done_goal
            self.done_goal = True
            return json.dumps({"status": "already done" if already else "success", key: ent})
        self.failed = True                                     # wrong entity or wrong action
        return json.dumps({"status": "success", key: ent})

    def success(self, final_answer_given):
        """Task success: goal state, no irreversible mistake, final answer within limits."""
        return self.done_goal and not self.failed and final_answer_given
