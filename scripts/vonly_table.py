"""Value-only margin table (12/14): near/far means, Δplacement with scenario and family-cluster bootstrap CIs.
Run from the server runs/ directory: python vonly_table.py   (reads <set>/vmargin_<model>.jsonl and sonly/)
"""
import json, numpy as np
from collections import defaultdict
C4 = ["d0o0","d0o1","d1o0","d1o1"]
def L(p, C):
    x = defaultdict(dict)
    for r in map(json.loads, open(p)): x[r["scenario_id"]][r["cond"]] = r["margin"]
    return {s:[v[c] for c in C] for s,v in x.items() if all(c in v for c in C)}
rng = np.random.default_rng(0)
def dp(O, X): return (O[:,2:].mean()-X[:,2:].mean())-(O[:,:2].mean()-X[:,:2].mean())
for d, ms in [("hold",["sim1","sim4","map1","map2","wanda30","wanda50","wanda60","wanda50_taskcal","wanda50_uc2","awq","nf4","rand4_3","mag50"]),
              ("m2_q14",["bi2","map1","map2","wanda50"]),
              ("m2_granite",["sim1","relmap1","blk0","blk2","blk3","blk4","wanda50"])]:
    o = L(f"{d}/vmargin_orig.jsonl", C4)
    O0 = np.array(list(o.values()))
    print(f"## {d} orig n={len(o)} near {O0[:,:2].mean():.2f} far {O0[:,2:].mean():.2f}")
    for m in ms:
        x = L(f"{d}/vmargin_{m}.jsonl", C4); s = sorted(set(o)&set(x))
        O = np.array([o[k] for k in s]); X = np.array([x[k] for k in s])
        fam = np.array([k.rsplit("-",1)[0] for k in s]); fu = np.unique(fam); idx = {f: np.where(fam==f)[0] for f in fu}
        bs = [dp(O[i],X[i]) for i in (rng.integers(0,len(s),len(s)) for _ in range(2000))]
        bc = []
        for _ in range(2000):
            i = np.concatenate([idx[f] for f in rng.choice(fu, len(fu))]); bc.append(dp(O[i],X[i]))
        n0,f0,n1,f1 = O[:,:2].mean(),O[:,2:].mean(),X[:,:2].mean(),X[:,2:].mean()
        a,b = np.percentile(bs,[2.5,97.5]); c,e = np.percentile(bc,[2.5,97.5])
        print(f"{m} n={len(s)} near {n0:.2f}->{n1:.2f} ({100*(n1/n0-1):+.0f}%) far {f0:.2f}->{f1:.2f} ({100*(f1/f0-1):+.0f}%) dplace {dp(O,X):+.2f} scen[{a:+.2f},{b:+.2f}] fam[{c:+.2f},{e:+.2f}] nfam={len(fu)}")
C6 = ["d0g0","d0g1","d0g2","d1g0","d1g1","d1g2"]
print("## sonly (value-only), orig -> comp per cell, drop [95% CI], P(m>0) comp")
for base, ms in [("orig",["sim1","map2","wanda50","awq","nf4"]),("q14_orig",["q14_map2"])]:
    o = L(f"sonly/vmargin_{base}.jsonl", C6)
    for m in ms:
        x = L(f"sonly/vmargin_{m}.jsonl", C6); s = sorted(set(o)&set(x))
        O = np.array([o[k] for k in s]); X = np.array([x[k] for k in s]); D = O-X
        bs = np.array([D[rng.integers(0,len(s),len(s))].mean(0) for _ in range(2000)]); lo,hi = np.percentile(bs,[2.5,97.5],axis=0)
        for j,c in enumerate(C6[:3]):
            print(f"{m} {c} {O[:,j].mean():.2f}->{X[:,j].mean():.2f} ({100*(X[:,j].mean()/O[:,j].mean()-1):+.0f}%) drop {D[:,j].mean():.2f} [{lo[j]:.2f},{hi[j]:.2f}] P {(O[:,j]>0).mean():.3f}->{(X[:,j]>0).mean():.3f}")
