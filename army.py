#!/usr/bin/env python3
"""Agent army: run many free cloud agents in parallel.

Usage:
    python army.py --tasks tasks.txt --agents 30 --out results
    python army.py --goal "Build a todo app" --agents 10 --out results
    python army.py --list-roster
"""
import argparse
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import agent  # noqa: E402

# Top free Chinese + American models. Each entry: (provider, model).
ROSTER = [
    # Chinese cloud (free)
    ("grexlabs", "zhipu/glm-5.3:free"),
    ("grexlabs", "moonshotai/kimi-k4:free"),
    ("grexlabs", "deepseek/deepseek-v4:free"),
    ("grexlabs", "deepseek/deepseek-r2:free"),
    ("grexlabs", "baidu/ernie-5.5-flash-preview:free"),
    ("grexlabs", "inclusionai/ling-3.2-flash:free"),
    ("grexlabs", "auto:free"),
    ("zai-glm", "glm-4.7-flash"),
    ("openrouter", "deepseek/deepseek-r1:free"),
    ("openrouter", "qwen/qwen-2.5-72b-instruct:free"),
    # American / other free
    ("github-models", "openai/gpt-4.1"),
    ("groq", "openai/gpt-oss-120b"),
    ("gemini", "gemini-3.5-flash"),
    ("openrouter", "meta-llama/llama-3.3-70b-instruct:free"),
    ("nvidia-nim", "z-ai/glm-5.3-flash"),
    ("nvidia-nim", "minimaxai/minimax-m3.1-flash"),
    ("nvidia-nim", "nvidia/nemotron-3.5-super-vl-120b-a12b"),
    ("llm7", "gpt-oss:20b"),
    ("freemodel", "gpt-6.2-astra"),
    ("pollinations", "openai"),
]

_lock = threading.Lock()
_counter = {"i": 0}


def next_slot():
    with _lock:
        i = _counter["i"]
        _counter["i"] += 1
    return i


def run_one(task_id, task_text, roster_offset, thinking=False):
    # Try several models from the roster, starting at roster_offset.
    prompt = task_text
    if thinking:
        prompt = "Think step by step, then answer.\n\n" + prompt
    last_err = None
    for j in range(len(ROSTER)):
        name, model = ROSTER[(roster_offset + j) % len(ROSTER)]
        fn = None
        for n, f, _ in agent.PROVIDERS:
            if n == name:
                fn = f
                break
        if fn is None:
            continue
        try:
            print("[agent {}] {} -> {} ...".format(task_id, name, model), file=sys.stderr)
            ans = fn(prompt, model)
            if not ans:
                raise RuntimeError("empty answer")
            return task_id, name, model, ans
        except Exception as e:
            last_err = e
            print("[agent {}] {} FAILED: {}".format(task_id, name, str(e)[:120]), file=sys.stderr)
            continue
    raise last_err or RuntimeError("all models failed")


def decompose(goal, n):
    prompt = ("Split this goal into exactly {} independent sub-tasks. "
              "Return ONLY a JSON array of {} short task strings, no markdown.\n\nGOAL: {}").format(n, n, goal)
    # use first available provider
    for name, _, primary in agent.PROVIDERS:
        fn = None
        for n2, f, _ in agent.PROVIDERS:
            if n2 == name:
                fn = f
                break
        try:
            raw = fn(prompt, primary)
            # extract JSON array
            start = raw.find("[")
            end = raw.rfind("]")
            if start != -1 and end != -1:
                arr = json.loads(raw[start:end + 1])
                if isinstance(arr, list) and len(arr) >= 1:
                    # pad/truncate to n
                    while len(arr) < n:
                        arr.append(arr[-1])
                    return [str(x) for x in arr[:n]]
        except Exception as e:
            print("decompose via {} failed: {}".format(name, e), file=sys.stderr)
            continue
    # fallback: repeat goal
    return [goal for _ in range(n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--goal", help="high-level goal to split into tasks")
    ap.add_argument("--tasks", help="file with one task per line")
    ap.add_argument("--agents", type=int, default=30, help="number of agents")
    ap.add_argument("--concurrency", type=int, default=6, help="parallel workers")
    ap.add_argument("--out", default="army_results", help="output directory")
    ap.add_argument("--thinking", action="store_true", help="enable thinking mode")
    ap.add_argument("--list-roster", action="store_true")
    args = ap.parse_args()

    if args.list_roster:
        for name, model in ROSTER:
            print("{:16} {}".format(name, model))
        return 0

    if args.tasks:
        with open(args.tasks, encoding="utf-8") as f:
            tasks = [ln.strip() for ln in f if ln.strip()]
    elif args.goal:
        tasks = decompose(args.goal, args.agents)
    else:
        print("provide --goal or --tasks", file=sys.stderr)
        return 2

    # pad to agents count
    while len(tasks) < args.agents:
        tasks.append(tasks[-1] if tasks else "Say OK")
    tasks = tasks[:args.agents]

    os.makedirs(args.out, exist_ok=True)
    results = [None] * len(tasks)

    def worker(i):
        tid = i + 1
        offset = i % len(ROSTER)
        t0 = time.time()
        try:
            aid, name, model, ans = run_one(tid, tasks[i], offset, thinking=args.thinking)
            path = os.path.join(args.out, "agent_{:02d}.txt".format(tid))
            with open(path, "w", encoding="utf-8") as f:
                f.write("TASK: {}\nPROVIDER: {}  MODEL: {}\n\n{}".format(tasks[i], name, model, ans))
            dt = time.time() - t0
            print("[agent {:02d}] DONE in {:.1f}s -> {}".format(tid, dt, path), file=sys.stderr)
            results[i] = (tid, name, model, ans, None)
        except Exception as e:
            print("[agent {:02d}] FAILED: {}".format(tid, e), file=sys.stderr)
            results[i] = (tid, None, None, None, str(e))

    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as ex:
        futs = [ex.submit(worker, i) for i in range(len(tasks))]
        for fu in as_completed(futs):
            pass

    # summary
    ok = sum(1 for r in results if r and r[3] is not None)
    print("\n=== ARMY SUMMARY: {}/{} succeeded ===".format(ok, len(tasks)), file=sys.stderr)
    for r in results:
        if r:
            tid, name, model, ans, err = r
            if err:
                print("agent {:02d}: FAILED {}".format(tid, err), file=sys.stderr)
            else:
                print("agent {:02d}: {} / {} ({} chars)".format(tid, name, model, len(ans or "")), file=sys.stderr)
    return 0 if ok > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
PY