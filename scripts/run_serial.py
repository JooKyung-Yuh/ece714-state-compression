"""Serial closed-loop runs with cost: one episode at a time on one dedicated GPU.

Per episode: wall time (limit sc.loop.MAX_SECONDS), time to first token of every
model call (streaming engine), generated tokens, and GPU board energy from the
NVML total-energy counter, cross-checked by integrating sampled power.
Episode order is shuffled with a fixed seed. Prefix reuse across calls is off.
"""
import argparse
import asyncio
import json
import os
import random
import sys
import threading
import time
import zlib

import pynvml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from transformers import AutoTokenizer  # noqa: E402
from vllm import AsyncEngineArgs, AsyncLLMEngine, SamplingParams  # noqa: E402
from vllm.inputs import TokensPrompt  # noqa: E402

from sc.generator import render_ids  # noqa: E402
from sc.loop import MAX_SECONDS, MAX_TOKENS_CALL, MAX_TOKENS_TOTAL, Episode  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--name", required=True)
ap.add_argument("--tokenizer", required=True)
ap.add_argument("--data", required=True)
ap.add_argument("--scenarios", required=True)          # JSON list of scenario_ids
ap.add_argument("--runs", type=int, default=4)
ap.add_argument("--gpu", type=int, required=True)      # physical index for NVML (= CUDA_VISIBLE_DEVICES)
ap.add_argument("--out", required=True)
ap.add_argument("--power-ms", type=int, default=20)    # power sampling period
a = ap.parse_args()


class PowerSampler(threading.Thread):
    """Samples board power (W) with timestamps until stopped."""
    def __init__(self, h, period):
        super().__init__(daemon=True)
        self.h, self.period, self.samples, self.stop = h, period / 1000, [], threading.Event()

    def run(self):
        while not self.stop.is_set():
            self.samples.append((time.perf_counter(), pynvml.nvmlDeviceGetPowerUsage(self.h) / 1000))
            time.sleep(self.period)

    def energy(self, t0, t1):
        """Trapezoid integral of sampled power over [t0, t1] in joules."""
        pts = [(t, p) for t, p in self.samples if t0 <= t <= t1]
        return sum((t2 - t1_) * (p1 + p2) / 2 for (t1_, p1), (t2, p2) in zip(pts, pts[1:]))


async def call(engine, ids, sp, rid):
    """Stream one generation; return (text, n_gen, ttft seconds)."""
    t0, ttft, last = time.perf_counter(), None, None
    async for out in engine.generate(TokensPrompt(prompt_token_ids=ids), sp, rid):
        if ttft is None and out.outputs[0].token_ids:
            ttft = time.perf_counter() - t0
        last = out
    return last.outputs[0].text, len(last.outputs[0].token_ids), ttft


async def episode(engine, tok, e, h, sampler):
    """Run one episode serially and attach timing and energy fields."""
    ttfts, step = [], 0
    e0, t0 = pynvml.nvmlDeviceGetTotalEnergyConsumption(h), time.perf_counter()
    while not e.done:
        ids = render_ids(tok, e.messages, e.rec["tools"])
        tag = f"{e.rec['scenario_id']}|{e.rec['cond']}|{e.run}|{step}"
        sp = SamplingParams(n=1, temperature=0.7, top_p=0.8, top_k=20, min_p=0.0, presence_penalty=0.0,
                            frequency_penalty=0.0, repetition_penalty=1.0,
                            max_tokens=min(MAX_TOKENS_CALL, MAX_TOKENS_TOTAL - e.gen_tokens),
                            seed=zlib.crc32(tag.encode()) % (2**31))
        text, n_gen, ttft = await call(engine, ids, sp, tag)
        ttfts.append(ttft)
        e.apply(text, n_gen, len(ids))
        step += 1
        if not e.done and time.perf_counter() - t0 > MAX_SECONDS:
            e.end, e.success = "time_limit", False
    t1, e1 = time.perf_counter(), pynvml.nvmlDeviceGetTotalEnergyConsumption(h)
    e.seconds = t1 - t0
    return {"ttft": ttfts, "energy_j": (e1 - e0) / 1000, "energy_j_sampled": sampler.energy(t0, t1)}


async def main():
    tok = AutoTokenizer.from_pretrained(a.tokenizer)
    keep = set(json.load(open(a.scenarios)))
    recs = [r for r in map(json.loads, open(a.data)) if r["scenario_id"] in keep]
    eps = [Episode(r, k) for r in recs for k in range(a.runs)]
    random.Random(0).shuffle(eps)                                      # randomised order
    pynvml.nvmlInit()
    h = pynvml.nvmlDeviceGetHandleByIndex(a.gpu)
    t_load = time.perf_counter()
    engine = AsyncLLMEngine.from_engine_args(AsyncEngineArgs(
        model=a.model, tokenizer=a.tokenizer, dtype="bfloat16", seed=0, enable_prefix_caching=False,
        max_model_len=8192, max_num_seqs=1, gpu_memory_utilization=0.85))
    load_s = time.perf_counter() - t_load
    sampler = PowerSampler(h, a.power_ms)
    sampler.start()
    for e in eps[:4]:                                                  # warm-up, discarded
        await episode(engine, tok, Episode(e.rec, 99), h, sampler)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        for i, e in enumerate(eps):
            cost = await episode(engine, tok, e, h, sampler)
            row = e.record(a.name)
            row.update(cost, order=i)
            f.write(json.dumps(row) + "\n")
            f.flush()
    sampler.stop.set()
    mem = pynvml.nvmlDeviceGetMemoryInfo(h).used / 2**30
    print(json.dumps({"model": a.name, "episodes": len(eps), "success": sum(e.success for e in eps),
                      "load_seconds": round(load_s, 1), "gpu_mem_used_gib": round(mem, 2),
                      "gpu": pynvml.nvmlDeviceGetName(h)}))
    engine.shutdown()


asyncio.run(main())
