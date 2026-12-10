"""Select blocks from saved scores and write a depth-pruned checkpoint.

sim : remove the k blocks with the lowest BI score at once (ties -> lower index).
lorp: LoRP selection ported from daniel-eai/LoRP @234b525 (lib/layer_select.py,
      get_pruned_layer_lorp) on our similarity matrix; defaults kept
      (RLS-guided K, spectral clustering random_state=0, layers 0 and N-1 protected).
"""
import argparse
import glob
import json
import os
import re
import shutil

import numpy as np
from safetensors.torch import load_file, save_file


def select_sim(bi, k):
    """Return the k block indices with the lowest Block Influence (ties broken by index)."""
    return sorted(sorted(range(len(bi)), key=lambda i: (bi[i], i))[:k])


def select_rerank(bi, drop, k, pool):
    """Post hoc: among the `pool` lowest-BI blocks keep the k whose single removal
    lowers the pilot forced-prefix margin least (drop from analyze_sweep.py)."""
    cand = [i for i in select_sim(bi, pool) if bi[i] != float("inf")]
    return sorted(sorted(cand, key=lambda i: (drop[str(i)], i))[:k])


def rls_to_k(rls):                                       # LoRP paper §5.1 policy
    return 2 if rls >= 1.0 else 3 if rls >= 0.7 else 4


def select_lorp(S, k, random_state=0):
    """LoRP-style selection: cluster blocks by similarity matrix S, then drop redundant ones."""
    from sklearn.cluster import SpectralClustering
    S = np.array(S, dtype=np.float64)
    n = len(S)
    np.fill_diagonal(S, 1.0)
    rls = float(-np.log2(S[np.triu_indices(n, k=1)].mean()))   # eqs. 5-6
    K = rls_to_k(rls)
    aff = (S + 1.0) / 2.0                                       # eq. 7
    np.fill_diagonal(aff, 1.0)
    raw = SpectralClustering(n_clusters=K, affinity="precomputed", random_state=random_state,
                             assign_labels="kmeans").fit_predict(aff)
    remap = {}
    for l in range(n):                                          # re-index clusters by depth
        remap.setdefault(int(raw[l]), len(remap))
    labels = [remap[int(c)] for c in raw]
    members = {c: [l for l in range(n) if labels[l] == c] for c in range(K)}
    protected = {0, n - 1}

    def red(l, mem):                                            # eq. 8
        o = [m for m in mem if m != l]
        return float(np.mean([S[l, m] for m in o])) if o else -np.inf

    def resid(rem):                                             # eq. 10
        if len(rem) < 2:
            return -np.inf
        return float(np.mean([S[rem[i], rem[j]] for i in range(len(rem)) for j in range(i + 1, len(rem))]))

    cand = {c: sorted([l for l in m if l not in protected], key=lambda x: -red(x, m)) for c, m in members.items()}
    ptr = {c: 0 for c in cand}
    pruned = []
    for c in sorted(cand):                                      # stage 1: one per cluster
        if len(pruned) >= k:
            break
        if ptr[c] < len(cand[c]):
            pruned.append(cand[c][ptr[c]])
            ptr[c] += 1
    while len(pruned) < k:                                      # stage 2: residual allocation
        best, bm = None, -np.inf
        for c, m in members.items():
            if ptr[c] >= len(cand[c]):
                continue
            mu = resid([x for x in m if x not in pruned])
            if mu > bm:
                best, bm = c, mu
        if best is None:
            best = next(c for c in sorted(cand) if ptr[c] < len(cand[c]))
        pruned.append(cand[best][ptr[best]])
        ptr[best] += 1
    return sorted(pruned), {"rls": rls, "K": K, "labels": labels}


def write_pruned(src, dst, removed):
    """Copy checkpoint without the removed blocks, renumbering the rest in order."""
    os.makedirs(dst, exist_ok=True)
    cfg = json.load(open(os.path.join(src, "config.json")))
    n = cfg["num_hidden_layers"]
    keep = [i for i in range(n) if i not in set(removed)]
    new_idx = {old: new for new, old in enumerate(keep)}
    pat = re.compile(r"^model\.layers\.(\d+)\.(.*)$")
    weight_map = {}
    for shard in sorted(glob.glob(os.path.join(src, "*.safetensors"))):
        sd, out = load_file(shard), {}
        for key, t in sd.items():
            m = pat.match(key)
            if m:
                old = int(m.group(1))
                if old not in new_idx:
                    continue                                   # dropped block
                key = f"model.layers.{new_idx[old]}.{m.group(2)}"
            out[key] = t
        name = os.path.basename(shard)
        save_file(out, os.path.join(dst, name), metadata={"format": "pt"})
        weight_map.update({k: name for k in out})
    json.dump({"metadata": {}, "weight_map": weight_map},
              open(os.path.join(dst, "model.safetensors.index.json"), "w"), indent=1)
    cfg["num_hidden_layers"] = len(keep)
    cfg["max_window_layers"] = len(keep)
    cfg["pruned_layers"] = sorted(removed)                       # provenance
    json.dump(cfg, open(os.path.join(dst, "config.json"), "w"), indent=2)
    for f in os.listdir(src):                                    # tokenizer + generation config
        if f.endswith((".json", ".txt", ".model")) and f not in ("config.json", "model.safetensors.index.json"):
            shutil.copy(os.path.join(src, f), dst)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--scores", required=True)
    ap.add_argument("--method", choices=["sim", "lorp", "rerank", "random", "manual"], required=True)
    ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sweep", default=None)               # rerank: analyze_sweep.py output
    ap.add_argument("--pool", type=int, default=36)        # rerank: candidate pool (lowest BI)
    ap.add_argument("--seed", type=int, default=0)         # random: control selection
    ap.add_argument("--layers", default=None)              # manual: comma list chosen in advance
    a = ap.parse_args()
    sc = json.load(open(a.scores))
    if a.method == "sim":
        removed, info = select_sim(sc["bi"], a.k), {}
    elif a.method == "rerank":
        blocks = json.load(open(a.sweep))["blocks"]
        drop = {b: v["mean_drop"] for b, v in blocks.items() if "+" not in b}
        bi = [x if str(i) in drop and i not in (0, len(sc["bi"]) - 1) else float("inf")
              for i, x in enumerate(sc["bi"])]                  # end blocks stay, as in LoRP
        removed, info = select_rerank(bi, drop, a.k, a.pool), {"sweep": a.sweep, "pool": a.pool}
    elif a.method == "random":                                  # control: k blocks, ends kept
        import random
        removed = sorted(random.Random(a.seed).sample(range(1, len(sc["bi"]) - 1), a.k))
        info = {"seed": a.seed}
    elif a.method == "manual":                                  # blocks named before evaluation
        removed, info = sorted(int(x) for x in a.layers.split(",")), {}
    else:
        removed, info = select_lorp(sc["lorp_S"], a.k)
    print(json.dumps({"method": a.method, "k": a.k, "removed": removed, **info}))
    write_pruned(a.src, a.out, removed)
    json.dump({"method": a.method, "k": a.k, "removed": removed, "scores": a.scores, **info},
              open(os.path.join(a.out, "pruning_info.json"), "w"), indent=1)
