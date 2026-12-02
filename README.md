# ECE714: Model compression and conversation history in tool use

Implementation of the ECE714 research proposal (v3.1): does compressing Qwen3-8B
add errors *specifically* when the valid value sits far back in the dialogue
(placement) or competes with an invalidated earlier value (conflict)?

## Layout

| path | role |
|---|---|
| `sc/domains.py` | tool schemas, template families, filler text |
| `sc/generator.py` | 2x2 matched dialogue generator (placement x conflict) |
| `sc/judge.py` | tool-call parser and deterministic answer checker |
| `sc/env.py` | resettable tool environments for closed-loop runs |
| `scripts/` | entry points (generate, prune, run, analyze, measure) |

Server working directory: `/home/work/JooKyung/ece714_sc` (models, data, runs, logs).
