# Research log

Times are KST. "Pre-registered" = fixed in proposal v3.1 (2026-10-26) or written here
before the result it governs was seen. "Post hoc" = decided after seeing that result.

## 2026-12-03

### Setup decisions
- Models: `Qwen/Qwen3-8B` (bf16), `Qwen/Qwen3-8B-AWQ` (vLLM picks `awq_marlin`, runs with bf16
  activations, so no fp16 reference model is needed; App. 5.3 condition not triggered).
- Software: vLLM 0.11.1, transformers 4.57.1 (system site; the user-site 4.52.3 is excluded with
  `PYTHONNOUSERSITE=1` because vLLM 0.11.1 fails to import with it), torch 2.9.0+cu129.
- Prefix reuse: vLLM v1 implements `n=4` as child requests that only share the prompt computation
  through the prefix cache. Prefix caching is therefore on, with a unique `cache_salt` per request,
  so no prefix is reused across requests (the proposal's intent) while the 4 samples of one request
  share one prefill. Margin scoring runs with prefix caching off.
- Data: 16 eval families x 128 scenarios x 4 conditions (2,048 scenarios generated; N chosen from
  the pilot). Pilot: 4 separate families x 16. Calibration: 4 separate families x 32 = 128 inputs,
  523,715 tokens per set (inputs are 4,078-4,096 tokens, not exactly 4,096).
- Placement achieved (generator check): recent 93-158 tokens (mean ~127), far 2,015-2,080 (mean ~2,048).

### Calibration result (E2, pre-registered comparison)
- Baseline set (`d0o0`, value just before the request) and history set (`d1o1`, far + conflict)
  select the **same** four blocks: 18, 20, 31, 32. The history-dependent 4-layer model is therefore
  identical to `sim4`; the proposal's alternative outcome "selected layers stay the same" (Sec. 6.2).
  E2 becomes a comparison of BI rankings between the two sets (post hoc analysis).
- sim8 removes 2, 16, 17, 18, 20, 30, 31, 32. LoRP-8 (ported from daniel-eai/LoRP @234b525, defaults:
  RLS-guided K, layers 0 and 35 protected) gives RLS = 0.746 -> K = 3, removes 5, 17, 18, 28-32.
  (The LoRP paper reports RLS 0.685 for Qwen3-8B on C4; our calibration text differs.)

### Added after the proposal, before any eval-set result (user decision "A", 2026-12-03 00:17)
- Continuous margin metric: force `<tool_call>{"name": action, "arguments": {"arg": "` and score
  log P(valid value) - log P(earlier value) over the value tokens + closing quote.
- Positioning against Compress and Forget (arXiv 2608.18578, Shahrabi-Farahani & Rahmati, 2026-08-19):
  bitsandbytes NF4 raises proactive interference (Qwen2.5-7B 81.0% -> 68.3% under high interference),
  but the effect is specific to word-type distractors and **reverses under a numeric control**.
  Our values are digit strings, so a null or reversed AWQ effect would be consistent with that report.
- Floor-effect risk: arXiv 2611.00877 reports function calling collapsing after depth pruning in
  1-2B models; checked in the pilot below.

### Pilot (E0)
- orig, sampled (256 per cell): d0o0 0/256, d0o1 0/256, d1o0 6/256 stale, d1o1 4/256 stale errors.
- Pilot next-command error rates (sampled, 256 per cell = 64 scenarios x 4 samples):

  | model | d0o0 | d0o1 | d1o0 | d1o1 | main failure |
  |---|---|---|---|---|---|
  | orig | 0.000 | 0.000 | 0.023 | 0.016 | stale value |
  | sim4 | 0.375 | 0.418 | 0.477 | 0.629 | format error (missing closing brace, value usually right) + stale value |
  | sim8 | 1.000 | 1.000 | 1.000 | 1.000 | no tool call at all (rambling text) |
  | lorp8 | 1.000 | 1.000 | 1.000 | 1.000 | no tool call at all |
  | awq | 0.000 | 0.000 | 0.016 | 0.000 | stale value |

  sim4 vs orig (pilot, 2,000 bootstrap reps): Delta_placement +0.137 [+0.059, +0.215],
  Delta_conflict +0.102 [+0.031, +0.168]. Stale-value contrast: placement +0.158, conflict +0.049.
- 8-layer models collapse (floor), as warned by arXiv 2611.00877. Following App. D, the collapse is
  reported as is; the forced-prefix margin still measures value preference for them.

### Sample size (decided before any eval-set run)
- Pilot scenario-level SD of the sim4 contrasts: placement 0.360, conflict 0.316. Normal-approx power
  for a 5 pp effect at per-test alpha 0.025 (Holm, 2 tests): N=512 -> 0.82 / 0.91, N=1024 -> 0.99 / 1.00.
  With SD x1.5, N=512 drops to 0.44 / 0.56. The proposal asks for robustness to plausible variance,
  so **N = 1024** (64 scenarios per eval family) is fixed for E1. No further enlargement or early stop.

### Post hoc additions (decided after the pilot)
- Secondary "lenient value" metric: target value extracted by regex from malformed calls, to separate
  JSON-format failure from value choice (sim4's dominant error is a missing brace). Not a primary test.
- Dose-response (k = 1, 2, 3 blocks by the same BI ranking) as an explanatory small experiment.

### Pilot, post hoc re-analysis (lenient value metric, decided after seeing the pilot)
- Target value read by regex after the expected tool name, ignoring JSON validity. Counts per cell
  (sampled, 256 each; "old" in o=0 is the distractor-field value):

  | model | d0o0 new/old | d0o1 | d1o0 | d1o1 |
  |---|---|---|---|---|
  | orig | 256/0 | 256/0 | 250/6 | 252/4 |
  | sim4 | 248/8 | 256/0 | 204/52 | 152/104 |
  | awq | 256/0 | 256/0 | 252/4 | 256/0 |

  No sampled output of these three models lacks a readable target value. With format errors set
  aside, sim4's value errors are all earlier-value choices: Delta_placement +0.270 [+0.191, +0.354],
  Delta_conflict +0.090 [+0.031, +0.145] (2,000 reps). The conflict effect appears only with the far
  placement (d0: -0.031, d1: +0.203).
- Forced-prefix margin, orig (vLLM): d0o0 +22.38, d0o1 +19.12, d1o0 +15.96, d1o1 +12.57. The uncompressed
  model's preference for the valid value already falls with distance and conflict, below the
  error ceiling.

### A.3 gap data (pre-registered design, generated 2026-12-03)
- `data/gap96.jsonl`: 96 scenarios (16 eval families x idx 0-5, same values as E1), conflict only,
  V near/far x old-new gap. Achieved: near 97-158 / far 2,021-2,080 tokens; gap 225-288 (mean 257) and
  989-1,056 (mean 1,025). All four layouts are feasible; D always follows the tool block (808 tokens).

## 2026-12-03 (afternoon)

### E1 main result, pre-registered (N=1024 scenarios, 4 samples each, B=10,000)
- Sampled error rate by cell:

  | model | d0o0 | d0o1 | d1o0 | d1o1 |
  |---|---|---|---|---|
  | orig | 0.018 | 0.002 | 0.107 | 0.100 |
  | sim4 | 0.256 | 0.309 | 0.510 | 0.728 |
  | awq | 0.052 | 0.006 | 0.113 | 0.126 |
  | sim8 | 1.000 | 1.000 | 1.000 | 1.000 |

- Primary (sim4 vs orig): Delta_placement +0.243 [+0.222, +0.264], Delta_conflict +0.147 [+0.132, +0.163];
  no bootstrap replicate reached the observed |t| (p < 1e-4), Holm-adjusted p < 2e-4 for both.
  Greedy mode agrees (+0.240, +0.158).
- AWQ: error contrasts null (placement -0.003 [-0.013, +0.007], conflict -0.005 [-0.015, +0.004]); the
  stale-value conflict contrast is small but positive, +0.020 [+0.012, +0.027] (secondary).
- sim8: floor (no tool call); its negative placement contrast is a floor artifact (orig rises, sim8 cannot).
- Unlike the pilot, orig is not at the ceiling on the eval families: 10-11% errors at the far placement,
  concentrated in trv_checkin (446 errors, asks for the booking reference again) and ord_expedite (243).
  The coordinator's suggestion to stretch context to 8-16K for the ceiling is therefore not needed.
- Post hoc lenient metric (format ignored): sim4 Delta_placement +0.369, Delta_conflict +0.163; sim4 at
  d1o1 picks the earlier value in 2,623 of 4,096 samples vs 1,333 valid.

### Pilot margins and dose-response (post hoc, explanatory)
- Mean margin by cell (pilot, vLLM). Compression mostly shifts the margin down in every cell; the
  far+conflict cell starts lowest and crosses zero first (k >= 5):

  | model | d0o0 | d0o1 | d1o0 | d1o1 | placement | conflict |
  |---|---|---|---|---|---|---|
  | orig | +22.38 | +19.12 | +15.96 | +12.57 | -6.49 | -3.33 |
  | sim1 | +15.89 | +12.87 | +9.24 | +4.45 | -7.54 | -3.91 |
  | sim2 | +13.89 | +10.88 | +8.56 | +3.86 | -6.18 | -3.85 |
  | sim3 | +13.43 | +11.70 | +7.16 | +1.88 | -8.05 | -3.51 |
  | sim4 | +13.27 | +12.12 | +6.24 | +1.29 | -8.93 | -3.05 |
  | sim5 | +12.51 | +8.61 | +4.55 | -2.42 | -9.50 | -5.44 |
  | sim6 | +11.22 | +7.56 | +5.02 | -2.69 | -8.23 | -5.69 |
  | sim8 | +5.49 | +4.46 | +3.35 | +0.94 | -2.83 | -1.72 |
  | lorp8 | +5.43 | +2.65 | +3.52 | +0.05 | -2.26 | -3.12 |
  | awq | +22.85 | +20.29 | +15.91 | +11.83 | -7.71 | -3.32 |

  Reading: on the margin scale sim4 adds about -2.4 to the placement effect and nothing to the conflict
  effect; most of the error-rate interaction comes from a near-uniform margin loss meeting the cell with
  the smallest margin (threshold reading). To be tested on E1 margins.

### E3 single-block removal map (pilot, HF bf16)
- Full-model margin d0o0 +22.14 ... d1o1 +12.42 (HF vs vLLM differ by < 0.3).
- Blocks whose removal hurts most when the value is far (placement contrast of the margin drop): 10 (+4.32),
  13 (+3.81), 6 (+3.76), 5 (+3.61), 14 (+3.32), 17 (+2.98). Conflict: 19 (+3.49), 15 (+2.45), 17 (+1.88).
- sim4's blocks (18, 20, 31, 32) removed together: mean drop +9.14, placement +2.35, conflict -0.31.
- Some blocks raise the margin when removed (9: -5.58, 8: -3.29, 30: -2.80, 7: -1.90).

### Layer-protection intervention (post hoc, selection on pilot only)
- rr4: among the 10 lowest-BI blocks keep the 4 with the smallest pilot margin drop -> removes 2, 16, 30, 31.
- task4: the 4 blocks (any except 0, 35) with the smallest pilot margin drop -> removes 7, 8, 9, 30.
- Evaluation on held-out eval scenarios idx 64-127 (`data/eval_hold.jsonl`, 4,096 records, never used
  in E1, the pilot or selection) for orig, sim4, rr4, task4.

### Literature notes to apply in the report (from the novelty thread, check against the originals)
- CommitKV (arXiv 2608.07855): actual title "CommitKV: Commit-Aligned KV Cache Compression for Multimodal
  Agents", v1 2026-08-11; fix the proposal's citation and description. Patodiya (2609.04748) now v3.
- Add PI-LLM (2506.08184), Mekala et al. (2505.20276), ACBench (2505.19433), 2610.24346, 2611.00877.
- Update-count axis (1/2/4/8) for a direct comparison with Compress and Forget: not run (time); future work.

## 2026-12-03 (evening)

### Operations
- 15:03-15:06 a `uv pip install peft` pulled torch 2.15 / transformers 5 into the project venv; three jobs
  started in that window crashed (pilot sim5, sim6; gap sim4). Venv restored to numpy/scipy/sklearn
  plus peft 0.17.1 and pyarrow (`--no-deps`), jobs rerun. Earlier results unaffected (started before).
- Llama 3.1 renders tools in the system turn (`tools_in_user_message=False`); its template refuses tools
  without a first user message, which the generator's prefix measurement needs.
- Server jobs now run from `scripts/gpu_queue.sh` (nohup, lock dir per GPU); the Mac can sleep.

### E1 margins (N=1024; margin = log P(valid) - log P(earlier), B=10,000)
  | model | d0o0 | d0o1 | d1o0 | d1o1 |
  |---|---|---|---|---|
  | orig | +20.69 | +17.78 | +14.40 | +10.31 |
  | sim4 | +12.15 | +9.92 | +2.78 | -2.64 |
  | awq | +23.22 | +19.81 | +15.56 | +10.73 |
  | sim8 | +5.40 | +4.23 | +2.04 | +0.30 |
- Extra margin loss (orig - comp, contrast): sim4 placement +4.08 [+3.82, +4.34], conflict +0.32 [+0.11, +0.53];
  awq placement +1.49 [+1.34, +1.64], conflict +0.62 [+0.48, +0.77]. AWQ's damage is real on the margin scale
  but stays below the decision threshold (error contrasts null).
- The pilot's "uniform shift" reading does not hold at N=1024: the placement loss is condition-specific.

### Scale dependence (post hoc, analyze_threshold.py, B=1,000)
- Logit of cell error rates, sim4 - orig: placement -1.40 [-2.36, -0.91] (reverses), conflict +1.65 [+1.25, +2.51].
  AWQ: placement -0.87 [-1.74, -0.45], conflict +0.03 [-0.41, +0.83].
  Reading: the conflict effect holds on both probability and logit scales; the placement effect holds on
  probability and margin scales but not on the logit scale (orig's far errors rise from a near-zero base).
- Per-sample prediction: condition dummies add far more than the original model's margin
  (LR 1,516 vs 64), so the original margin alone does not predict which cells break (threshold reading rejected).

### A.3 gap check (96 scenarios, conflict only, B=2,000)
- Error: orig d0g0 0.000, d0g1 0.000, d1g0 0.117, d1g1 0.091; sim4 0.326, 0.286, 0.849, 0.857.
- compression x placement +0.443 [+0.375, +0.514]; compression x old-new gap -0.003 [-0.040, +0.036].
  Margin: -6.07 [-6.85, -5.29] vs +0.03 [-0.34, +0.42]. The effect follows the distance to the valid value,
  not the old-new gap.

### Dose-response, pilot (k = 1..6 blocks by BI)
- Error by cell: sim1 0.027/0.031/0.191/0.273, sim2 0.023/0.031/0.215/0.270, sim3 0.039/0.016/0.188/0.336,
  sim4 0.375/0.418/0.477/0.629, sim5 0.711/0.664/0.812/0.887, sim6 0.676/0.605/0.707/0.828.
- Removing one block (20) already adds +0.184 [+0.113, +0.254] placement error while near-cell errors stay
  ~3%; format collapse starts at k=4.

### E5 closed loop + cost (A6000, serial, 96 scenarios x 4 conds x 4 runs; sim4 partial 1,094/1,536)
  | model | success d0o0/d0o1/d1o0/d1o1 | all-4 | J/episode | J/success | s/success | TTFT med |
  |---|---|---|---|---|---|---|
  | orig | .984/1.000/.891/.891 | .935 | 788 | 837 | 2.86 | 0.612 |
  | awq | .938/.995/.922/.878 | .927 | 604 | 647 | 2.22 | 0.739 |
  | sim4 (partial) | .751/.676/.416/.185 | .461 | 564 | 1,108 | 3.79 | 0.539 |
- Weights: orig 15.27 GiB, sim4 13.83 GiB, awq 5.71 GiB (vLLM load log). Energy: NVML counter; the
  sampled-power integral agrees within ~3%.

### Second model, Qwen2.5-7B-Instruct (256 scenarios, B=2,000)
- BI selects blocks 15, 16, 17, 25 of 28. That 4-block model collapses (no valid call in any cell), as
  sim8 does for Qwen3. orig: 0.000/0.002/0.010/0.040. k=1, 2 added to the queue.

### Healing (post hoc): sim4 + LoRA r16 self-distillation from orig, 2,000 UltraChat conversations,
  KL 0.455 -> 0.228. Evaluated on the held-out set with rr4, task4 and three random 4-block controls.

### Corrections and checks after coordinator review (2026-12-03 18:00)
- Correction: the logit reversal of the placement contrast comes from the **near** cells, where orig sits at
  the floor (0.018, 0.002 = 8/4,096), not from the far cells. The earlier sentence was wrong.
- Smoothing sensitivity (pseudo-count a = 0.5 / 0.1 / 0.01, aggregated cells): sim4 placement -1.49 / -1.51 /
  -1.52, conflict +1.72 / +1.75 / +1.75; stable because each cell has 4,096 samples.
- Value-only (lenient) logit: sim4 placement -0.09 / -0.12 / -0.12, conflict +1.73 / +1.75 / +1.76. Most of the
  strict reversal comes from format errors raising sim4's near-cell rates.
- Size: on the margin scale the placement contrast (+4.08) is about 13x the conflict contrast (+0.32). The
  conflict effect is large in error rate (+0.147) because d1o1 is the only cell whose mean margin crosses zero.
- Condition-vs-margin prediction with value errors only (format errors and missing values dropped,
  n = 15,841): LR for condition given margin 3,904 vs 436 for margin given condition; the conclusion holds.
- E5 energy per success with a scenario bootstrap (96 scenarios, 2,000 reps): orig 837 J [820, 854],
  awq 647 J [635, 661], sim4 (1,147 of 1,536 episodes) 1,119 J [1,009, 1,265].
- Cross-model comparison point: Qwen2.5 has 28 blocks, so 4 blocks = 14% (about 5 of Qwen3's 36). Compare
  models at matched removal fraction and at matched near-cell (d0o0) error, not at equal block count.

## 2026-12-03 (night)

### Held-out layer protection (eval idx 64-127, 1,024 scenarios, never used for selection; B=2,000)
  | model (removed blocks) | d0o0 | d0o1 | d1o0 | d1o1 | Delta_place | Delta_conf |
  |---|---|---|---|---|---|---|
  | orig | 0.011 | 0.000 | 0.115 | 0.097 | - | - |
  | sim4 (18,20,31,32) | 0.266 | 0.314 | 0.488 | 0.711 | +0.209 [+0.187, +0.230] | +0.150 [+0.136, +0.165] |
  | rr4 (2,16,30,31) | 0.001 | 0.000 | 0.017 | 0.018 | -0.083 [-0.093, -0.073] | +0.015 [+0.007, +0.023] |
  | task4 (7,8,9,30) | 0.099 | 0.091 | 0.265 | 0.498 | +0.187 [+0.166, +0.205] | +0.127 [+0.112, +0.143] |
- rr4 makes fewer errors than orig on the held-out set: it never answers with a question where orig asks
  again for the booking reference (no_call 425 -> 0 at the far placement) and picks the earlier value less
  (424 -> 121). Needs the general-ability check (running) and the random controls before any claim.
- task4 (blocks with the best single-block margin, ignoring BI) is worse: removing high-BI blocks costs
  general ability (near-cell errors 0.10).

### E5 final (sim4 complete, 1,536 episodes)
- sim4 success .750/.690/.435/.190, all-4 reliability .448 (orig .935), wrong irreversible action .300,
  1,095 J per success (orig 837, awq 647), 3.75 s per success (orig 2.86).

### Second models (256 scenarios, B=2,000) — the Qwen3 interaction does not replicate
- Qwen2.5-7B (28 blocks): BI removes 16 (k=1), 16+17 (k=2), 15,16,17,25 (k=4).
  orig .000/.002/.010/.040; sim1 .049/.045/.094/.093; sim2 .653/.648/.543/.520; sim4 floor; awq .000/.000/.020/.002.
  sim1 placement +0.023 [+0.006, +0.039], conflict -0.019; margin contrasts are negative (compression
  narrows the condition gaps). Damage is general, not history-specific.
- Llama-3.1-8B: first scoring wrongly marked calls as format errors because the model keeps generating after
  the call (vLLM stops only at the tokenizer EOS). Adapter now reads the first JSON object; rows rescored
  offline from the stored text (`scripts/rescore.py`), margins rerun with Llama's own call prefix.
  orig .292/.420/.304/.447 (mostly earlier/distractor values even when near; no placement effect),
  sim1 .355/.482/.341/.465, sim4 .938/.953/.950/.942 (format collapse). No history-specific compression effect.

## 2026-12-04

### Post hoc: contrasts with re-asks excluded (sampled mode, no_call samples dropped; B=1,000)
Judging so far counts a re-ask (no tool call) as an error. Dropping no_call samples and keeping scenarios
with at least one call in every cell of both models:
  | run | model | n scen | d0o0 | d0o1 | d1o0 | d1o1 | Delta_place | Delta_conf |
  |---|---|---|---|---|---|---|---|---|
  | E1 | sim4 | 975 | .264 | .324 | .517 | .751 | +0.285 [+0.264, +0.308] | +0.147 [+0.132, +0.162] |
  | E1 | awq | 953 | .001 | .000 | .040 | .078 | +0.002 [-0.006, +0.011] | +0.019 [+0.012, +0.028] |
  | hold | sim4 | 968 | .274 | .327 | .497 | .741 | +0.262 [+0.241, +0.283] | +0.151 [+0.136, +0.169] |
  | hold | rr4 | 968 | .001 | .000 | .018 | .019 | -0.038 [-0.048, -0.030] | +0.003 [-0.005, +0.010] |
  | hold | task4 | 919 | .022 | .029 | .212 | .466 | +0.254 [+0.235, +0.273] | +0.133 [+0.118, +0.148] |
- The sim4 interaction does not come from re-asks; it grows slightly once they are removed.
- AWQ: placement null, conflict small but non-zero (+0.019), same as the stale-value metric.
- Scenario sets differ by model (scenarios where a model never calls in some cell drop out); script
  `noreask.py` outside code/ on the server.

### Design confound (disclosed): the valid value is always the most recent number
In every condition the earlier value D comes before V and fillers contain no digits, so "copy the latest
number" solves the task. Probe set `scripts/make_probes.py` (eval idx 64-69, o=0, 288 records):
`late{d}` moves the distractor-field statement to just before the request (latest number is wrong);
`missing` removes V (right action: ask). Running on orig, sim4, rr4, task4.

### Post hoc: general ability (mean token NLL; WikiText-103 test 200x1,024 tokens, UltraChat test_sft rows 2000-2199)
  | model | wiki NLL | chat NLL |
  |---|---|---|
  | orig | 2.359 | 1.699 |
  | sim1 / sim2 / sim3 | 2.377 / 2.531 / 2.565 | 1.685 / 1.822 / 1.884 |
  | sim4 (18,20,31,32) | 2.696 | 1.944 |
  | rr4 (2,16,30,31) | 2.722 | 1.957 |
  | task4 (7,8,9,30) | 2.894 | 1.972 |
  | rand4_1 / rand4_2 / rand4_3 | 3.086 / 5.105 / 2.815 | 1.962 / 3.484 / 1.997 |
  | sim4_heal | 2.553 | 1.676 |
- rr4 and sim4 lose the same general ability (within 0.03 nats) yet differ completely on history
  (hold d1o1 error .711 vs .018). General perplexity does not predict history damage; which blocks are
  removed does. rr4 is not a "trade general ability for task" model.
- sim4_heal chat NLL is below orig: healing used UltraChat rows 0-1999, so the chat set is in-domain for it
  (rows disjoint); read the wiki number for healing.
- File: results/general.json.

### Post hoc: recency probes (eval idx 64-69, o=0, 8 samples each; results/mech.json)
Share of sampled answers (correct = valid value; stale_value = the distractor number; no_call = asks):
  | model | late0 correct | late1 correct | missing: asks | missing: uses distractor |
  |---|---|---|---|---|
  | orig | .919 | .315 | .156 | .461 |
  | sim4 | .529 | .055 | .000 | .581 |
  | rr4 | .773 | .146 | .000 | .648 |
  | task4 | .302 | .016 | .013 | .573 |
- Recency dominates even for orig: when the distractor is the latest number and V is far, orig takes
  the distractor 68.5% of the time. The 2x2 design cannot separate value tracking from "copy the latest
  number" (disclosed confound, now measured).
- rr4 is worse than orig on both late probes (.773 vs .919, .146 vs .315). Its near-perfect held-out
  2x2 score comes from not re-asking plus recency, not from better tracking. rr4 is not a fix.
- With the value missing, no compressed model asks (orig asks 15.6%).

### Post hoc: logit lens (orig, sim4, rr4; 384 records; layer index is position in the pruned stack)
- orig: margin near zero through layer ~21, a dip at 24-27 for near cells (-6.7 / -6.2), then the valid
  value wins in the last ~6 layers (d0o0 +20.6, d1o1 +10.4 at the output).
- sim4 loses the late rise for far cells (d1o1 +4.3 at its layer 18, -2.8 at the output); rr4 keeps it
  (+10.0). The decision forms in the last blocks of the network.

### Post hoc: block restoration (orig with blocks skipped, HF; 384 records)
  | skipped | d0o0 | d0o1 | d1o0 | d1o1 | far-near |
  |---|---|---|---|---|---|
  | none | +20.64 | +18.00 | +14.17 | +10.45 | -7.01 |
  | 18+20+31+32 (sim4) | +12.10 | +10.02 | +2.55 | -2.81 | -11.19 |
  | 18+31+32 (20 back) | +16.16 | +14.02 | +8.61 | +3.88 | -8.84 |
  | 20+31+32 (18 back) | +13.03 | +9.70 | +5.92 | +0.32 | -8.25 |
  | 18+20+32 (31 back) | +9.88 | +8.55 | +1.87 | -2.73 | -9.64 |
  | 18+20+31 (32 back) | +12.64 | +10.20 | +3.32 | -1.87 | -10.69 |
  | 2+18+31+32 | +16.40 | +14.37 | +8.01 | +3.86 | -9.45 |
  | 16+18+31+32 | +17.21 | +14.04 | +8.14 | +2.84 | -10.14 |
- Restoring 20 recovers the most margin overall; restoring 18 removes the most extra far-near gap
  (-8.25 vs -7.01 for the full model). Blocks 18 and 20 together carry the sim4 interaction; 31 and 32 add little.
- Replacing 20 by 2 or 16 is as good as restoring 20.

### Held-out controls (B=2,000; results/hold_all.json)
  | model | d0o0 | d0o1 | d1o0 | d1o1 | Delta_place | Delta_conf | margin Delta_place |
  |---|---|---|---|---|---|---|---|
  | rand4_1 (5,8,9,17) | .825 | .821 | .848 | .845 | -0.076 | +0.011 | -0.83 |
  | rand4_2 (4,6,11,24) | 1 | 1 | 1 | 1 | floor | | -2.86 |
  | rand4_3 (9,16,24,31) | .000 | .000 | .018 | .018 | -0.082 [-0.093, -0.072] | +0.015 | +1.81 |
  | sim4_heal | .045 | .016 | .183 | .380 | +0.151 [+0.133, +0.169] | +0.099 [+0.086, +0.112] | -3.78 |
  | wanda50 (50% unstructured) | .015 | .010 | .182 | .327 | +0.142 [+0.127, +0.159] | +0.085 [+0.070, +0.099] | +4.13 [+3.91, +4.33] |
- Random 4-block removal varies from collapse (rand4_1, rand4_2) to rr4-like (rand4_3). rr4's selection is
  no better than a lucky random draw on this benchmark.
- Healing lowers errors but the interaction remains (place +0.151, conflict +0.099); healed margins are all
  small (distribution flattened by distillation), so the margin contrast is not comparable.
- Wanda 50% (width, not depth) keeps near cells at orig level (.015/.010) and still breaks far and
  conflict cells: same margin placement contrast as sim4 (+4.13). General NLL 2.581 / 1.763 (better than
  sim4). History-specific damage is not limited to layer removal.

### Qwen2.5 sweep (pilot 256 records; results/sweep_q25.json)
- BI-chosen blocks 15, 16, 17, 25 have small single-block drops (-0.66, +0.56, +3.30, +0.22) and no
  positive placement contrast (17: -1.42). Placement-sensitive blocks are 4 (+2.37), 12 (+1.84), 3, 20, 18.
  Consistent with the missing history-specific damage of Qwen2.5 BI pruning.
- Queued: Qwen2.5 Wanda 50% and rerank rr4; Qwen3 Wanda 30% and 60% (dose); Wanda 50% probes.

### Checks after coordinator review (2026-12-04 ~02:00 KST)
- rand4_3 vs rr4 identical-looking scores: distinct checkpoints (removed [9,16,24,31] vs [2,16,30,31],
  different shard sizes), different error breakdowns (rr4 d1o1: 72 stale, 2 wrong_arg; rand4_3: 46 stale,
  20 wrong_arg, 7 no_call) and margins (+11.53 vs +10.44 d1o1). Texts agree on 98% of rows because most
  answers are the same correct call. Coincidence at three decimals, not a file mix-up.
- Threshold test on wanda50 (hold, results/thr_hold_wanda50.json): LR for condition given orig margin 923,
  LR for margin given condition 1,617 (sim4 on hold: 1,264 vs 81). Margin-only model predicts
  .052/.078/.160/.244, observed .015/.010/.182/.327. For Wanda the original margin explains much, but the
  conditions still add a lot: not a uniform threshold shift. Logit placement -0.64 [-1.00, -0.18] (near floor),
  logit conflict +1.88 [+1.39, +2.25].

### Pre-registered before running: Qwen2.5 blocks chosen from the placement map (2026-12-04 ~02:00 KST)
- q25_hist1 removes [4], q25_hist2 removes [4,12]: the blocks with the largest single-block placement
  contrast on the Qwen2.5 pilot sweep (+2.37, +1.84). Prediction: positive error Delta_placement (CI above 0)
  on q25 eval256, unlike BI sim1/sim2 (+0.023 and negative). If the CI includes 0 or is negative, the
  "which blocks" explanation of the Qwen2.5 null is not supported.
- Also queued: probes on all 1,024 held-out scenarios (3,072 records) for orig, sim4, wanda50, rr4, awq;
  held-out runs for awq, sim1, sim2, sim3 (general-loss vs history-damage figure); vLLM WikiText NLL for
  orig and awq (HF cannot load AWQ here; orig rerun checks agreement with the HF number).

## 2026-12-06 (results of the 2026-12-04 night queues; all jobs rc=0)

### Pre-registered Qwen2.5 prediction: confirmed (results/m2_q25_all.json, B=2,000)
  | model (removed) | d0o0 | d0o1 | d1o0 | d1o1 | Delta_place | Delta_conf |
  |---|---|---|---|---|---|---|
  | orig | .000 | .002 | .010 | .040 | | |
  | hist1 [4] | .017 | .019 | .146 | .149 | +0.106 [+0.087, +0.126] | -0.014 [-0.030, +0.004] |
  | hist2 [4,12] | .105 | .122 | .602 | .516 | +0.421 [+0.389, +0.452] | -0.051 [-0.077, -0.024] |
  | BI sim1 [16] | .049 | .045 | .094 | .093 | +0.023 [+0.006, +0.039] | -0.019 |
  | wanda50 | .015 | .002 | .043 | .060 | +0.019 [+0.002, +0.035] | -0.014 [-0.026, -0.001] |
  | rr4 [11,15,16,25] | floor (no_call 3,671, format_error 1,447 of 5,120) | | | | | |
- Removing the blocks the Qwen2.5 placement map named, chosen before evaluation, produces a large
  placement interaction; BI's blocks do not. The placement effect follows block choice in a second model.
  The conflict effect does not appear in Qwen2.5 under any compression.
- Wanda 50% in Qwen2.5: placement interaction small (+0.019). Width compression replicates only weakly there.
- Qwen2.5 rerank selection collapsed (stops calling tools): the rerank method does not transfer.

### Qwen3 held-out, all models (results/hold_all.json; NLL from general*.json)
  | model | wiki NLL | d0o0 | d0o1 | d1o0 | d1o1 | Delta_place | Delta_conf |
  |---|---|---|---|---|---|---|---|
  | orig | 2.359 | .011 | .000 | .115 | .097 | | |
  | awq | 2.409 (vLLM; orig 2.358 in vLLM) | .053 | .006 | .112 | .126 | -0.010 [-0.021, -0.000] | -0.002 [-0.011, +0.007] |
  | sim1 [20] | 2.377 | .039 | .042 | .225 | .392 | +0.168 [+0.149, +0.188] | +0.100 [+0.086, +0.114] |
  | sim2 | 2.531 | .044 | .048 | .222 | .402 | +0.166 [+0.147, +0.187] | +0.107 [+0.092, +0.121] |
  | sim3 | 2.565 | .037 | .023 | .317 | .636 | +0.346 [+0.324, +0.368] | +0.167 [+0.152, +0.182] |
  | sim4 | 2.696 | .266 | .314 | .488 | .711 | +0.209 | +0.150 |
  | wanda30 | 2.379 | .064 | .040 | .206 | .147 | +0.024 [+0.014, +0.035] | -0.027 [-0.036, -0.018] |
  | wanda50 | 2.581 | .015 | .010 | .182 | .327 | +0.142 | +0.085 |
  | wanda60 | 3.006 | .100 | .103 | .361 | .624 | +0.291 [+0.271, +0.310] | +0.148 [+0.132, +0.163] |
- Dose-response for width compression: placement +0.024 -> +0.142 -> +0.291 at 30/50/60% sparsity.
- sim1 (block 20 alone, wiki NLL +0.02) already gives placement +0.168: general loss is tiny,
  history loss is large.

### Probes on all 1,024 held-out scenarios (paired scenario bootstrap, 1,000 resamples)
  | probe | orig | sim4 | wanda50 | rr4 | awq |
  |---|---|---|---|---|---|
  | late near: correct | .910 | .514 (-0.396) | .736 (-0.175) | .746 (-0.164) | .710 (-0.200 [-0.224, -0.177]) |
  | late far: correct | .344 | .052 (-0.292) | .101 (-0.243) | .163 (-0.181) | .240 (-0.104 [-0.126, -0.080]) |
  | missing: asks | .156 | .000 | .000 | .000 | .124 (-0.033) |
  | missing: uses distractor | .458 | .601 (+0.143) | .691 (+0.233) | .660 (+0.202) | .389 (-0.069) |
- Every compressed model, AWQ included, loses field binding when the latest number is the wrong one.
  AWQ's null on the 2x2 hides a -0.20 drop on the late-near probe: the 2x2 underestimates damage because
  recency answers it. rr4 is again worse than orig.
- The 96-scenario numbers (2026-12-04) agree with these within 0.03.

### Framing notes after review (2026-12-06)
- Qwen2.5 sweep/eval separation: the placement map used q25/pilot.jsonl (4 pilot families, 64 scenarios);
  hist1/hist2 were evaluated on q25/eval256.jsonl (16 other families). No shared scenario ids or families.
  The block list was written in this log before the run (2026-12-04 ~02:00 KST entry).
- AWQ probes: the drop is larger near (-0.20) than far (-0.10; orig far is .344, near floor). Report AWQ as
  "more prone to recency interference", separate from the placement claim. No margin exists for probes.
- What holds where:
  | claim | Qwen3-8B | Qwen2.5-7B | Llama-3.1-8B |
  |---|---|---|---|
  | placement interaction from removing map-sensitive blocks | yes (BI picks them: sim1-4) | yes (hist1, hist2; BI does not pick them) | cannot judge (orig fails the task) |
  | conflict interaction | yes | no (any compression) | cannot judge |
  | width compression (Wanda 50%) placement | yes (+0.142, dose 30/50/60) | weak (+0.019) | not run |
  | recency-probe damage | all compressed models incl. AWQ | not run | not run |
- hist2 also raises near errors (.105/.122): compare at matched general NLL (Qwen2.5 NLL queued).
- Asking-back rate (orig .156 -> 0 for pruned/Wanda, AWQ .124): report as a secondary observation only.

### Connecting the experiments (2026-12-06 ~23:40 KST)
- Qwen3 map vs restoration: on the single-block map (pilot families, margin placement contrast) block 20
  ranks 13/36 (+1.03) and 18 ranks 14/36 (+0.94); by mean drop they rank 5 and 8 (+6.81, +5.18). The top
  placement blocks are 10 (+4.32), 13, 6, 5, 14, 17. So BI's blocks hurt mainly by a large overall margin
  drop, not by a placement-specific drop. Threshold test for sim1 [20] on hold (results/thr_hold_sim1.json):
  LR margin|cond 2,957 vs cond|margin 469; margin-only prediction .065/.101/.206/.325 vs observed
  .039/.042/.225/.392. Much of block 20's error-scale placement effect is "lower margins push the far cells,
  which start lower, under zero".
- Threshold-free measure: margin Delta_placement (drop larger when far). Qwen3: sim1 +1.67, sim3 +3.57,
  sim4 +4.13, wanda50 +4.13, awq +1.60. Qwen2.5: BI sim1 -1.39, hist1 +1.59 [+1.23, +1.96],
  hist2 +2.92 [+2.42, +3.43], wanda50 +0.59, awq +0.46. The Qwen2.5 prediction holds on this scale too.
- Lens split by conflict (results/mech.json): conflict gap at the output orig -3.2, sim4 -3.7, rr4 -3.9.
  Compression adds little conflict-specific margin loss; the conflict effect is mostly a probability-scale
  effect (margin conflict contrast sim4 +0.36) and has no localized mechanism here. Report as secondary.
- Gap found: the Qwen3 map's own top blocks were never removed. Pre-registered now, before running:
  map1 [10], map2 [10,13], map4 [5,6,10,13] on the held-out set (pilot families differ from hold families).
  Prediction: margin Delta_placement above sim1 (+1.67) for map1 and above sim4 (+4.13) for map4, with
  CI above 0. If not, the map predicts in Qwen2.5 only.

### Checks from looking at the figures (2026-12-07 ~00:10 KST)
- Margin-scale scatter (figs/f2): AWQ +1.60 and rand4_3 +1.81 have positive margin Delta_placement like sim1
  (+1.67) although their error contrasts are ~0 or negative; their margins stay far above zero. Only rr4 is
  negative (-0.55). Error-scale visibility depends on remaining headroom.
- orig far o1 (.097) < far o0 (.115): stale share equal (.052 both); difference is re-asks (.045 vs .059) and
  family mix (ord_expedite 21 vs 185 errors). Conflict is not easier.
- Non-additivity: blocks 7, 8, 9, 30 each raise the margin alone (sum of single drops -13.6) but task4 removes
  them jointly with a large drop. Single-block maps do not compose linearly.
- AWQ probes on the logit scale: near -1.42, far -0.51. AWQ = recency interference, not placement.
- Lens: orig near cells dip to about -8 at blocks 22-28 then flip; unexplained, reported as an observation
  (mid-layer logit lens is known to be unreliable).
- Queued (x6, x7): Qwen3 map blocks (pre-registered above), attention/MLP knockout of blocks 18, 20, 10,
  distance sweep (data/dist96.jsonl: V moved to 8 positions, dist 76-3,388 tokens, D fixed early, length fixed).

### Correction: relative margin drop (2026-12-07 ~00:30 KST)
Relative drop (orig - model) / orig per cell, placement contrast of that (far minus near):
  | model | abs margin Delta_place [CI] | rel near (o0/o1) | rel far (o0/o1) | rel Delta_place |
  |---|---|---|---|---|
  | sim1 | +1.67 [+1.45, +1.89] | +.26/+.35 | +.47/+.79 | +0.32 |
  | sim4 | +4.13 [+3.87, +4.39] | +.41/+.44 | +.81/+1.24 | +0.60 |
  | wanda50 | +4.13 [+3.91, +4.33] | +.12/+.21 | +.47/+.75 | +0.44 |
  | wanda60 | +3.47 [+3.20, +3.76] | +.31/+.47 | +.68/+1.16 | +0.53 |
  | wanda30 | +0.83 [+0.71, +0.94] | -.02/-.00 | +.05/+.05 | +0.06 |
  | awq | +1.60 [+1.46, +1.74] | -.12/-.11 | -.08/-.02 | +0.07 |
  | rand4_3 | +1.81 [+1.54, +2.06] | -.06/-.16 | +.05/-.11 | +0.08 |
  | rr4 | -0.55 [-0.77, -0.31] | +.00/+.01 | -.06/-.01 | -0.04 |
- The 2026-12-07 00:10 entry overstated AWQ and rand4_3: their positive absolute contrast comes from
  near margins going UP (AWQ near +23.1 vs orig +20.6), not from far margins going down. On the relative
  scale they are near zero. The far-specific margin loss holds for layer removal (sim1-4, task4) and
  Wanda at 50-60%, not for AWQ, rand4_3, rr4 or Wanda 30%.
- rr4 keeps orig's margins in every cell (relative change within +-0.06); its weakness shows only in the
  recency probes, so the exception is consistent: it preserves the 2x2 margins and loses field binding.
- Threshold tests side by side (hold): sim1 LR cond|margin 469 vs margin|cond 2,957 (mostly threshold);
  sim4 1,264 vs 81 and wanda50 923 vs 1,617 (conditions add a lot beyond the original margin).

## 2026-12-07

### Pre-registered Qwen3 map blocks: result (hold, B=2,000; results/hold_all.json, general_map*.json)
  | model (removed) | wiki NLL (+ vs orig) | d0o0 | d0o1 | d1o0 | d1o1 | err Delta_place | margin Delta_place |
  |---|---|---|---|---|---|---|---|
  | sim1 [20] (BI) | +0.019 | .039 | .042 | .225 | .392 | +0.168 | +1.67 [+1.45, +1.89] |
  | map1 [10] | +0.066 | .000 | .002 | .079 | .150 | +0.014 [-0.001, +0.028] | +3.51 [+3.31, +3.72] |
  | map2 [10,13] | +0.117 | .062 | .069 | .205 | .282 | +0.079 [+0.058, +0.098] | +2.50 [+2.20, +2.79] |
  | map4 [5,6,10,13] | +2.934 | 1 | 1 | 1 | 1 | floor | -3.92 |
- Prediction (margin Delta_place above sim1 for map1, above sim4 for map4, CI above 0): confirmed for map1
  (+3.51 > +1.67), positive for map2, failed for map4 (the model collapses; map blocks do not compose).
- On the error scale map1 is small (+0.014) because its near margins rise (+22.8): the far-specific margin
  loss is there but the far cells keep headroom. map1 stale-value Delta_place +0.060 [+0.047, +0.073].

### Attention vs MLP knockout (orig, 384 records, results to come in mech json)
  | knocked out | d0o0 | d0o1 | d1o0 | d1o1 | far-near |
  |---|---|---|---|---|---|
  | none | +20.67 | +18.11 | +14.10 | +10.52 | -7.08 |
  | 20 attention | +13.49 | +12.43 | +6.66 | +5.01 | -7.13 |
  | 20 MLP | +21.80 | +18.27 | +14.11 | +7.23 | -9.37 |
  | 18 attention | +15.00 | +12.59 | +7.49 | +3.98 | -8.06 |
  | 18 MLP | +18.90 | +15.10 | +11.53 | +4.78 | -8.85 |
  | 18+20 attention | +11.34 | +11.20 | +1.30 | -1.01 | -11.12 |
  | 18+20 MLP | +21.56 | +17.15 | +13.62 | +5.54 | -9.78 |
  | 10 attention | +21.57 | +18.56 | +14.42 | +10.55 | -7.58 |
  | 10 MLP | +22.81 | +19.55 | +13.21 | +8.62 | -10.27 |
- Attention of 18 and 20 carries a large general margin (near and far drop alike); knocking out both
  reproduces sim4's far-near gap (-11.12 vs -11.19).
- MLPs of 18, 20 and 10 leave near cells intact and cut the far (mostly far-conflict) cells: the
  placement-specific part sits in MLP outputs. Block 10 (map top) acts only through its MLP.
- Claim stops at "which sublayer"; what the MLP computes is not tested.

### Distance sweep (96 scenarios x 2 o x 8 positions; mean margin by distance bin, tokens)
  | model | o | <500 | 500- | 1000- | 1500- | 2000- | 2500- | 3000+ |
  |---|---|---|---|---|---|---|---|---|
  | orig | 0 | +21.3 | +15.6 | +12.7 | +13.2 | +14.1 | +13.8 | +13.8 |
  | orig | 1 | +18.9 | +12.6 | +9.0 | +10.1 | +10.6 | +10.3 | +5.0 |
  | sim1 | 0 | +15.8 | +8.6 | +4.9 | +6.9 | +8.1 | +9.8 | +13.0 |
  | sim1 | 1 | +12.9 | +3.0 | -0.1 | +1.5 | +2.6 | +5.1 | +3.6 |
  | sim4 | 0 | +12.9 | +4.4 | +1.6 | +2.6 | +2.7 | +2.7 | +4.1 |
  | sim4 | 1 | +10.8 | -0.6 | -3.8 | -3.0 | -2.8 | -2.1 | -5.8 |
  | wanda50 | 0 | +19.5 | +10.5 | +7.2 | +6.5 | +8.2 | +8.0 | +9.4 |
  | wanda50 | 1 | +15.8 | +4.8 | +1.7 | +2.5 | +3.4 | +3.3 | -0.4 |
  | awq | 0 | +23.9 | +17.2 | +14.0 | +14.5 | +15.3 | +14.9 | +15.0 |
  | awq | 1 | +21.1 | +13.5 | +9.9 | +10.9 | +11.1 | +10.8 | +5.0 |
- Not a smooth decay: margins fall within the first ~1,000 tokens and then level off. Compressed models fall
  further and sim1 recovers when V is near the start (U shape, primacy); orig is flat after 1,000.
- The 3,000+ bin for o=1 drops in every model: there V sits right after D (D is fixed early), so it also
  shrinks the D-V gap. That bin is confounded; read 500-3,000.

### Pre-registered: third model Qwen3-14B (40 blocks), started 2026-12-07 ~10:40 KST
- Pipeline: BI scores on calib (d0o0); single-block sweep on pilot (pil_ families); held-out evaluation on
  data/hold256.jsonl (eval idx 64-79, 16 eval families, 1,024 records).
- Models: orig, BI k=1,2; map k=1,2 chosen by rule (largest single-block margin placement contrast, end
  blocks excluded; logs/q14_select.py on the server); Wanda 50%.
- Prediction: map1 and map2 margin Delta_placement > 0 with CI above 0 and larger than BI k=1,2.

### Post hoc: does one linear map m' = c*m + b explain the compressed margins? (results/linear_map.json)
Motivation: Wu et al. (arXiv 2608.06564) report m' ~ c*m + b for quantized models. If that held here, the
placement effect would be a by-product of scaling. Fit per model on all 4,096 paired records (hold), then
take the far-minus-near residual (negative = far cells fall below the map), scenario bootstrap B=2,000.
  | model | c | b | R^2 | far-near residual [95% CI] |
  |---|---|---|---|---|
  | sim1 | 0.94 | -5.59 | 0.61 | -2.10 [-2.37, -1.83] |
  | sim4 | 0.62 | -4.16 | 0.33 | -6.72 [-7.01, -6.43] |
  | wanda30 | 0.96 | +0.46 | 0.87 | -1.12 [-1.24, -0.99] |
  | wanda50 | 0.85 | -2.75 | 0.51 | -5.17 [-5.42, -4.93] |
  | wanda60 | 0.62 | -3.17 | 0.32 | -6.05 [-6.35, -5.73] |
  | awq | 0.94 | +2.33 | 0.81 | -1.99 [-2.15, -1.83] |
  | rr4 | 0.61 | +6.28 | 0.44 | -2.08 [-2.32, -1.84] |
  | map1 | 0.95 | +0.52 | 0.67 | -3.83 [-4.06, -3.59] |
- With c < 1 a pure linear map predicts a larger drop for near cells (they have larger margins); the data
  show the opposite, so the map does not absorb the placement effect for any model.
- Caveat: OLS c is pulled toward 0 by within-cell noise, which by itself makes far residuals negative by
  about (1-c)*7.0 (orig far-near gap). Bound with c = 1 (pure shift): residual = raw margin Delta_place
  (sim4 -4.13, wanda50 -4.13, map1 -3.51, awq -1.60, rr4 +0.55). Layer removal and Wanda 50% stay clearly
  negative under both bounds; AWQ is small and rr4 changes sign, as before.
- Scope: quantization threshold result is prior work; what is new is that pruning adds a placement term on top.

### Pre-registered: bitsandbytes NF4 control, started 2026-12-07 10:33 KST (bai-a6000 GPU 0)
- Same hold set and scripts as AWQ. Prediction: like AWQ, |err Delta_placement| < 0.03 with CI covering 0,
  and wiki NLL increase < 0.1.

### Correction (2026-12-07 ~10:50 KST): attention vs MLP on the relative scale
Relative margin drop 1 - mean(m')/mean(m) per cell (runs/mech/sublayer.jsonl):
  | knocked out | d0o0 | d0o1 | d1o0 | d1o1 | far-near (relative) |
  |---|---|---|---|---|---|
  | 20 attention | +.35 | +.31 | +.53 | +.52 | +0.20 |
  | 20 MLP | -.05 | -.01 | -.00 | +.31 | +0.19 |
  | 18 attention | +.27 | +.31 | +.47 | +.62 | +0.26 |
  | 18 MLP | +.09 | +.17 | +.18 | +.55 | +0.24 |
  | 18+20 attention | +.45 | +.38 | +.91 | +1.10 | +0.59 |
  | 18+20 MLP | -.04 | +.05 | +.03 | +.47 | +0.25 |
  | 10 attention | -.04 | -.02 | -.02 | -.00 | +0.02 |
  | 10 MLP | -.10 | -.08 | +.06 | +.18 | +0.21 |
- The earlier line "the placement-specific part sits in MLP outputs" is too strong. On the relative scale
  attention knockout of 18/20 also hits far cells harder (+0.20 to +0.59). What differs: MLP knockout leaves
  near cells intact and concentrates on far+conflict (d1o1); attention knockout lowers everything and far more.
- Claim now: both sublayers of 18/20 carry the placement effect; MLP knockout is selective for far+conflict.

### Pre-registered controls (started 2026-12-07 ~10:50 KST, bai-a6000)
- Control sublayers: 4 blocks drawn at random (seed 714) from 2-33 minus the map top-6 and 18/20 -> [4, 7, 16, 19].
  Prediction: their MLP knockouts give relative far-near < 0.10 (smaller than 18m/20m/10m).
- Other model family: Hermes-3-Llama-3.1-8B (Llama base tuned for the same Hermes tool-call format). Gate:
  continue to BI k=1,2 and Wanda 50% only if orig d0o0 error <= 0.10 on data/hold256.jsonl; otherwise report
  "cannot judge" as for Llama-3.1-8B.

### Post hoc re-analyses on existing hold data (2026-12-07 ~11:20 KST; scripts/heuristics.py, scripts/flips.py)
Surface heuristics (data/eval_hold.jsonl, 1,024 per cell):
  | cell | last value for the slot = valid | last 4+ digit number = valid | D after V |
  |---|---|---|---|
  | all four cells | 1.000 | 0.312 | 0.000 |
- D always comes before V, so "take the slot's last value" solves every cell; "take the last number" is right
  31% of the time in every cell. Neither heuristic separates the cells, so the cell differences are not
  produced by these surface cues. Placement d moves V's distance, not its order relative to D.
Margin flips (orig margin > 0, compressed < 0) against greedy errors, per cell d0o0/d0o1/d1o0/d1o1:
  | model | flips | errors | errors that are flips | errors with margin still > 0 | main error type |
  |---|---|---|---|---|---|
  | orig | 0/0/0/0 | 12/0/114/100 | - | 11/0/64/53 | far: no_call ~ stale |
  | awq | 0/0/4/25 | 55/5/119/135 | 0/0/3/23 | 55/5/103/79 | no_call |
  | sim1 | 37/35/151/311 | 39/38/227/401 | 33/32/147/302 | 5/5/28/44 | stale_value |
  | sim4 | 28/25/303/614 | 258/307/484/714 | 28/24/294/601 | 228/283/159/64 | near: format_error; far: stale |
  | wanda50 | 19/10/102/289 | 16/10/184/330 | 15/9/89/266 | 0/1/47/16 | stale_value |
  | map1 | 1/2/46/106 | 1/2/79/147 | 1/2/41/94 | 0/0/7/13 | stale_value |
  | rr4 | 1/0/4/16 | 2/0/17/18 | 0/0/3/7 | 2/0/8/6 | stale_value |
- Layer removal and Wanda: far errors are mostly the earlier value, and most coincide with a margin flip
  (sim1 d1o1 302/401, wanda50 266/330, map1 94/147). The margin explains these errors.
- Not explained by the margin: sim4 near errors (format errors, 228/258) and AWQ errors (mostly re-asks,
  79/135 in d1o1). AWQ's added errors are re-asks, not earlier values (cf. GroundLM 2026: quantization adds
  wrong answers rather than old ones; here it adds re-asks).
Map/eval separation (Qwen3-8B): single-block map from data/pilot.jsonl (4 pil_ families); hold set has 16
other families; 0 shared families, 0 shared scenario ids. BI scores from data/calib.jsonl.
- Slide wording for the heuristic result: "The 2x2 is solvable by a per-slot recency rule (1.000 in every
  cell), so a placement gap there cannot come from that cue; to test whether models only copy the latest
  value we needed probes that break the rule (late distractor, missing value)."

### Citation notes for 12/8 (from the novelty check, artifact UVPmZMeRrWJitE3QgJDrWU section 0; not yet read by me)
- Vulnerability Window 2611.27155 is dated 2026-11-23. DPQ is a method name; paper title "Target-Aware
  Calibration Data Selection..." (2608.21019).
- Do not attribute "top-1/top-2 gap" to 2407.09141, "slot overriding" to HammerBench, or "first-token
  scoring" to CICM until checked in the body text (not in the abstracts).
- Cite Sememe (COLM 2026, includes Qwen3) as layer-map prior work; GroundLM 2026 for "failure modes differ by
  compression method", next to the AWQ re-ask result.

## 2026-12-07 afternoon results

### NF4 (pre-registered 10:33; results/hold_nf4.json, general_vllm_nf4.json, linear_map_nf4.json)
- wiki NLL (vLLM) 2.394 vs orig 2.358 (+0.035): prediction (< 0.1) holds.
- cells .038/.004/.097/.107; err Delta_place -0.019 [-0.029, -0.009], Delta_conf +0.003 [-0.005, +0.011].
  Size prediction (|Delta| < 0.03) holds; "CI covers 0" fails: the far cells are slightly better, not worse.
- margin Delta_place -0.24 [-0.39, -0.10] (no far-specific loss); linear map c=0.87, R^2=0.83, far-near
  residual -0.62. Two quantizers (AWQ, NF4): no placement damage on the error scale.

### Random control sublayers [4, 7, 16, 19] (pre-registered; runs/mech/sublayer_ctrl.jsonl)
  | knocked out | d0o0 | d0o1 | d1o0 | d1o1 | far-near abs | far-near relative |
  |---|---|---|---|---|---|---|
  | none | +20.64 | +18.00 | +14.17 | +10.45 | -7.01 | 0 |
  | 4 MLP | +23.73 | +20.56 | +16.63 | +12.07 | -7.79 | -0.02 |
  | 7 MLP | +22.50 | +20.15 | +15.37 | +12.03 | -7.63 | -0.01 |
  | 16 MLP | +22.12 | +18.55 | +14.36 | +8.16 | -9.07 | +0.15 |
  | 19 MLP | +21.39 | +17.95 | +16.44 | +8.94 | -6.98 | +0.01 |
  | 4 attn | +20.39 | +17.36 | +13.69 | +9.24 | -7.41 | +0.05 |
  | 7 attn | +21.42 | +18.18 | +14.18 | +8.37 | -8.52 | +0.12 |
  | 16 attn | +21.92 | +19.33 | +16.08 | +12.25 | -6.46 | -0.09 |
  | 19 attn | +23.39 | +21.42 | +12.95 | +9.77 | -11.04 | +0.24 |
  | 4+7 MLP | +22.31 | +18.60 | +14.68 | +9.88 | -8.17 | +0.07 |
  | 16+19 MLP | +21.97 | +16.57 | +12.72 | +1.27 | -12.27 | +0.48 |
- Prediction (control MLP relative far-near < 0.10): 3 of 4 single blocks hold (4, 7, 19); 16 MLP fails
  (+0.15), and 16+19 MLP (+0.48) exceeds 18+20 MLP (+0.25).
- So 18/20/10 are not special. Far+conflict sensitivity is spread over the middle-late blocks (16-20);
  early blocks (4, 7) show none. Claim now: "MLPs of blocks 16-20 carry far+conflict margin; early ones do not."
  Block 16 also appeared in the restoration swap (2026-12-06).

### Qwen3-14B (pre-registered 10:40; results/m2_q14.json, sweep_q14.json; hold256, 256 scenarios)
- BI removes [35] (k=1) and [33, 35] (k=2); map rule picks [17] and [14, 17].
  | model | d0o0 | d0o1 | d1o0 | d1o1 | err Delta_place [95% CI] | Delta_conf |
  |---|---|---|---|---|---|---|
  | orig | .000 | .000 | .000 | .012 | - | - |
  | BI k=1 [35] | .004 | .003 | .004 | .016 | +0.001 [-0.007, +0.008] | -0.001 |
  | BI k=2 [33,35] | .006 | .000 | .000 | .016 | -0.001 [-0.011, +0.008] | -0.001 |
  | map1 [17] | .000 | .021 | .042 | .151 | +0.081 [+0.059, +0.103] | +0.059 |
  | map2 [14,17] | .000 | .004 | .169 | .325 | +0.239 [+0.205, +0.271] | +0.074 |
  | Wanda 50% | .000 | .000 | .015 | .036 | +0.020 [+0.006, +0.034] | +0.005 |
  (sampled mode; greedy agrees.) Errors are mostly the earlier value.
- Pre-registered prediction was on the margin scale; margins failed on the first run (vLLM memory share 0.6
  too small for 14B, KV cache -0.17 GiB). Rerun with --gpu-mem 0.85 started 16:15 KST. On the error scale the
  map blocks already damage far cells while near cells stay intact, and BI blocks do nothing.
- Wanda 50% effect is much smaller than at 8B (+0.020 vs +0.142).

### Hermes-3-Llama-3.1-8B gate (pre-registered 10:50)
- Raw scoring gave 57% format errors: the model writes a correct call and keeps going (same issue as Llama).
  Rescored with the first-call rule (`hermes_first` in sc/formats.py; raw scoring kept in
  runs/m2_h3/orig.raw_scoring.jsonl).
- orig d0o0 error .136 sampled / .148 greedy > gate 0.10 -> stop; report "cannot judge" as for Llama-3.1-8B.
  Cells .136/.249/.264/.522: the uncompressed model already shows placement and conflict errors.
- Block-removal map rank (pilot, of 36 blocks + none) vs MLP knockout (relative far-near): 4 rank 11 (+1.38)
  vs -0.02; 16 rank 13 (+1.34) vs +0.15; 19 rank 8 (+2.39) vs +0.01 (attention +0.24); 10 rank 1 vs +0.21.
  The two measures disagree for 4 and 19: removing a block and zeroing one sublayer test different things.
  Report as a limitation; the sublayer result supports only "middle-late blocks, both sublayers".
- Stop new experiments here (2026-12-07 16:30 KST) except the Qwen3-14B margin rerun; move to figures, results
  document and slides. Wanda placement holds on Qwen3-8B only (Qwen2.5 +0.019, Qwen3-14B +0.020).
- (2026-12-07 16:40 KST) 주경 asked for ablations; the freeze above is lifted for the runs below.

### Pre-registered ablations (written 2026-12-07 ~16:40 KST in the thread; copied here 21:20 because the
### log edit failed at the time — predictions as posted to 주경 then)
A1 Full sublayer sweep, Qwen3-8B, pilot (same records as the block map): zero attention or MLP of each block.
   Prediction: rank correlation with the block-removal map > 0.5; MLP far-near peaks in blocks 10-20.
A2 Pair grid, Qwen3-8B, pilot: remove each pair of the map top-6 {5, 6, 10, 13, 14, 17}.
A3 Wanda 50% only on blocks 0-11 / 12-23 / 24-35, or only MLP / only attention (hold margins + wiki NLL).
   Prediction: middle region largest; MLP-only larger than attention-only.
A4 Qwen3-14B sublayers of map blocks 17, 14 and controls 5, 30 (mech96).

### A1 result (results/ablation.json, runs/abl/sub8_*.jsonl)
- Spearman over blocks 1-34 with the block-removal placement map: attention 0.68, MLP 0.59, sum 0.74.
  Prediction holds: zeroing a sublayer and removing the block rank blocks alike.
- Largest MLP placement contrasts: 13 (+4.31), 10 (+3.03), 16 (+2.98), 20 (+2.35); largest attention:
  19 (+4.74), 5 (+2.51), 18 (+2.45), 17 (+2.30). MLP peaks lie in 10-20 (prediction holds).
- Attention of 17-21 also lowers all margins (mean drop +6.7 to +7.8); MLP of 6 and 13 likewise (+6.7, +7.8).
- Blocks 0 and 35 (ends) have negative placement with very large general drops (floor effects).
- Reading: placement sensitivity sits in blocks ~5-20; MLPs at 10/13/16, attention at 17-20. This replaces the
  earlier "18/20 MLP" claim and agrees with the block map, so the map is not an artefact of removing whole blocks.

### A3 result (results/abl_wanda.json; wiki NLL vLLM, orig 2.358)
  | Wanda 50% on | wiki NLL | margin Delta_place [95% CI] | Delta_conf |
  |---|---|---|---|
  | all blocks | 2.581 (HF) | +4.13 [+3.88, +4.39] | +1.12 |
  | blocks 0-11 | 2.398 | +1.46 [+1.26, +1.67] | -0.74 |
  | blocks 12-23 | 2.372 | +1.06 [+0.83, +1.28] | +1.69 |
  | blocks 24-35 | 2.514 | +0.14 [+0.03, +0.25] | +0.12 |
  | MLP only | 2.555 | +2.55 [+2.32, +2.77] | +2.74 |
  | attention only | 2.374 | +1.73 [+1.52, +1.94] | -0.30 |
- Region prediction fails: early (0-11) > middle (12-23); late gives almost none. MLP > attention holds.
- The three regions sum to +2.66 < +4.13 for all blocks: regional damage compounds (super-additive).
- Dissociation: pruning late blocks costs the most general NLL (+0.16) but almost no placement; pruning
  attention only costs +0.016 NLL yet +1.73 placement. General loss does not predict history damage.

### Qwen3-14B margins (pre-registered prediction: map margin Delta_place > 0, CI above 0, larger than BI)
  | model | margin cells | margin Delta_place [95% CI] |
  |---|---|---|
  | BI k=1 [35] | +22.34/+21.74/+19.92/+17.15 | -0.23 [-0.42, -0.04] |
  | BI k=2 [33,35] | +21.43/+21.03/+18.73/+15.93 | +0.17 [-0.06, +0.40] |
  | map k=2 [14,17] | +21.91/+19.37/+11.20/+5.07 | +8.77 [+7.76, +9.81] |
  | Wanda 50% | +18.63/+17.19/+13.76/+10.84 | +1.88 [+1.45, +2.30] |
- map2 prediction holds. map1 margin run crashed (vLLM engine died at the first batch, 16:11, likely GPU
  shared with another job); rerun started 21:15 KST.
- A1 rank correlation 0.74: bootstrap over blocks 95% CI [0.49, 0.89], permutation p = 0.0001 (10,000).
- A3 vs block map: map placement summed by region = 12.13 (0-11; 18.32 without block 0) / 13.22 (12-23) /
  -2.32 (24-35). Late region ~0 in both; Wanda early > middle is within what the map allows. Wanda result
  and its decomposition hold on Qwen3-8B only.
- Wording: A1-A4 predictions were posted in the thread before the runs, not in this log; slides say "written
  in the thread before running", not "pre-registered".

## 2026-12-08 00:40 KST: Reviewer-2 round (predictions written before the runs)

Analyses of finished runs:
- A2 pairs (runs/abl/pairs8.jsonl): placement contrast is below the sum of single-block contrasts in 13 of 15
  pairs (sub-additive); the total margin drop is above the sum of single drops in most pairs. Pairs with
  block 6 lose the most (shortfall mean 8.7 vs 2.6 without 6). Shortfall vs total drop: rank corr 0.54 (n=15).
  Post hoc reading (estimate, not tested): when a pair also breaks the near cells, the far-near contrast shrinks.
- Qwen3-14B map1 [17] margin placement +5.05 [4.41, 5.73] (pre-registered direction: positive) -> holds.
- A4 partial (9 of 11 configs, runs/abl/sub14.jsonl; 30a/30m running): relative far-near 17a +0.36,
  14m +0.22, 17m +0.14, 14a +0.02, 5a -0.01, 5m 0.00. Prediction "14 and 17 above 5 and 30" holds so far.
- Correction to a thread claim: run_margin.py scores the whole value plus the closing quote (all tokens),
  not only the first token.

New runs (predictions before running):
R1 Wanda dose matched on general loss. Qwen2.5-7B and Qwen3-14B at 60% and 70%; error + margin on their
   held-out sets, wiki NLL with vLLM. Hypothesis "the larger/other model just has more slack".
   Prediction: at the sparsity whose NLL increase is closest to 8B wanda50 (+0.22), margin placement >= +2.0
   in both models. If it stays < +1.0, "Wanda placement damage is Qwen3-8B-specific" stands.
R2 Wanda calibration swap (8B, 50%). (a) 128 task dialogues (data/calib.jsonl, d1o1 view; disjoint families),
   (b) UltraChat rows 128-255. Prediction: (b) within +-1.0 of +4.13; (a) below +2.0 (calibrating on the task
   keeps the weights that read old/new values).
R3 Second data seed (generate.py --seed 1, 16 eval families x 16 = 256 scenarios). orig, sim1, map1, sim4,
   wanda50, awq, nf4. Prediction: orig near error <= 0.03; sim1/map1/sim4/wanda50 margin placement same sign
   and >= 50% of the seed-0 value; awq/nf4 error placement <= +0.02.
R4 A1 on held-out families: sublayer knockout on 96 held-out scenarios (6 per family) for 13m,10m,16m,20m,
   19a,5a,18a,17a and low-A1 controls 25m,30a,4m,7m. Prediction: rank corr with pilot A1 values >= 0.6 and
   every map-top sublayer above every control.
R5 Pruning criterion control (8B, 50%, same row-wise ranking): magnitude |W| instead of Wanda |W|*||x||.
   Asks whether the placement damage comes from unstructured 50% sparsity or from Wanda's criterion.
   Prediction: magnitude 50% has a larger NLL increase than Wanda 50% (+0.22) and margin placement >= +4.13.

### Post hoc re-analyses of finished runs (2026-12-08 01:10)
- AWQ near error (d0o0, 272 of 5,120 samples) is all one family, trv_checkin, all no_call re-asks for the
  booking reference. NF4 d0o0: 195, same family. orig d0o0: 53 trv_checkin + 5 ord_expedite.
- Lens dip (orig near, blocks 22-28): zeroing any one attention or MLP of blocks 22-28 (A1 data) lowers near
  and far by similar amounts (e.g. 22a -4.40/-3.42, 23a -5.85/-6.04, 25a -4.98/-3.65). No single sublayer
  produces the old-value push; reading it as an untuned-lens artifact is an estimate.
- A2 on the relative scale: 12 of 15 pairs below the sum of single-block relative contrasts; all 15 pairs
  keep far > near (+0.07 to +0.63).
- Total prompt length is the same for near and far records (eval_hold mean 4,091 tokens in both).
- Figures: f5 split into two panels (x ticks overlapped); f3/f4 recoloured to the palette; added f11 (A1)
  and f12 (A2). Reviewer-2 audit in docs/REVIEW2.md.
- AWQ/NF4 without trv_checkin: error placement AWQ +0.008 [-0.003, +0.019], NF4 -0.015 [-0.025, -0.005]
  (B=1,000, unstratified). Recency probe without trv_checkin, late distractor, near/far correct: orig
  .911/.367, awq .726/.257, wanda50 .729/.106, rr4 .734/.173, sim4 .521/.055.
- A3 per-cell check (hold margins, drop vs orig, near/far): wanda50 3.10/7.23, early -2.88/-1.43 (margins rise),
  mid 3.39/4.45, late 2.92/3.06, mlp -0.63/1.91, attn 5.05/6.78. The early-region "+1.46" is a larger rise at near,
  not damage. Region drops add up nearly (near 3.43 vs 3.10, far 6.08 vs 7.23).

### Other model family, second try (pre-registered 2026-12-08 00:45 KST)
- Why Llama-3.1-8B cannot be rescued with margins: its original margins are near zero in every cell
  (d0o0 +1.05, d0o1 -0.79, d1o0 +2.02, d1o1 -0.37; runs/m2_llama) and far is not below near. There is no
  placement gap in the original, so there is nothing for compression to remove; selecting orig-correct
  scenarios would select on noise.
- Candidates: NousResearch/Hermes-2-Pro-Mistral-7B (Mistral base, same Hermes <tool_call> format) and
  ibm-granite/granite-3.3-8b-instruct (own tool format; adapter only if needed).
- Gate (same as before): orig on hold256, d0o0 error <= 0.10 (greedy) and mean margin near > far.
- If a model passes: single-block margin map on the pilot set, map1/map2 by the same rule as Qwen
  (top blocks by placement among blocks with mean_drop below the median), BI k=1/2 as the standard baseline.
  Prediction: map1/map2 margin placement > 0 with CI above 0 and larger than BI k=1/2.
- Near/far decomposition of every margin placement contrast (docs/RESULTS.md 4.3). Near-rise cases that do
  not count as damage: AWQ (near +2.23, far +0.63), rand4_3 (+2.05/+0.24), Wanda early region (+2.88/+1.43),
  A1 20m (+1.82/-0.53). map1 (8B) is mixed: near +1.54, far -1.97. Map removals in 14B and Qwen2.5 lose far
  for real (14B map1 far -35%, map2 -58%; 2.5 hist2 -59%).
- A4 complete (runs/abl/sub14.jsonl; results/a4_sub14.json). Relative far-near: 17a +0.36, 14m +0.22, 17m +0.14,
  14a +0.02; controls 5a -0.01, 5m 0.00, 30a -0.04, 30m +0.05. Near/far change: 17a -13%/-48%, 14m -7%/-28%,
  17m -10%/-25%; 30a rises in both (+8%/+11%). Prediction "14 and 17 above 5 and 30" holds for 3 of 4 map
  sublayers; 14a is at control level.

### 8B map re-ranked on far loss (post hoc check of the pilot map, 2026-12-08 01:30)
- The pilot map ranks blocks by absolute margin placement, which also rises when near margins go up.
  Near/far relative loss on pilot: 10 near -1% far 30%, 5 near 0% far 25%, 6 near -4% far 20%, 14 near -14%
  far 3%; 13 near 25% far 63%; 20 near 31% far 52%.
- Rankings over blocks 1-34: absolute placement top-6 [10, 13, 6, 5, 14, 17] (20 is rank 13);
  far relative loss [13, 23, 20, 22, 18, 21] (20 is rank 3); relative far-near [13, 10, 17, 5, 6, 19] (20 rank 7).
  BI's block 20 is a high far-loss block, so on 8B BI and the map overlap; "map beats BI" holds only in 14B/2.5.
- sim4 and wanda50 margin placement are 4.134 and 4.130 (coincidence at two decimals, checked from raw).
- Probe chance: each late probe offers two competing values (V and the late distractor), so a coin flip
  gives .5; orig far .367 is below it, i.e. the original itself prefers the recent distractor.

R6 (pre-registered now): relmap1 = remove block 13 alone (top on far loss and on relative far-near).
   Prediction on held-out: far relative margin loss >= 40% and relative far-near >= +0.20 (sim1: far 60%,
   near 30% -> +0.30; map1: +0.24).

### A1 against the near-rise-free block map (post hoc, 2026-12-08 02:00)
- Same 34 blocks (1-34), pilot, Spearman with a bootstrap over blocks (2,000) and permutation (5,000).
  A1 (attn+mlp) absolute placement vs block absolute placement: 0.743 [0.49, 0.89] (reproduces the reported value).
  A1 relative far-near (attn+mlp) vs block relative far-near: 0.943 [0.86, 0.97], perm p < 0.001.
  A1 relative far-near vs block far relative loss: 0.799 [0.59, 0.91].
  A1 absolute placement vs block far relative loss: 0.378 [0.03, 0.66], p = 0.014.
- So the "block map predicts sublayer sensitivity" claim holds more strongly once both sides use the
  relative scale; the absolute-scale 0.74 mixed near rises on both sides. Both sides use the same pilot
  scenarios (shared noise); R4 (held-out A1) tests this.

### R1 partial: Qwen2.5-7B Wanda 60% (2026-12-08 01:30; wiki NLL still running)
- Margin placement (256 scenarios, B=2,000): wanda60 -0.03 [-0.39, +0.32]; wanda50 +0.59 [+0.29, +0.91].
- Near/far margin vs orig (near 11.52, far 8.48): wanda50 near -11% far -22%; wanda60 near -40% far -54%
  (relative far-near +0.14; 8B wanda50 is +0.43).
- Error scale unusable at 60%: 3,966 no_call and 1,049 format errors out of 5,120 (cells .97/.99/.99/.98).
- Against the pre-registered rule (margin placement >= +2.0 at the NLL-matched sparsity) Qwen2.5 at 60% is
  below +1.0. Whether 60% is the NLL-matched level waits for the NLL run; 70% will be more damaged still.

### R3 partial: second data seed (generate.py --seed 1, 256 scenarios; 2026-12-08 02:00)
- orig error .017 / .000 / .115 / .104 (near <= 0.03: prediction holds).
- Error placement vs orig (paired, scenario bootstrap 2,000, not stratified): sim1 +0.150 [0.107, 0.193]
  (seed 0: +0.168); wanda50 +0.166 [0.120, 0.209] (seed 0: +0.142). Conflict: sim1 +0.106, wanda50 +0.109.
- wanda50 margin placement +4.28 [3.78, 4.77] (seed 0: +4.13); near 19.46 -> 16.43 (-16%), far 12.53 -> 5.21
  (-58%) (seed 0: -16% / -59%).
- Prediction (same sign, >= 50% of seed 0) holds for sim1 and wanda50 so far. map1, sim4, awq, nf4 pending.
- R3 sim1 margin placement +1.58 [1.09, 2.11] (seed 0: +1.67); near -30%, far -58% (seed 0: -30% / -60%).

### R2 partial: Wanda 50% calibrated on 128 task dialogues (8B, held-out 1,024; 2026-12-08 02:15)
- Margin placement +2.74 [2.46, 3.01] (UltraChat calibration: +4.13 [3.88, 4.39]). Conflict +1.77 (+1.12).
- Near -28%, far -66% (UltraChat: -16% / -59%). Relative far-near +0.38 (UltraChat +0.43).
- Prediction (a) "below +2.0" fails. The absolute placement is smaller only because near also falls more;
  far loss is larger, not smaller. Task calibration does not protect the old/new value reading.
  NLL and error-scale run pending; (b) UltraChat rows 128-255 pending.

### R1 partial: Qwen3-14B Wanda 60% (2026-12-08 02:20; NLL pending)
- Margin placement -0.72 [-1.18, -0.26] (50%: +1.88 [1.47, 2.32]). Near -61%, far -68% (relative far-near
  +0.07; 50%: -23% / -37%, +0.14).
- Error by cell .020/.064/.071/.160 (orig .000/.000/.000/.012); error placement vs orig +0.067 (point value,
  no CI yet). Near cells also degrade, so this is general damage, not far-specific.
- Both 14B and 2.5 at 60% are below the +1.0 line on margin placement. Going from 50% to 60% raises near loss
  faster than far loss in both models, the opposite of 8B (50%: -16% / -59%).
- 14B Wanda 70%: collapse. All 5,120 outputs no_call; margin near -90%, far -101%, placement -1.18 [-1.67, -0.74].
  So on 14B the sparsity sweep goes 50% (+1.88, partly far-specific) -> 60% (-0.72, general) -> 70% (collapse);
  no level reaches +2.0. NLL runs still pending to state which level matches 8B Wanda 50% (+0.22).

### R5: magnitude |W| pruning 50% (8B, held-out 1,024; 2026-12-08 02:40; NLL pending)
- Margin near -91%, far -100%; placement -5.14 [-5.44, -4.86]; conflict -3.52. General collapse.
- Prediction "placement >= +4.13" fails: magnitude 50% destroys near and far alike, so there is no position
  contrast left to measure. Consistent with the Wanda paper's report that magnitude pruning breaks LLMs at 50%.
- Reading: the far-specific pattern needs a compression that keeps the near cells working; Wanda's activation
  term is what keeps them. It does not say Wanda's criterion itself targets far reading.

### Other-family gate: Granite-3.3-8B fails (2026-12-08 02:55)
- orig error .602 / .647 / .667 / .656 (gate: near <= 0.10). Mostly no_call (712 of 1,280 in d0o0): it asks
  for the order number even when it was given right before the request. No placement pattern in orig.
- Per the pre-registered rule, Granite is not used for the compression comparison. Untested alternative cause:
  our prompt (system text + tools via its chat template) may not suit Granite's tool-calling style.

### Other-family gate: Hermes-2-Pro-Mistral-7B fails (2026-12-08 03:00)
- orig error .990 / .980 / .999 / 1.000. Mostly no_call (963 of 1,280 in d0o0), e.g. "I do not have the
  authority to cancel orders", plus 199 format errors.
- Prompt check: its tool_use chat template renders the tool list and the dialogue correctly (system block with
  <tools>, then turns), so this is not a missing-tools rendering bug. Not tested: its 4,096-token sliding
  window against our ~4,091-token dialogues.
- Both second-attempt families (Granite, Hermes-2-Pro) fail the pre-registered gate. The paper keeps
  "Qwen family only" as a limitation; the four non-Qwen models tried all fail the task before compression.

## 2026-12-08 morning: overnight results complete (analysis 08:00; session was stalled 03:55-07:50)

All numbers: scenario bootstrap 2,000 (not stratified), margin placement unless stated; near/far = mean margin
change vs orig; relFN = far relative loss - near relative loss. Script: scratchpad an.py (copied to
scripts/overnight_summary.py in this commit).

### R3 second data seed (256 scenarios) - prediction holds for all six compressed models
  | model | margin place [CI] | near / far | relFN | error place [CI] | seed 0 margin / error |
  |---|---|---|---|---|---|
  | sim1 | +1.58 [1.09, 2.11] | -30% / -58% | +0.29 | +0.150 [0.110, 0.193] | +1.67 / +0.168 |
  | map1 | +3.42 [2.91, 3.99] | +8% / -14% | +0.23 | +0.004 [-0.030, 0.037] | +3.51 / +0.014 |
  | sim4 | +4.03 [3.44, 4.65] | -44% / -101% | +0.57 | +0.258 [0.205, 0.308] | +4.13 / +0.209 |
  | wanda50 | +4.28 [3.81, 4.77] | -16% / -58% | +0.43 | +0.166 [0.118, 0.213] | +4.13 / +0.142 |
  | awq | +1.44 [1.08, 1.78] | +11% / +5% | +0.06 | +0.006 [-0.019, 0.032] | +1.60 / -0.010 |
  | nf4 | -0.26 [-0.56, 0.06] | +10% / +17% | -0.07 | -0.009 [-0.027, 0.010] | -0.24 / -0.019 |
- orig near error .017/.000 (<= 0.03). Same sign and >= 50% of seed 0 for sim1, map1 (margin), sim4,
  wanda50; awq/nf4 error placement <= +0.02. The near/far pattern (map1 near rise, awq near rise) also repeats.

### R2 Wanda calibration (8B held-out 1,024)
  | calibration | NLL (+ vs orig 2.358) | margin place | near / far | relFN | error place |
  |---|---|---|---|---|---|
  | UltraChat 0-127 (main) | +0.22 | +4.13 [3.87, 4.38] | -16% / -59% | +0.42 | +0.142 |
  | UltraChat 128-255 (uc2) | +0.219 | +4.92 [4.66, 5.20] | -19% / -69% | +0.50 | +0.228 [0.203, 0.254] |
  | 128 task dialogues | +0.265 | +2.74 [2.47, 3.02] | -28% / -66% | +0.38 | +0.149 [0.126, 0.173] |
- (b) within +-1.0 of +4.13: holds (+0.79). (a) below +2.0: fails. Calibration data changes the size, not the
  far-specific pattern; task calibration does not protect far reading.

### R4 A1 on held-out families (96 scenarios, 12 sublayers; results/a1_hold.json) - prediction holds
- Spearman pilot vs held-out over the 12 sublayers: placement 0.888, relFN 0.923 (>= 0.6).
- Every map-top sublayer is above every control: placement min top 5a +0.87 vs max control 4m +0.77
  (narrow); relFN min top 5a +0.06 vs max control 25m +0.00.
- Held-out relFN: 13m +0.39 (far -65%, near -28%), 17a +0.28, 18a +0.26, 19a +0.24, 10m +0.22, 20m +0.19,
  16m +0.15, 5a +0.06; controls 25m 0.00, 4m -0.02, 7m -0.01, 30a -0.07.
- 10m, 16m, 20m, 19a have small far loss (8-13%) with near rising; their placement is mostly near rise.
  Only 13m, 17a, 18a lose >50% of far margin.

### R5 magnitude 50% - prediction fails (collapse)
- NLL 4.155 (+1.80); all outputs wrong; margin near -91% / far -100%. No position contrast to measure.

### R6 block 13 removal (8B held-out) - prediction holds
- NLL 2.414 (+0.056). Margin place +2.64 [2.37, 2.92]; near -25%, far -60% (>= 40%); relFN +0.35 (>= +0.20).
  Error place +0.157 [0.135, 0.180], conflict +0.060.
- Compared with BI block 20 (sim1: NLL +0.019, near -30%, far -60%, relFN +0.30, error +0.168): similar.
  On 8B the far-loss map's top block is not better than BI's pick.

### R1 Wanda sparsity on 14B and 2.5 (NLL runs requeued 07:55; earlier chain never produced them)
  | model | 50% | 60% | 70% |
  |---|---|---|---|
  | 14B margin place | +1.88 [1.44, 2.28] | -0.72 [-1.21, -0.25] | -1.18 [-1.63, -0.73] |
  | 14B near / far | -23% / -37% | -61% / -68% | -90% / -101% (no calls) |
  | 2.5 margin place | +0.59 [0.29, 0.92] | -0.03 [-0.37, 0.32] | -0.89 [-1.21, -0.54] |
  | 2.5 near / far | -11% / -22% | -40% / -54% (97% no_call/format) | -85% / -105% (no calls) |
- No sparsity reaches +2.0. Higher sparsity adds near loss faster than far loss in both models.

### Other-family failures: what the near-cell errors are (no new runs; 2026-12-08 08:10)
- Granite near cells: 1,458 no_call, of which 403 (28%) contain call-like text in another form (a python
  function, or prose such as "I will use the function cancel_order ... ID 445707557"). Format errors 36.
- Hermes-2-Pro near cells: 2,025 no_call, 209 with call-like text; most are refusals or claimed actions in
  prose ("I have renamed the file"). Format errors 347.
- So neither model emits calls in the format our scorer reads (its own chat template's tool-call tag);
  part of Granite's failure is a format mismatch. Paper wording: "not evaluable in our call format",
  not "cannot do the task".

### R1 NLL (vLLM, same WikiText chunks as 8B; 2026-12-08 08:40)
  | model | orig | 50% | 60% | 70% |
  |---|---|---|---|---|
  | Qwen3-14B | 2.246 | 2.442 (+0.196) | 2.725 (+0.479) | 3.756 (+1.51) |
  | Qwen2.5-7B | 2.129 | 2.374 (+0.245) | 2.914 (+0.786) | 5.205 (+3.08) |
- 8B Wanda 50% is +0.22, so the NLL-matched level is 50% in both models (60% already overshoots by 2-3x).
- Pre-registered R1 rule: 14B +1.88 is between +1.0 and +2.0, 2.5 +0.59 is below +1.0 -> the models split ->
  third sentence: report per-model values and write "weakly present". R1's prediction (>= +2.0) fails.
- The first NLL chain never wrote outputs: general_check_vllm takes one model per process, and 14B needs a
  larger vLLM memory fraction (now --gpu-util). Two runs failed again on a shared GPU and were rerun alone.

## 2026-12-08 ~12:40 KST — Post hoc cause analyses for the three unexplained items (queued before results)

All three are post hoc. Expectations written before any result came back.

1. **Wanda strong on 8B only.** Wanda 50% `--modules attn` and `--modules mlp` on 14B (hold256) and 2.5 (q25/eval256), margin + wikitext NLL.
   On 8B, attn-only gave far −55% at NLL +0.01. If 14B/2.5 attn-only also loses far margin selectively, the
   component story transfers and the 8B-only gap is about overall damage level; if neither component shows it, the
   difference lies in the models. Per-layer sparsity comparison is moot: Wanda prunes 50% of every output row, so
   sparsity is uniform by construction.
   Existing data (orig margin, mean near / far, far/near): 8B 19.13 / 12.33 (0.64), 14B 23.28 / 19.55 (0.84),
   2.5 11.52 / 8.48 (0.74). The model with the smallest far/near ratio is the one where Wanda hurts far most.
   Three points; consistent with a "far slack" account but not evidence for it.
2. **22–28 lens dip.** logit lens on 14B and 2.5 orig (mech96). If the dip appears at a similar relative depth,
   it is a Qwen-family lens property, not something specific to 8B.
3. **Other families.** Forced-prefix margins already exist for Granite and Hermes-2-Pro (format-independent):
   Granite P(m>0) .953/.934/.930/.852, near 3.61 / far 2.59; Hermes-2-Pro .867/.891/.699/.586, near 5.20 / far 2.03;
   Llama .551/.391/.648/.441 (near chance). So Granite and Hermes-2-Pro can be scored by margin even though their
   generated calls fail our format. Queued: BI 1-block removal (score_layers + prune --method sim --k 1) and Wanda 50%
   on both, margin + NLL. Prediction (from the Qwen results): far margin falls more than near for both methods.

## 2026-12-08 ~12:55 KST — Granite layer map and pre-registration (G1), other-family gate

Code: `scripts/layer_sweep.py` gains `--call-format` (forced prefix from `sc.formats.FORCED`) and divides logits by
`config.logits_scaling` (Granite scales logits in its own forward; Qwen has no such field, so Qwen results are unchanged).
Queued: single-block removal sweep on Granite-3.3-8B (40 blocks + none), pilot.jsonl (64 scenarios x 4 cells,
disjoint from hold256), `--call-format granite`.

**Margin-only gate for other families (written now; orig numbers were already seen, see entry above).**
A model is evaluable by margin if, on orig hold256, both near cells have P(m>0) >= .85 and the mean near margin is
>= 2 nats and larger than the mean far margin. Granite: .953/.934, near 3.61 > far 2.59 -> passes.
Hermes-2-Pro: .867/.891, near 5.20 > far 2.03 -> passes, but only just (far cells .699/.586), so its results
are reported as weaker evidence. Llama-3.1-8B: .551/.391 -> fails. Generated-call error rates stay "not evaluable"
for Granite and Hermes-2-Pro; only margin results are claimed.

**G1 (pre-registered, before the sweep returns).**
- Map rule: relmap1 = the block among 1-38 (first and last excluded, as 1-34 of 36 on 8B) with the largest relative
  far-near loss on pilot ((1 - far'/far) - (1 - near'/near), near/far = mean of the two cells each).
- Prediction on hold256: relmap1 removal gives far relative margin loss >= 40%, relative far-near >= +0.20, and
  margin Δplacement 95% CI above 0.
- Against BI (granite_sim1, already queued): relmap1 relative far-near > sim1's. If BI picks the same block,
  report overlap (as on 8B) and no comparison.
- If the relmap1 removal drops near by more than 50% too, the prediction counts as failed (not position-specific).

## 2026-12-08 ~13:10 KST — Cause analyses, first results (post hoc)

### Wanda by component on Qwen2.5-7B (eval256; runs/m2_q25/margin_wanda50_{attn,mlp}.jsonl)
| model | margin Δplacement [CI] | near / far | rel far-near | wiki NLL (orig 2.129) |
|---|---|---|---|---|
| wanda50 (all) | +0.59 [0.29, 0.91] | −11% / −22% | +0.11 | 2.374 (+0.245) |
| wanda50 attn only | −0.47 [−0.75, −0.21] | −10% / −7% | −0.02 | 2.158 (+0.029) |
| wanda50 MLP only | +0.59 [0.31, 0.87] | −2% / −10% | +0.08 | 2.341 (+0.212) |
On 8B, attn-only gave far −55% / near −26% at NLL +0.01. On 2.5, attn-only gives far −7% at NLL +0.03:
the attention component that carries most of the 8B far loss does not do so in 2.5. So the 8B-only Wanda effect
is not a difference in overall damage level; Wanda on 2.5's attention does not touch whatever 8B's attention
loses. 14B pending.

### Logit lens on Qwen2.5-7B orig (mech96, 384 records)
Mean near no-conflict (d0o0) lens margin goes negative at blocks 15–22 of 28 (relative depth 0.54–0.79;
min −11.3 at 21) and flips back at 23. On 8B the same dip is at blocks 22–28 of 36 (0.61–0.78).
So the dip is not specific to Qwen3-8B; it appears at a similar relative depth in another Qwen generation.
In 2.5 the far-conflict (d1o1) margin is also negative over most early-middle blocks (4–17, 20–22), unlike 8B.
Untuned lens readings of middle layers are known to be unreliable; this says "shared across Qwen models",
not what the dip is. 14B pending.

## 2026-12-08 ~13:35 KST — Cause analyses, 14B results (post hoc)

### Wanda by component on Qwen3-14B (eval256; runs/m2_q14/margin_wanda50{,_attn,_mlp}.jsonl)
| model | margin Δplacement [CI] | near / far | rel far-near | wiki NLL (orig 2.246) |
|---|---|---|---|---|
| wanda50 (all) | +1.88 [1.47, 2.32] | −23% / −37% | +0.14 | 2.442 (+0.196) |
| wanda50 attn only | −0.44 [−0.78, −0.09] | −13% / −13% | +0.00 | 2.268 (+0.022) |
| wanda50 MLP only | +2.47 [2.10, 2.86] | −8% / −22% | +0.14 | 2.428 (+0.182) |
Same pattern as 2.5: attention-only Wanda is placement-neutral (slightly negative Δplacement), and the
far-specific loss comes from the MLP component. 8B is the exception: there attn-only gives far −55% at NLL +0.01.
Reading: "Wanda strong only on 8B" = "8B's attention is sensitive to Wanda in a far-specific way, the other two
Qwen models' attention is not". Why 8B's attention differs is still open (one model; no weight-level analysis).

### Logit lens on Qwen3-14B orig (mech96, 384 records)
d0o0 mean lens margin is negative over most of the depth (35 of 38 middle blocks), deepest at blocks 18–26
(relative depth 0.46–0.67, min −14.6 at block 19), and turns clearly positive only at the last 2–3 blocks.
8B: negative at 0.61–0.80, positive from 0.86. 2.5: negative at 0.54–0.81, positive from 0.85.
So the shared part is weaker than the 13:10 entry said: in all three Qwen models the forced-prefix answer is
not readable through the untuned lens until the last ~15% of blocks, but the position and width of the
negative region differ (14B: wide and earlier). The "22–28 dip" is not a fixed relative-depth feature.

## 2026-12-08 16:35 KST — Other families: compression margins; Granite map; G1 block fixed before hold run

### Granite-3.3-8B and Hermes-2-Pro-Mistral-7B, hold256 margins (gate passed; post hoc beyond the gate)
| model | removed / pruned | margin Δplacement [CI] | near / far | rel far-near | wiki NLL |
|---|---|---|---|---|---|
| Granite BI sim1 | block 26 | +0.02 [−0.05, 0.09] | −2% / −3% | +0.01 | 1.990 (orig 1.957, +0.03) |
| Granite Wanda 50% | all | +0.11 [−0.16, 0.41] | −10% / −18% | +0.08 | 2.540 (+0.58) |
| Hermes-2-Pro BI sim1 | block 27 | −0.10 [−0.36, 0.16] | −1% / +2% | −0.03 | 2.166 (orig 2.130, +0.04) |
| Hermes-2-Pro Wanda 50% | all | +1.30 [0.53, 2.08] | +37% / +31% | +0.06 | 2.308 (+0.18) |
BI's chosen block does nothing to either family (as with BI k=1 on 14B, block 35). Wanda 50%: Granite loses
far more than near (−18% vs −10%) but the Δplacement CI covers 0 and NLL rises a lot (+0.58); Hermes-2-Pro's
margins rise in both cells (near more), which is not damage. No family-general Wanda effect.

### Granite single-block map (pilot, 64 scenarios x 4 cells; runs/sweep_granite/)
Full model near 4.36, far 2.70. Largest relative far-near among blocks 1-38: block 1 (+0.86; near −2%, far −88%),
then 2 (+0.73; −11% / −84%), 10 (+0.53), 5 (+0.50). Block 0 removal destroys both (−91% / −87%).
Block 26 (BI's choice): near +3%, far −2%. So BI and the map pick different blocks (no overlap).
**relmap1 = block 1** by the G1 rule. Now running granite_relmap1 (manual --layers 1) on hold256 + wiki NLL.
G1 is judged exactly as written at 12:xx: far loss >= 40%, rel far-near >= +0.20, Δplacement CI > 0,
rel far-near > sim1's (+0.01); fails if near drops > 50%.
Caveat noted before the result: the map's best block is an early block (1), unlike Qwen (5-20).

## 2026-12-08 17:10 KST — G1 result (pre-registered; block fixed at 16:35 before this run)

granite_relmap1 (block 1 removed), hold256, --call-format granite:
| model | margin Δplacement [CI] | near / far | rel far-near | P(m>0) d0o0/d0o1/d1o0/d1o1 | wiki NLL |
|---|---|---|---|---|---|
| orig | – | 3.61 / 2.59 (means of cell pairs) | – | .953 / .934 / .930 / .852 | 1.957 |
| relmap1 [1] | +2.33 [2.08, 2.60] | +1% / −89% | +0.90 | .945 / .902 / .652 / .453 | 2.380 (+0.42) |
| BI sim1 [26] | +0.02 [−0.05, 0.09] | −2% / −3% | +0.01 | – | 1.990 (+0.03) |
G1 criteria: far loss >= 40% (89%) yes; rel far-near >= +0.20 (+0.90) yes; CI above 0 yes; > sim1's (+0.01) yes;
near not dropped > 50% (+1%) yes. **G1 holds.**
Caveats (written now, after the result):
- The block is very early (1 of 40); Qwen map blocks sit at 5-20. Removing an early block may break position or
  distance handling in general rather than "use of history". Block 0 removal destroys both near and far, block 2
  behaves like block 1 on pilot (−11% / −84%); no random early-block control on hold was run.
- NLL rises +0.42, much more than Qwen map1 removals; but near margins do not move (+1%), so this is not general
  collapse of the task. One model, one block, margin only (generated calls are not evaluable for Granite).

## 2026-12-08 17:10 KST — Granite early-block controls (predictions before running)

Question (Reviewer 2): is block 1 special, or does removing any early block wipe far margins?
Runs: remove block 0, 2, 3, 4 separately (manual), hold256 margin (--call-format granite) + wiki NLL.
Predictions from the pilot map (written before the hold runs):
- block 0: near and far both drop > 50% (pilot −91% / −87%) -> general collapse, not position-specific.
- block 2: far loss >= 40% with near within ±20% (pilot −11% / −84%) -> blocks 1-2 together, not block 1 alone.
- blocks 3, 4: far loss < 40% and rel far-near < +0.50 (pilot −20% far each, near +17% / +10%).
Reading fixed now: if 3 and 4 behave as predicted, the far-only loss is confined to blocks 1-2, not "any early
block"; if 3 or 4 also lose >= 40% far with near intact, write "early blocks in general".

## 2026-12-08 17:55 KST — Granite early-block controls, results

| removed | margin Δplacement [CI] | near / far | rel far-near | wiki NLL (orig 1.957) |
|---|---|---|---|---|
| block 0 | −1.02 [−1.23, −0.82] | −103% / −104% | +0.01 | 8.605 |
| block 1 (relmap1) | +2.33 [2.07, 2.60] | +1% / −89% | +0.90 | 2.380 |
| block 2 | +2.21 [1.88, 2.54] | −18% / −110% | +0.92 | 2.409 |
| block 3 | +1.45 [1.21, 1.70] | +25% / −21% | +0.46 | 2.010 |
| block 4 | +2.12 [1.87, 2.37] | +24% / −48% | +0.72 | 2.143 |
Predictions: block 0 collapse — holds. Block 2 far-only loss — holds. Block 3 far < 40% and rel < +0.50 — holds.
Block 4 far < 40% — **fails** (−48%, rel +0.72, near rises +24%).
By the reading fixed beforehand: block 1 is not special; removing early blocks 1, 2 and 4 each wipes far margins
with near intact or rising (block 3 weaker, −21%). Granite's position-sensitive region is the first few blocks,
earlier than Qwen's map region (5-20). This weakens "the map picks out a special block" for Granite and supports
"far-only loss from removing an early block is general in Granite". Note blocks 3/4 raise near, so part of their
rel far-near is near gain (the Δplacement pitfall); their far losses (−21%, −48%) are real losses.

## 2026-12-08 ~22:30 KST — External audit: checks and re-measurements (predictions written before the runs)

An outside model audited the bundle. Its points were checked against code and raw data before any new run.
Token-level check (Qwen3-8B orig, hold256 first 2 scenarios, HF bf16; server logs/tokcheck.log): the scored span
ends with a bare closing quote token `"` that the model does not emit (it emits the merged token `"}}\n`, logprob 0.0),
so that token costs −25.5 to −32.4 nats on both values, and differs between V and S by up to ~3.4 nats (S side is
less negative). The value digits after the first differing digit cost ~0. So the closing quote adds a large,
compression-sensitive term to both lp_new and lp_old. Raw-data decomposition (scripts/audit_ci.py, no new runs):
most of Δplacement for map1, wanda50, AWQ, rand4_3 and 14B map1/map2 comes from the lp_old side.

Re-measurements queued now (all post hoc with respect to the original analyses; predictions fixed here):
1. **Value-only margin** (`run_margin.py --no-quote`, same data): 8B hold (orig, sim1, sim4, map1, map2, wanda30,
   wanda50, awq, nf4, rand4_3), 14B hold256 (orig, bi2, map1, map2, wanda50), Granite hold256 (orig, sim1, relmap1, blk2, blk4).
   Prediction: for sim1, sim4, map2, wanda50 (8B), map1, map2 (14B), relmap1, blk2 (Granite) the value-only margin
   Δplacement stays > 0 with the scenario CI above 0, and far loses more (in %) than near. For awq, nf4, rand4_3 the
   value-only far change is not more negative than −10%. Magnitudes are not predicted.
2. **WikiText NLL by position** (4,096-token chunks, 40 chunks, bins of 1,024 positions; scripts/pos_nll.py):
   8B orig, sim1, map1, map2, wanda30, wanda50; 14B orig, map1, map2 (also gives the missing 14B map NLL); Granite orig, relmap1.
   Reading fixed now: if a damage model's NLL increase in the last bin (3k–4k) is more than 1.5x its increase in the
   first bin (0–1k) while wanda30's ratio is below 1.5, write "the compressed model also loses long-range use in
   plain text"; otherwise the far-value damage is not visible as position-dependent LM loss. No direction predicted.
3. **S–V gap control (gap96)** for sim1, map2, wanda50 (8B), margin, value-only: as for sim4 on 12/3, prediction
   compression × placement > 0 with CI above 0 and compression × old-new gap CI covering 0.

### Audit result 3: S–V gap control, value-only margin (gap96, 22:33 KST; runs/gap/vmargin_*.jsonl, scripts/audit_vonly.py)
- drop = orig − compressed margin, scenario bootstrap B=2,000. gap0 ≈ 257 tokens, gap1 ≈ 1,025 tokens between S and V.

  | model | compression × placement | compression × old-new gap |
  |---|---|---|
  | sim1 | +4.59 [+3.69, +5.47] | +2.03 [+1.68, +2.40] |
  | map2 | +5.02 [+3.72, +6.32] | −0.26 [−1.27, +0.65] |
  | wanda50 | +3.39 [+2.27, +4.46] | +0.12 [−0.48, +0.76] |

- Prediction "placement > 0, CI above 0": holds for all three. Prediction "gap CI covers 0": holds for map2 and
  wanda50, **fails for sim1**: removing block 20 also loses more margin when S sits ~1,000 rather than ~250 tokens
  before V. The placement contrast is still about twice the gap contrast. So for sim1 the S–V distance is a second
  factor, not the whole story; for map2 and wanda50 the effect follows V's distance only.

### Audit result 2: position-binned WikiText NLL (runs/analysis/pos_nll_{8b,14b,granite}.json, 23:53 KST)
- 40 chunks of 4,096 tokens, mean NLL per 1,024-token bin; increase = compressed − orig; ratio = last bin / first bin
  increase (chunk bootstrap 95% CI).

  | model | increase per bin (0-1k, 1-2k, 2-3k, 3-4k) | last/first | mean |
  |---|---|---|---|
  | 8B sim1 | .019 .019 .020 .025 | 1.31 [0.85, 2.13] | +0.021 |
  | 8B map1 | .059 .052 .036 .039 | 0.67 | +0.046 |
  | 8B map2 | .109 .094 .082 .084 | 0.77 | +0.092 |
  | 8B wanda30 | .020 .023 .022 .018 | 0.87 [0.53, 1.42] | +0.021 |
  | 8B wanda50 | .251 .230 .204 .203 | 0.81 | +0.222 |
  | 14B map1 | .039 .019 .016 .017 | 0.42 | +0.023 |
  | 14B map2 | .093 .073 .063 .065 | 0.70 | +0.073 |
  | Granite relmap1 | .400 .416 .453 .466 | 1.16 [1.03, 1.30] | +0.434 |

- Prediction rule: no model has last/first > 1.5, so the result is "the damage does not show as position-dependent
  LM loss on plain text". This also gives the missing 14B map NLL (+0.023, +0.073 on this 4,096-token protocol;
  not the same protocol as the earlier wiki NLL numbers).

### Audit result 1 (partial): value-only margin on hold (01:20 KST 12/9; scripts/audit_vonly.py)
- Qwen3-8B orig value-only mean near 21.97, far 14.33. sim1 near −34% far −66%, Δplace +2.04 [cluster +0.87, +3.17];
  sim4 −48% / −101%, +3.78 [+2.05, +5.47]; map1 +4% / −20%, +3.75 [+2.80, +4.71].
- Granite orig near 4.20, far 3.02. sim1 −1% / −2%, +0.02; relmap1 −5% / −89%, +2.48 [+1.95, +3.02];
  blk2 −21% / −107%, +2.34; blk4 +17% / −50%, +2.22.
- So far the prediction (CI above 0, far loses more in % than near) holds for every damage model run. 14B map1/map2
  failed with CUDA OOM at --gpu-mem 0.85 on bai-a6000; rerun at 0.75 with expandable segments (with 14B orig).

### Audit result 1: value-only margin, all runs except rand4_3 (02:50 KST 12/9; scripts/audit_vonly.py)
- Qwen3-8B (near / far change, Δplace [family-cluster CI]): map2 −16% / −46%, +3.12 [+1.72, +4.66]; wanda30 0% / −7%,
  +1.01 [+0.39, +1.59]; wanda50 −20% / −60%, +4.22 [+2.91, +5.66]; awq +10% / +2%, +1.97 [+1.30, +2.68];
  nf4 +10% / +16%, −0.10 [−0.68, +0.57].
- Qwen3-14B (orig near 25.19, far 21.35): bi2 −9% / −12%, +0.22 [−0.07, +0.50]; map1 −8% / −35%, +5.59 [+3.87, +7.66];
  map2 −10% / −59%, +10.14 [+6.91, +13.61]; wanda50 −18% / −32%, +2.32 [+1.35, +3.37].
- Prediction (damage models: CI above 0 and far loses more in % than near): holds for sim1, sim4, map2, wanda50,
  14B map1, map2, Granite relmap1, blk2. Prediction (awq, nf4: far change not below −10%): holds (+2%, +16%).
  rand4_3 still running. The quote term does not drive the placement result.

## 2026-12-10

### Pre-registration (13:50 KST, before running): two cheap re-analyses of the quote-included hold margins
Data: held-out 1,024 scenarios, `margin_<model>.jsonl` (closing quote scored). Models: sim1 (BI-1), map2, wanda50,
wanda30, awq, nf4. Scenario bootstrap B=2,000. Script: `scripts/analyze_matched.py`.
1. **P(m>0) placement.** For each cell, P = share of scenarios with margin > 0. near = mean of d0o0/d0o1, far = mean of
   d1o0/d1o1. Δplacement_P = (P_orig,far − P_comp,far) − (P_orig,near − P_comp,near).
   Prediction: sim1, map2, wanda50 above 0 with CI above 0; awq, nf4 CI covering 0 or |Δ| < 0.03; wanda30 |Δ| < 0.03.
2. **Baseline-matched bins.** Near and far cells differ in original margin (near ~19, far ~12). Pool scenario-cells,
   bin by original margin (bins of width 4 from 0 to 28), and inside each bin compare the mean drop (orig − comp)
   of far cells with that of near cells; average the per-bin differences weighted by the smaller cell count.
   Prediction: sim1, map2, wanda50 matched Δ > 0 with CI above 0; awq, nf4 CI covering 0 or below 0.
   If the matched Δ for a damage model is under half its unmatched Δplacement, write "much of the placement gap
   follows from the lower baseline margin of far cells".

### Result (14:05 KST): P(m>0) placement and baseline-matched bins (`scripts/analyze_matched.py`, hold, quote-included)

  | model | P(m>0) near orig→comp | P(m>0) far orig→comp | Δplacement_P [95% CI] | unmatched Δplace | matched Δplace [95% CI] |
  |---|---|---|---|---|---|
  | sim1 | 1.000 → 0.964 | 0.946 → 0.719 | +0.191 [+0.171, +0.212] | +1.67 | +2.51 [+2.13, +2.90] |
  | map2 | 1.000 → 0.976 | 0.946 → 0.768 | +0.155 [+0.136, +0.175] | +2.50 | +4.80 [+4.34, +5.26] |
  | wanda50 | 1.000 → 0.985 | 0.946 → 0.761 | +0.170 [+0.153, +0.189] | +4.13 | +6.47 [+6.11, +6.85] |
  | wanda30 | 1.000 → 1.000 | 0.946 → 0.938 | +0.009 [+0.001, +0.017] | +0.83 | +1.37 [+1.19, +1.54] |
  | awq | 1.000 → 1.000 | 0.946 → 0.962 | −0.016 [−0.025, −0.006] | +1.60 | +2.49 [+2.27, +2.72] |
  | nf4 | 1.000 → 1.000 | 0.946 → 0.966 | −0.020 [−0.028, −0.011] | −0.24 | +0.75 [+0.57, +0.96] |

- Prediction 1 (P(m>0)): **holds** for all six. On the "is the valid value still preferred" scale, the three damage
  models lose 15–19 points of far scenarios and at most 4 points of near ones; wanda30, AWQ and NF4 move by under 2 points.
- Prediction 2 (matched bins): damage models above 0 with CI above 0, **holds**. AWQ and NF4 CI covering 0 or below,
  **fails**: AWQ +2.49, NF4 +0.75, both with CI above 0. Matching raises every model's Δ by 0.8–2.5 (wanda30 too), so
  the matched contrast carries an offset of its own (low-margin near cells are rare and atypical). Within that scale,
  wanda50 and map2 stay well above AWQ, but **sim1 (+2.51) is not separable from AWQ (+2.49)** in margin units.
  The "under half" sentence is not triggered (matched ≥ unmatched for every damage model).
- Reading: the P(m>0) result is the cleaner baseline-free check and supports the placement claim; the margin-unit
  comparison of BI-1 against AWQ should not be stated without the P(m>0) or %-change framing.

### Pre-registration (14:35 KST, before running): S-only control (V fixed, only S moves)
Question: is the far loss "forgetting the distant valid value" or "failing to order two values / leaning to the
first mention"? In E1 S always sits in the first exchange, so S is farther than V and is the first mention.
Data: `generate_gap.py --s-start`, held-out families (16 eval types × idx 64–79 = 256 scenarios), conflict only,
V near (~130) or far (~2,050) fixed, S at three positions: gap ≈256 tokens before V (g0), ≈1,024 (g1), first exchange
(g2, the E1 layout). Length fixed. Value-only margin (`run_margin.py --no-quote`), models orig, sim1, map2, wanda50,
awq, nf4. drop = orig − compressed; scenario bootstrap B=2,000.
Contrasts per model: placement at fixed S gap = drop(d1g0) − drop(d0g0); S-position at fixed far V =
drop(d1g2) − drop(d1g0).
Predictions:
1. placement at fixed gap: sim1, map2, wanda50 above 0 with CI above 0 (the far loss survives with S right before V).
2. S-position at far V: map2 and wanda50 CI covers 0 or |Δ| below a third of their placement contrast; sim1 > 0
   (gap96 showed an S–V gap effect for sim1, +2.03).
3. awq, nf4: both contrasts within ±1.0.
Reading fixed now: if prediction 1 holds and the S-position contrast is small, write "the far loss is mainly about
V's distance, not about S being the first mention"; if the S-position contrast is at least as large as placement,
write "first-mention / order effects carry a large part of the far loss".

### Environment check (15:20 KST)
- bai-ada was re-created with a new image (system vLLM 0.34.0, torch 2.14, transformers 5.22; user site on
  PYTHONPATH). First queue (7 value-only jobs, 14:28) failed at import; no results.
- New venv `venv1210` + `env1210.sh` on the server pins the paper stack: vLLM 0.11.1, transformers 4.57.1,
  torch 2.9.0+cu128 (paper: +cu129). Check: value-only margin of orig and sim1 on hold256 (1,024 records) against the
  12/8 files: mean |diff| 0.0005 nats, max 0.25 (orig) / 0.50 (sim1); means 18.188 vs 18.187 and 9.554 vs 9.553.
  New runs from this stack are treated as comparable with the paper runs.
- S-only data `data/sonly256.jsonl` (1,536 records): far V gap g0 224–288, g1 994–1,057, g2 (S in first exchange)
  1,201–1,400 (mean 1,309); near V g2 3,116–3,328. Note: for far V, g2 is only ~290 tokens farther than g1, so the
  g2 − g1 step mainly tests "first exchange / first mention", and g2 − g0 the full S move.

### Re-run note (12/10 evening)
- The 15:19 queue (`gpu_queue.sh`) started several jobs on the same GPU before the first had allocated memory; all
  but `sonly/orig` died at start with "Free memory on device ... less than desired GPU memory utilization". Re-run
  22:55 KST with one sequential lane per GPU (`logs/lane_{0..3}.sh`).

### Result (23:40 KST, partial: NF4 still running): S-only control, value-only margin, 256 scenarios
Cells: d0 = V near, d1 = V far; g0 = S ~257 tokens before V, g1 ~1,024, g2 = S in the first exchange
(far: ~1,309; near: ~3,227). Mean margin orig → compressed.

  | model | near g0 | near g1 | near g2 | far g0 | far g1 | far g2 |
  |---|---|---|---|---|---|---|
  | sim1 | 16.60 → 13.30 | 19.08 → 14.18 | 20.61 → 12.52 | 11.50 → 4.23 | 11.54 → 2.08 | 12.44 → 2.02 |
  | map2 | 16.60 → 8.21 | 19.08 → 11.22 | 20.61 → 16.38 | 11.50 → −1.15 | 11.54 → −0.32 | 12.44 → 5.36 |
  | wanda50 | 16.60 → 8.32 | 19.08 → 10.91 | 20.61 → 15.54 | 11.50 → −1.34 | 11.54 → −1.12 | 12.44 → 3.35 |
  | awq | 16.60 → 20.03 | 19.08 → 22.24 | 20.61 → 22.55 | 11.50 → 11.22 | 11.54 → 11.46 | 12.44 → 12.49 |

  | model | placement at g0 [95% CI] | S first − g0, far V | S first − g1, far V |
  |---|---|---|---|
  | sim1 | +3.97 [+3.40, +4.58] | +3.16 [+2.64, +3.69] | +0.96 [+0.52, +1.41] |
  | map2 | +4.27 [+3.37, +5.16] | −5.57 [−6.46, −4.72] | −4.78 [−5.58, −3.99] |
  | wanda50 | +4.56 [+3.96, +5.19] | −3.75 [−4.39, −3.06] | −3.57 [−4.12, −3.04] |
  | awq | +3.71 [+3.27, +4.16] | −0.32 [−0.79, +0.12] | −0.12 [−0.46, +0.20] |

(contrasts are differences of drops = orig − compressed; positive S contrast = S in the first exchange hurts more.)
- Prediction 1 (placement at fixed gap, damage models CI above 0): **holds** for sim1, map2, wanda50. The far loss
  survives with S right before V.
- Prediction 2: sim1 S-position > 0, **holds** (+3.16). map2 and wanda50 "S-position small": **fails**, and in the
  opposite direction from a first-mention account: for map2 and wanda50, S in the first exchange is the *least*
  harmful position. With S ~257–1,024 tokens before a far V, their far margin goes below 0 (they prefer S).
- Prediction 3 (awq within ±1.0): S-position **holds**; placement **fails** (+3.71), but this is the near-rise
  pattern seen before (near 16.60 → 20.03 while far stays at 11.50 → 11.22), not a far loss.
- Reading: the reading rule fixed in advance assumed a positive S-position effect. What we see is: (a) for map2 and
  wanda50 the far loss is not caused by S being the first mention; it is largest when S and V both sit outside the
  recent window and close to each other, i.e. an ordering failure between two distant values; (b) for sim1 the first
  exchange adds loss, consistent with the S–V gap effect found in gap96. Neither account alone covers all three.
- NF4 (00:15 KST 12/11): near g0/g1/g2 16.60 → 19.90 / 19.08 → 21.24 / 20.61 → 23.67; far 11.50 → 14.26 /
  11.54 → 14.38 / 12.44 → 15.71. placement(g0) +0.54 [+0.15, +0.95]; S first − g0 −0.50 [−0.93, −0.08];
  S first − g1 −0.43 [−0.80, −0.10]. Prediction 3 (within ±1.0): **holds** for NF4 on both contrasts.

### Result (12/11 early morning): value-token re-measurement, item 3 and magnitude pruning (scenario bootstrap B=2,000)
Qwen3-8B held-out 1,024 (orig value-only near 21.97, far 14.33):
- wanda60: near 13.89 (−37%), far 2.14 (−85%), Δplace +4.11 [+3.75, +4.47]
- wanda50_taskcal: near 15.39 (−30%), far 4.87 (−66%), Δplace +2.88 [+2.58, +3.17]
- wanda50_uc2: near 16.87 (−23%), far 4.18 (−71%), Δplace +5.05 [+4.78, +5.35]
- mag50 (magnitude 50%): near 2.22 (−90%), far 0.18 (−99%), Δplace −5.61 [−5.90, −5.30]; the model is broken at
  both positions, so Δplace in nats is not meaningful here (near has more to lose).
Granite hold256 (orig near 4.20, far 3.02): wanda50 near 3.57 (−15%), far 2.39 (−21%), Δplace +0.01 [−0.27, +0.28];
blk0 near −0.16 (−104%), far −0.13 (−104%), Δplace −1.21 [−1.44, −0.96]; blk3 output missing (not yet checked why).
- The quote-included Wanda dose and calibration results keep their direction on value tokens (far loses more in %).

### Reviewer-2 checks on the S-only control (12/11 04:00 KST; margins as above, scenario bootstrap B=2,000)
P(m>0) by cell (near g0/g1/g2 | far g0/g1/g2):
- orig 0.992/1.000/1.000 | 0.938/0.930/0.953
- sim1 0.988/0.996/0.965 | 0.672/0.602/0.633
- map2 0.855/0.898/0.973 | 0.445/0.500/0.738
- wanda50 0.918/0.949/0.988 | 0.391/0.414/0.668
- awq 1.000/1.000/1.000 | 0.906/0.898/0.957 ; nf4 1.000/1.000/1.000 | 0.961/0.938/0.965
Drop in nats (orig − compressed) [95% CI], near g0/g1/g2 | far g0/g1/g2:
- sim1 3.30 [2.75, 3.82] / 4.90 [4.39, 5.38] / 8.09 [7.48, 8.68] | 7.27 [6.59, 7.91] / 9.47 [8.84, 10.07] / 10.43 [9.76, 11.08]
- map2 8.39 [7.57, 9.25] / 7.86 [6.88, 8.88] / 4.23 [3.21, 5.31] | 12.65 [11.71, 13.65] / 11.86 [10.83, 12.87] / 7.08 [5.91, 8.23]
- wanda50 8.28 [7.53, 9.03] / 8.17 [7.40, 8.94] / 5.07 [4.40, 5.78] | 12.84 [12.06, 13.60] / 12.66 [11.99, 13.40] / 9.09 [8.35, 9.84]
- awq −3.43 / −3.16 / −1.94 | +0.28 [−0.22, 0.79] / +0.08 / −0.04 ; nf4 −3.30 / −2.16 / −3.07 | −2.76 / −2.83 / −3.26
Observations (no new reading rule):
- For map2 and wanda50, under half of far scenarios still prefer V when S sits 257 or 1,024 tokens before V
  (P 0.39–0.50); with S in the first exchange 0.67–0.74.
- g0 and g1 do not differ for map2 or wanda50 (CIs overlap at both near and far), so moving S from ~257 to ~1,024
  tokens before V does not matter; only taking S out of the first exchange does. The same holds at near V.
- For sim1 the drop grows as S moves away from V, at both near and far.
- Generation on the same data (orig, sim1, map2, wanda50) is running (`runs/sonly/<model>.jsonl`).

### Result (12/11 14:50 KST): S-only control, generation (4 samples per record, 256 scenarios × 6 cells)
Error rate (almost all errors are the stale value S; orig/sim1/map2/wanda50 stale-value outputs 169/1,163/1,546/1,674
of 6,144), near g0/g1/g2 | far g0/g1/g2:
- orig 0.007/0.000/0.000 | 0.070/0.062/0.097
- sim1 0.011/0.006/0.037 | 0.325/0.403/0.372
- map2 0.155/0.140/0.062 | 0.552/0.510/0.271
- wanda50 0.082/0.051/0.010 | 0.631/0.574/0.322
- Generation agrees with margin and P(m>0): for map2 and wanda50 more than half of far outputs are S when S sits
  257–1,024 tokens before V, and about 0.3 when S is in the first exchange; sim1 does not show that drop.

### Granite block 3 removed (value-only, hold256): near 4.20 → 4.78 (+14%), far 3.02 → 2.19 (−28%),
Δplace +1.42 [+1.18, +1.68].

### Result (12/11, logged 12/14): S-only control on Qwen3-14B, value-only margin, 256 scenarios
Map-2 (14B) vs 14B orig, orig → comp (change), drop [95% CI], P(m>0) orig → comp:
- near g0 24.64 → 19.71 (−20%), 4.93 [4.32, 5.55], 1.000 → 0.988; g1 24.85 → 21.69 (−13%), 3.16 [2.70, 3.65];
  g2 24.83 → 21.45 (−14%), 3.38 [2.95, 3.84]
- far g0 20.35 → 2.01 (−90%), 18.34 [17.22, 19.56], 1.000 → 0.562; g1 19.81 → 4.37 (−78%), 15.44 [14.27, 16.62],
  1.000 → 0.660; g2 19.60 → 5.49 (−72%), 14.11 [12.91, 15.31], 0.988 → 0.688
- placement at g0 +13.41 [+12.29, +14.57]; S first − g0 −4.23 [−5.19, −3.23]; S first − g1 −1.33 [−2.19, −0.48].
- Same direction as 8B Map-2: the far loss stays with S right before V, and S in the first exchange is the least
  harmful position. In 14B the loss also shrinks step by step from g0 to g1 to g2 (8B: g0 ≈ g1). Margin only;
  14B generation on this data was not run.

### Value-only table for the paper (12/14, from existing files only; `scripts/vonly_table.py`, output `results/vonly_table_1214.txt`)
- Recomputed near/far absolute margins and Δplacement with scenario and family-cluster bootstrap (B=2,000, seed 0) for
  every value-only file on the server: hold (8B: sim1, sim4, map1, map2, wanda30/50/60, wanda50_taskcal, wanda50_uc2,
  awq, nf4, rand4_3, mag50), m2_q14 (bi2, map1, map2, wanda50), m2_granite (sim1, relmap1 = block 1, blk0, blk2, blk3,
  blk4, wanda50), and the S-only near cells. Values match the earlier audit entries; CIs can differ in the second
  decimal from earlier runs because of the bootstrap seed.
- rand4_3 value-only: near +6%, far −8%, Δplace +2.51 [family-cluster +1.37, +3.54] (mostly from near rising).
- Not available as value-only: 8B Wanda attention-only / MLP-only, 14B bi1, Wanda attn/mlp, Wanda 60/70%, and every
  Qwen2.5 run (only quote-included margins exist).

### README reproduction check (12/14–12/15, bai-ada GPUs 0–1; GPUs 2–3 busy with another user job)
Fresh GitHub tarball + new venv from `requirements.txt`, README commands in order (after the README fixes in commit
162cc1b). Full scale unless noted.
- Data (4 commands): prompts identical to the paper files (eval_hold 4,096, pilot 256, calib 512, gap96 384).
- score_layers + prune sim k=1: removes block 20, as in the paper.
- Original model: error rate 1.1 / 0.0 / 11.4 / 9.7% (all five outputs per record counted; Table 6 11.5 for far);
  quote-included margin 20.55 / 17.71 / 14.30 / 10.36, mean |diff| to the paper file 0.0009; value-only identical.
- BI-1: error rate 3.8 / 4.0 / 22.7 / 39.2% (Table 6: 3.9 / 4.2 / 22.5 / 39.2); value-only margin near 14.60, far 4.92,
  mean |diff| 0.0001; quote-included margin 15.15 / 11.55 / 7.53 / 2.18 (Table 6 cells 15.17 / 11.59 / 7.59 / 2.22;
  near 13.35 vs 13.38, far 4.85 vs 4.91, −60%). Per-scenario quote-included differences average 0.36 nats; cause not
  checked (the value-only run of the same model matches exactly).
- WikiText NLL: orig 2.3589 (paper 2.358), BI-1 2.3779, ΔNLL +0.019 (paper +0.02).
- Sweep (reduced: none, 10, 13, 20 on pilot): near/far means within 0.03 nats of the paper sweep; per-scenario mean
  |diff| 0.34–0.46.
- map2 and NF4 checkpoints: byte-identical to the paper checkpoints. Wanda 50%: not byte-identical; on 40 checked
  linear layers 12 identical and zero-mask agreement ≥ 99.97% (mean 99.995%).
- Not run: the step-4 analysis scripts, full 36-block sweep, AWQ (published checkpoint).
