"""Post hoc general-ability check: mean token NLL on text unrelated to the task.

Sets: WikiText-103 test (raw text, 1,024-token chunks) and UltraChat test_sft
conversations 2000+ (chat template; rows 0-1999 were used for healing).
Lower is better; compare each pruned model with the full model.
"""
import argparse
import glob
import json
import os

import pyarrow.parquet as pq
import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--models", required=True)          # comma list name=path
ap.add_argument("--tokenizer", required=True)
ap.add_argument("--wiki", required=True)            # wikitext test parquet
ap.add_argument("--chat", required=True)            # dir with UltraChat parquet files
ap.add_argument("--n", type=int, default=200)
ap.add_argument("--out", required=True)
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.tokenizer)
text = "".join(r["text"] for r in pq.read_table(a.wiki).to_pylist())
ids = tok(text, add_special_tokens=False)["input_ids"]
wiki = [ids[i:i + 1024] for i in range(0, len(ids) - 1024, 1024)][:a.n]
rows = pq.read_table(sorted(glob.glob(os.path.join(a.chat, "test_sft*.parquet")))[0]).slice(2000, a.n).to_pylist()
chat = [tok.apply_chat_template(r["messages"], tokenize=True, enable_thinking=False)[:1024] for r in rows]


@torch.no_grad()
def nll(model, seqs):
    tot, cnt = 0.0, 0
    for s in seqs:
        x = torch.tensor([s], device="cuda:0")
        lp = F.log_softmax(model(input_ids=x).logits[0, :-1].float(), dim=-1)
        tot -= lp.gather(1, x[0, 1:, None]).sum().item()
        cnt += len(s) - 1
    return tot / cnt


res = {}
for spec in a.models.split(","):
    name, path = spec.split("=")
    m = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16, device_map="cuda:0").eval()
    res[name] = {"wiki_nll": nll(m, wiki), "chat_nll": nll(m, chat)}
    print(name, json.dumps(res[name]), flush=True)
    del m
    torch.cuda.empty_cache()
os.makedirs(os.path.dirname(a.out), exist_ok=True)
json.dump(res, open(a.out, "w"), indent=1)
