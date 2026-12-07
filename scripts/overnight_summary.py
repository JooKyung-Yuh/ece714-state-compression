"""Margin and error placement vs orig for a list of run dirs: python overnight_summary.py DIR:model1,model2 ..."""
import json,collections,numpy as np,os,sys
C=["d0o0","d0o1","d1o0","d1o1"]; rng=np.random.default_rng(0)
def lm(d,m):
    x=collections.defaultdict(dict)
    for r in map(json.loads,open(f"{d}/margin_{m}.jsonl")): x[r["scenario_id"]][r["cond"]]=r["margin"]
    return x
def le(d,m):
    E=collections.defaultdict(lambda: collections.defaultdict(list))
    for r in map(json.loads,open(f"{d}/{m}.jsonl")): E[r["scenario_id"]][r["cond"]].append(r["category"]!="correct")
    return E
pl=lambda A:((A[:,2]-A[:,0])+(A[:,3]-A[:,1])).mean()/2
cf=lambda A:((A[:,1]-A[:,0])+(A[:,3]-A[:,2])).mean()/2
def bs(A,f):
    return np.percentile([f(A[rng.integers(0,len(A),len(A))]) for _ in range(2000)],[2.5,97.5])
for d,ms in [(a.split(":")[0],a.split(":")[1].split(",")) for a in sys.argv[1:]]:
    o=lm(d,"orig"); oe=le(d,"orig") if os.path.exists(f"{d}/orig.jsonl") else None
    for m in ms:
        out=[m]
        if os.path.exists(f"{d}/margin_{m}.jsonl"):
            x=lm(d,m); s=[k for k in x if all(c in x[k] and c in o[k] for c in C)]
            D=np.array([[o[k][c]-x[k][c] for c in C] for k in s]); O=np.array([[o[k][c] for c in C] for k in s]); X=O-D
            n0,f0=O[:,:2].mean(),O[:,2:].mean(); n1,f1=X[:,:2].mean(),X[:,2:].mean()
            out.append("n=%d mplace %.2f [%.2f,%.2f] near %+.0f%% far %+.0f%% relFN %+.2f"%(len(s),pl(D),*bs(D,pl),100*(n1/n0-1),100*(f1/f0-1),(1-f1/f0)-(1-n1/n0)))
        if oe and os.path.exists(f"{d}/{m}.jsonl"):
            x=le(d,m); s=sorted(set(oe)&set(x))
            A=np.array([[np.mean(x[k][c]) for c in C] for k in s]); B=np.array([[np.mean(oe[k][c]) for c in C] for k in s])
            out.append("err %s eplace %.3f [%.3f,%.3f] econf %.3f"%(np.round(A.mean(0),3),pl(A-B),*bs(A-B,pl),cf(A-B)))
        print(d.split("/")[-1]," | ".join(out))
