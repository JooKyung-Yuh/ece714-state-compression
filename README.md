# Same Perplexity, Different Memory: How Compression Damages the Use of Distant Conversational Values

JooKyung Yuh · ECE714 Final Project · December 2026

Code and analysis for the paper. We ask whether compressing a language model damages one specific ability that
tool-calling agents depend on: using, in a later tool call, a value the user gave much earlier in the conversation.

<p align="center">
  <img src="figs/teaser.png" width="760" alt="Mean near and far margin of Qwen3-8B before and after compression">
</p>

**Figure 1.** Mean margin (nats; log P(valid value) − log P(stale value)) before and after compressing Qwen3-8B,
with the change from the original in parentheses. Open circles: the valid value is about 130 tokens before the tool
call (near). Filled circles: about 2,050 tokens before (far). Conversation length is fixed. Numbers under each method
are the increase in WikiText NLL. Held-out 1,024 scenarios, quote-inclusive margin.

## Summary

We build a 2 × 2 task that fixes conversation length at about 4,090 tokens and varies only two things: where the
valid value appears (near or far from the final request) and whether an outdated value for the same slot was given
earlier (stale or not). We measure the generation error rate of the tool call and a forced-prefix margin, the log
probability of the valid value minus that of the stale value at the argument position.

- In Qwen3-8B, layer pruning and Wanda damage the use of far values much more than near ones. Removing one block
  chosen by Block Influence (BI-1) raises WikiText NLL by only 0.02 nats, yet the far + stale error rate goes from
  9.7% to 39%.
- At the same NLL increase (+0.02), Wanda 30% moves far margin from 12.33 to 11.72 nats (−5%) while BI-1 moves it to
  4.91 nats (−60%). The damage is not predicted by perplexity.
- 4-bit quantization (AWQ, NF4) shows no such positional damage.
- In Qwen3-14B, Qwen2.5-7B and Granite-3.3-8B, the same pattern appears when blocks chosen by a sensitivity map
  (built on pilot conversation types) are removed. The map predicts sublayer sensitivity on held-out types
  (rank correlation 0.89).
- The conclusions hold on a second data seed, with margin re-measured on value tokens only, and with confidence
  intervals clustered by conversation type. Four of eight preregistered predictions were correct; the paper reports
  the wrong ones.

## Main result (Qwen3-8B, held-out, 1,024 scenarios)

Generation error rate by cell (%) and mean margin in nats, with the change from the original in parentheses
(margin includes the closing quote token; see Table 9 of the paper for value-token margins).

| method | ΔNLL | near | near + stale | far | far + stale | near margin | far margin |
|---|---|---|---|---|---|---|---|
| original | – | 1.1 | 0.0 | 11.5 | 9.7 | 19.13 | 12.33 |
| BI-1 (block 20) | +0.02 | 3.9 | 4.2 | 22.5 | **39.2** | 13.38 (−30%) | **4.91 (−60%)** |
| Map-2 (blocks 10, 13) | +0.12 | 6.2 | 6.9 | 20.5 | 28.2 | 15.81 (−17%) | 6.51 (−47%) |
| Wanda 30% | +0.02 | – | – | – | – | 19.35 (+1%) | 11.72 (−5%) |
| Wanda 50% | +0.22 | 1.5 | 1.0 | 18.2 | 32.7 | 16.03 (−16%) | 5.10 (−59%) |
| AWQ 4-bit | +0.05 | 5.3 | 0.6 | 11.2 | 12.6 | 21.36 (+12%) | 12.96 (+5%) |
| NF4 4-bit | +0.04 | 3.8 | 0.4 | 9.7 | 10.7 | 21.28 (+11%) | 14.72 (+19%) |

## Task design

| | no stale value | stale value present |
|---|---|---|
| **near** (valid value ≈ 130 tokens back) | `d0o0` | `d0o1` |
| **far** (valid value ≈ 2,050 tokens back) | `d1o0` | `d1o1` |

Every scenario is rendered in all four cells at the same length. "No stale value" means no correction: the same
number appears once under another slot name (for example a voucher reference instead of a booking reference).
The held-out set has 16 conversation types × 64 scenarios; pilot and calibration use other types.

- **Generation error rate**: the generated tool call is parsed and checked against the valid value (`sc/judge.py`).
- **Margin**: the tool call is forced up to the argument; margin = log P(valid) − log P(stale), summed over the
  value tokens. Larger is better, 0 is indifferent, negative prefers the stale value (`scripts/run_margin.py`).
- **Δplacement**: loss at far minus loss at near, relative to the original model. Subtracting near removes the
  general weakening of the model.

## Repository layout

| path | contents |
|---|---|
| `sc/` | library: dialogue generator (`generator.py`), tool schemas, conversation types and templates (`domains.py`), tool-call parser and checker (`judge.py`), call formats per model family (`formats.py`), bootstrap statistics (`stats.py`), closed-loop environment (`env.py`, `loop.py`) |
| `scripts/` | entry points for data generation, compression, evaluation and analysis (table below) |
| `results/` | analysis outputs as JSON, with bootstrap intervals |
| `figs/`, `talk/figs/` | figures; `talk/paper_figs.py` draws the paper figures |
| `docs/LOG.md` | experiment log in time order: every preregistered prediction is written before the run, and wrong ones are kept |
| `tests/` | tests for the tool-call checker |

## Setup

Experiments ran on single 48 GB GPUs (RTX 6000 Ada and RTX A6000) with PyTorch 2.9.0, vLLM 0.11.1 and
Transformers 4.57.1.

```bash
pip install -r requirements.txt
```

Models are pulled from the Hugging Face Hub: `Qwen/Qwen3-8B`, `Qwen/Qwen3-8B-AWQ`, `Qwen/Qwen3-14B`,
`Qwen/Qwen2.5-7B-Instruct`, `ibm-granite/granite-3.3-8b-instruct`.

## Reproducing the experiments

Each step writes JSONL or JSON; pass your own paths. `--help` lists every option. The commands show the pipeline;
the exact commands, flags and run order used for the paper are recorded in `docs/LOG.md`.

**0. Models and public data.** The compression scripts read the model from a local folder.

```bash
huggingface-cli download Qwen/Qwen3-8B --local-dir models/Qwen3-8B
huggingface-cli download HuggingFaceH4/ultrachat_200k --repo-type dataset --include "data/test_sft-*" --local-dir data/heal
huggingface-cli download Salesforce/wikitext --repo-type dataset --include "wikitext-103-raw-v1/test-*" --local-dir data/heal
```

**1. Data (§3).** Three splits with disjoint conversation types: pilot (builds the sensitivity map), calibration,
and evaluation (held-out scenarios 64–127 of each type). Each scenario becomes four dialogues, one per cell, of equal
length. Generation is deterministic: these commands reproduce the paper's prompts exactly.

```bash
python scripts/generate.py --tokenizer models/Qwen3-8B --split eval  --start 64 --n-per-family 128 --out data/eval_hold.jsonl
python scripts/generate.py --tokenizer models/Qwen3-8B --split pilot --n-per-family 16 --out data/pilot.jsonl
python scripts/generate.py --tokenizer models/Qwen3-8B --split calib --n-per-family 32 --out data/calib.jsonl
python scripts/generate_gap.py --tokenizer models/Qwen3-8B --out data/gap96.jsonl                  # S–V gap control (§6.9)
```

**2. Compression (§5.1).** Output paths must include a folder.

```bash
python scripts/score_layers.py --model models/Qwen3-8B --data data/calib.jsonl --cond d0o0 --out runs/scores/calib_d0o0.json
python scripts/prune.py --src models/Qwen3-8B --scores runs/scores/calib_d0o0.json --method sim --k 1 --out models/bi1   # BI-1
# sensitivity map: remove each block alone on pilot data (36 blocks; split the list across GPUs)
python scripts/layer_sweep.py --model models/Qwen3-8B --data data/pilot.jsonl --configs none,0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35 --out runs/sweep/part_a.jsonl
python scripts/analyze_sweep.py --files "runs/sweep/part_*.jsonl" --out runs/analysis/map.json
python scripts/prune.py --src models/Qwen3-8B --scores runs/scores/calib_d0o0.json --method manual --layers 10,13 --k 2 --out models/map2
python scripts/wanda.py --src models/Qwen3-8B --calib data/heal --sparsity 0.5 --out models/wanda50   # UltraChat rows 0-127
python scripts/quant_nf4.py --src models/Qwen3-8B --out models/nf4
```

AWQ uses the published checkpoint `Qwen/Qwen3-8B-AWQ`.

**3. Evaluation (§4).** Generation error rate (four samples and one greedy output per record), forced-prefix margin,
and general language-modeling loss. Run the original model the same way with `--model models/Qwen3-8B --name orig`.

```bash
python scripts/run_nextcmd.py --model models/bi1 --name bi1 --tokenizer models/Qwen3-8B --data data/eval_hold.jsonl --out runs/hold/bi1.jsonl
python scripts/run_margin.py  --model models/bi1 --name bi1 --tokenizer models/Qwen3-8B --data data/eval_hold.jsonl --out runs/hold/margin_bi1.jsonl
python scripts/run_margin.py  --model models/bi1 --name bi1 --tokenizer models/Qwen3-8B --data data/eval_hold.jsonl --out runs/hold/vmargin_bi1.jsonl --no-quote   # value tokens only (§6.8)
python scripts/general_check.py --models orig=models/Qwen3-8B,bi1=models/bi1 --tokenizer models/Qwen3-8B \
  --wiki data/heal/wikitext-103-raw-v1/test-00000-of-00001.parquet --chat data/heal/data --out runs/general.json
```

**4. Analysis.**

| paper | script |
|---|---|
| Table 6, Fig. 3a (error rates, error Δplacement) | `analyze_nextcmd.py` |
| Table 6 margins, Fig. 1, Fig. 3b, Fig. 4 | `margin_contrast.py`, `talk/paper_figs.py` |
| Table 9 (value-token margin, type-clustered CIs) | `audit_vonly.py`, `audit_ci.py` |
| §6.8 position-binned NLL | `pos_nll.py` |
| §6.9 S–V gap control | `generate_gap.py`, `audit_vonly.py` |
| Table 10, Fig. 5 (recency probe, distance curve) | `make_probes.py`, `make_distance.py`, `analyze_mech.py` |
| Fig. 7 (sublayer sensitivity) | `sublayer_sweep.py`, `analyze_ablation.py` |
| Table 13, Fig. 9 (Wanda on attention or MLP only) | `wanda.py --modules attn|mlp` |
| Fig. 10 (logit lens) | `logit_lens.py`, `lens_summary.py` |
| P(m>0) and baseline-matched placement | `analyze_matched.py` |
| S-only control (V fixed, S moved) | `generate_gap.py --s-start`, `analyze_sonly.py` |

Model weights, generated dialogues and per-scenario outputs are not in this repository because of their size.
The analysis outputs in `results/` are enough to redraw most tables.

## Limitations

- Generation error rate is judged only for the Qwen models; other families are compared on margin.
- Conversations are synthetic: 24 types built from templates, numeric slots only, about 4,090 tokens.
- The stale value always sits in the first exchange, so the current design cannot fully separate forgetting a
  distant valid value from failing to order two values outside the recent window.
- Several analyses (recency probe, distance curve, attention-only Wanda) were done after seeing results and are
  marked post hoc in the paper and in `docs/LOG.md`.

## Use of AI tools

Code, experiment runs, statistics, figures and paper drafts were produced with Anthropic Claude (Claude Code and
claude.ai) under the author's direction. The author set the research questions and design, reviewed every result,
and rechecked the reported numbers. Details are in the paper's "Use of AI Tools" section.

## Citation

```bibtex
@misc{yuh2026sameperplexity,
  title  = {Same Perplexity, Different Memory: How Compression Damages the Use of Distant Conversational Values},
  author = {Yuh, JooKyung},
  year   = {2026},
  note   = {ECE714 Final Project},
  url    = {https://github.com/JooKyung-Yuh/ece714-state-compression}
}
```
