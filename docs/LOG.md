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
