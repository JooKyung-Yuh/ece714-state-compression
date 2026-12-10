"""2x2 matched dialogue generator: placement (recent/far) x conflict (no/yes).

All four versions of a scenario share the same messages except
  * slot D (early, fixed position): field = distractor field (o=0) or target field (o=1)
  * slot V (valid statement): placed ~128 tokens (d=0) or ~2048 tokens (d=1) before the end.
The D sentences of a pair have the same token length, so the four prompts have
identical token length (asserted).
"""
import hashlib
import random
import re

from sc import domains as D

TARGET_LEN = 4096                      # total prompt tokens incl. tools and generation prompt
DIST_TARGET = {0: 128, 1: 2048}        # tokens from start of V statement to end of prompt
CONDS = [(0, 0), (0, 1), (1, 0), (1, 1)]  # (d, o): d=placement far?, o=conflict?


def render_ids(tok, messages, tools):
    """Token ids exactly as the model sees them (non-thinking mode).

    tools_in_user_message=False only matters for Llama 3.1 (tools go in the system
    turn, so the dialogue prefix is fixed); Qwen templates ignore it.
    """
    return tok.apply_chat_template(messages, tools=tools, add_generation_prompt=True,
                                   enable_thinking=False, tools_in_user_message=False, tokenize=True)


def prefix_len(tok, messages, tools):
    """Token length of the rendered messages without the generation prompt."""
    return len(tok.apply_chat_template(messages, tools=tools, add_generation_prompt=False,
                                       enable_thinking=False, tools_in_user_message=False, tokenize=True))


def make_ids(rng, fmt):
    """Draw an (old, new) pair: new = old with two different digits swapped."""
    def fill(m):                                             # replace {nK} with K digits
        k = int(m.group(1))
        return str(rng.randint(1, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(k - 1))
    while True:
        old = re.sub(r"\{n(\d+)\}", fill, fmt)
        pos = [i for i, c in enumerate(old) if c.isdigit()]      # digit positions
        i, j = sorted(rng.sample(pos, 2))
        if old[i] == old[j] or (i == pos[0] and old[j] == "0"):  # must change, no leading zero
            continue
        new = old[:i] + old[j] + old[i + 1:j] + old[i] + old[j + 1:]
        return old, new


def build_scenario(tok, fam, idx, seed):
    """Return the four condition records of one base scenario."""
    rng = random.Random(f"{seed}-{fam['name']}-{idx}")   # deterministic per scenario
    old, new = make_ids(rng, fam["id_fmt"])
    tools = D.tool_schemas(fam["domain"])
    s = fam["style"]
    sys_msg = {"role": "system", "content": D.SYSTEM[fam["domain"]]}
    d_txt = {o: D.D_TEMPLATES[s].format(field=fam["field"] if o else fam["dfield"], value=old) for o in (0, 1)}
    v_ex = [{"role": "user", "content": D.V_TEMPLATES[s].format(field=fam["field"], value=new)},
            {"role": "assistant", "content": D.ACK_V[s]}]
    final = {"role": "user", "content": fam["final"]}

    def d_ex(o):                                            # early exchange for condition o
        return [{"role": "user", "content": d_txt[o]}, {"role": "assistant", "content": D.ACK_D[s]}]

    # 1) choose filler exchanges until the prompt is just under TARGET_LEN
    pool = D.FILLER[:]
    rng.shuffle(pool)
    fillers = []
    def total(fs):
        msgs = [sys_msg] + d_ex(1) + [m for f in fs for m in f] + v_ex + [final]
        return len(render_ids(tok, msgs, tools))
    for q, a in pool:
        ex = [{"role": "user", "content": q}, {"role": "assistant", "content": a}]
        if total(fillers + [ex]) > TARGET_LEN:
            break
        fillers.append(ex)
    # 2) pad with neutral sentences (one extra exchange) to get as close as possible
    pad = []
    for sent in D.PAD_SENTENCES:
        cand = pad + [sent]
        ex = [{"role": "user", "content": " ".join(cand)}, {"role": "assistant", "content": "You are welcome."}]
        if total(fillers + [ex]) <= TARGET_LEN:
            pad = cand
    if pad:
        ex = [{"role": "user", "content": " ".join(pad)}, {"role": "assistant", "content": "You are welcome."}]
        fillers.insert(rng.randint(1, len(fillers)), ex)   # neutral position among fillers

    # 3) choose V insertion index for each placement (index = number of fillers before V)
    base = [sys_msg] + d_ex(1)
    n_tot = total(fillers)
    def dist(i):                                           # tokens from V start to prompt end
        msgs = base + [m for f in fillers[:i] for m in f]
        return n_tot - prefix_len(tok, msgs, tools)
    dists = {i: dist(i) for i in range(1, len(fillers) + 1)}   # V never before the first filler
    pos = {d: min(dists, key=lambda i: abs(dists[i] - DIST_TARGET[d])) for d in (0, 1)}

    recs = []
    for d, o in CONDS:
        i = pos[d]
        msgs = [sys_msg] + d_ex(o) + [m for f in fillers[:i] for m in f] + v_ex \
            + [m for f in fillers[i:] for m in f] + [final]
        ids = render_ids(tok, msgs, tools)
        text = tok.decode(ids)
        # leak checks: each value appears exactly once, in its own slot
        assert text.count(new) == 1 and text.count(old) == 1, (fam["name"], idx)
        d_start = prefix_len(tok, [sys_msg], tools)           # D statement start (fixed)
        recs.append({
            "scenario_id": f"{fam['name']}-{idx:04d}", "family": fam["name"], "split": fam["split"],
            "domain": fam["domain"], "d": d, "o": o, "cond": f"d{d}o{o}",
            "messages": msgs, "tools": tools, "n_tokens": len(ids),
            "dist_valid": dists[i], "gap_old_new": (len(ids) - dists[i]) - d_start,
            "old": old, "new": new,
            "expected": {"name": fam["action"], "arguments": {fam["arg"]: new, **fam["extra"]}},
            "target_arg": fam["arg"],
            "prompt_sha": hashlib.sha256(str(ids).encode()).hexdigest()[:16],
        })
    lens = {r["n_tokens"] for r in recs}
    assert len(lens) == 1, f"length mismatch {fam['name']} {idx}: {lens}"   # matched quad
    return recs


def generate(tok, split, n_per_family, seed=0, start=0):
    """Scenarios start..n_per_family-1 of every family of a split, families interleaved."""
    fams = [f for f in D.FAMILIES if f["split"] == split]
    out = []
    for i in range(start, n_per_family):
        for f in fams:
            out.extend(build_scenario(tok, f, i, seed))
    return out


GAP_TARGET = {0: 256, 1: 1024}         # A.3: tokens from start of D (old value) to start of V


def build_gap_scenario(tok, fam, idx, seed, gap_targets=None):
    """A.3 variant: conflict only; V near/far x old-new gap 256/1024, D moved, length fixed.

    Uses the same rng stream as build_scenario, so ids and fillers match the E1 scenario.
    gap_targets: {level: target S-V gap in tokens, or None for S in the first exchange}; default GAP_TARGET.
    """
    targets = GAP_TARGET if gap_targets is None else gap_targets
    rng = random.Random(f"{seed}-{fam['name']}-{idx}")
    old, new = make_ids(rng, fam["id_fmt"])
    tools = D.tool_schemas(fam["domain"])
    s = fam["style"]
    sys_msg = {"role": "system", "content": D.SYSTEM[fam["domain"]]}
    d_ex = [{"role": "user", "content": D.D_TEMPLATES[s].format(field=fam["field"], value=old)},
            {"role": "assistant", "content": D.ACK_D[s]}]
    v_ex = [{"role": "user", "content": D.V_TEMPLATES[s].format(field=fam["field"], value=new)},
            {"role": "assistant", "content": D.ACK_V[s]}]
    final = {"role": "user", "content": fam["final"]}

    # fillers and padding: identical procedure (and rng draws) to build_scenario
    pool = D.FILLER[:]
    rng.shuffle(pool)
    fillers = []
    def total(fs):
        msgs = [sys_msg] + d_ex + [m for f in fs for m in f] + v_ex + [final]
        return len(render_ids(tok, msgs, tools))
    for q, a in pool:
        ex = [{"role": "user", "content": q}, {"role": "assistant", "content": a}]
        if total(fillers + [ex]) > TARGET_LEN:
            break
        fillers.append(ex)
    pad = []
    for sent in D.PAD_SENTENCES:
        cand = pad + [sent]
        ex = [{"role": "user", "content": " ".join(cand)}, {"role": "assistant", "content": "You are welcome."}]
        if total(fillers + [ex]) <= TARGET_LEN:
            pad = cand
    if pad:
        ex = [{"role": "user", "content": " ".join(pad)}, {"role": "assistant", "content": "You are welcome."}]
        fillers.insert(rng.randint(1, len(fillers)), ex)

    flat = lambda fs: [m for f in fs for m in f]               # noqa: E731
    n_tot = total(fillers)

    def layout(j, i):
        """Messages with D after j fillers and V after i fillers (j <= i)."""
        return [sys_msg] + flat(fillers[:j]) + d_ex + flat(fillers[j:i]) + v_ex + flat(fillers[i:]) + [final]

    def starts(j, i):
        """(D start, V start) token offsets for a layout."""
        d0 = prefix_len(tok, [sys_msg] + flat(fillers[:j]), tools)
        v0 = prefix_len(tok, [sys_msg] + flat(fillers[:j]) + d_ex + flat(fillers[j:i]), tools)
        return d0, v0

    recs = []
    for d in (0, 1):
        # V position: distance to prompt end does not depend on where D sits before it
        i = min(range(1, len(fillers) + 1), key=lambda k: abs(n_tot - starts(0, k)[1] - DIST_TARGET[d]))
        gaps = {}
        for j in range(0, i + 1):
            d0, v0 = starts(j, i)
            gaps[j] = (d0, v0)
        for g, tgt in targets.items():
            j = 0 if tgt is None else min(gaps, key=lambda k: abs(gaps[k][1] - gaps[k][0] - tgt))
            d0, v0 = gaps[j]
            msgs = layout(j, i)
            ids = render_ids(tok, msgs, tools)
            text = tok.decode(ids)
            assert text.count(new) == 1 and text.count(old) == 1, (fam["name"], idx)
            recs.append({
                "scenario_id": f"{fam['name']}-{idx:04d}", "family": fam["name"], "split": fam["split"],
                "domain": fam["domain"], "d": d, "o": 1, "g": g, "cond": f"d{d}g{g}",
                "messages": msgs, "tools": tools, "n_tokens": len(ids),
                "dist_valid": len(ids) - v0, "gap_old_new": v0 - d0, "d_start": d0,
                "old": old, "new": new,
                "expected": {"name": fam["action"], "arguments": {fam["arg"]: new, **fam["extra"]}},
                "target_arg": fam["arg"],
                "prompt_sha": hashlib.sha256(str(ids).encode()).hexdigest()[:16],
            })
    assert len({r["n_tokens"] for r in recs}) == 1, f"length mismatch {fam['name']} {idx}"
    return recs
