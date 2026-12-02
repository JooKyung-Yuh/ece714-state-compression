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
