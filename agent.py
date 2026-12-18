#!/usr/bin/env python3
"""Free cloud AI agent.

Tries several free providers in order and prints the first successful answer.
No paid keys are required for GitHub Models (uses gh token), LLM7 or Pollinations.
Groq and Gemini are used only when their API keys are present in the environment.

Usage:
    python agent.py "your prompt"
    python agent.py --provider groq "your prompt"
    python agent.py --out answer.txt "your prompt"
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

TIMEOUT = 60


def http_post(url, headers, body):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.status, r.read().decode("utf-8", "replace")


def http_get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.status, r.read().decode("utf-8", "replace")


def parse_answer(raw):
    """Accept either a JSON chat-completion or a plain-text body."""
    raw = raw.strip()
    if raw.startswith("{"):
        try:
            d = json.loads(raw)
            if "choices" in d:
                msg = d["choices"][0].get("message", {})
                return (msg.get("content") or msg.get("reasoning")
                        or d["choices"][0].get("text") or "").strip()
            if "candidates" in d:
                return d["candidates"][0]["content"]["parts"][0].get("text", "").strip()
            if "content" in d:
                return str(d["content"]).strip()
        except Exception:
            pass
    return raw


def gh_token():
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t
    try:
        import subprocess
        out = subprocess.check_output(["gh", "auth", "token"], text=True, stderr=subprocess.DEVNULL)
        return out.strip()
    except Exception:
        return None


def provider_github_models(prompt, model):
    token = gh_token()
    if not token:
        raise RuntimeError("no GitHub token (run: gh auth login)")
    url = "https://models.github.ai/inference/chat/completions"
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json",
               "Accept": "application/json"}
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": 512}
    status, raw = http_post(url, headers, body)
    return parse_answer(raw)


def provider_groq(prompt, model):
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY not set")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": 512}
    status, raw = http_post(url, headers, body)
    return parse_answer(raw)


def provider_gemini(prompt, model):
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    url = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent?key={}".format(model, key)
    headers = {"Content-Type": "application/json"}
    body = {"contents": [{"parts": [{"text": prompt}]}]}
    status, raw = http_post(url, headers, body)
    return parse_answer(raw)


def provider_llm7(prompt, model):
    url = "https://api.llm7.io/v1/chat/completions"
    headers = {"Content-Type": "application/json"}
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": 512}
    status, raw = http_post(url, headers, body)
    return parse_answer(raw)


def provider_pollinations(prompt, model):
    url = "https://text.pollinations.ai/openai"
    headers = {"Content-Type": "application/json"}
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": 512}
    status, raw = http_post(url, headers, body)
    return parse_answer(raw)


PROVIDERS = [
    ("github-models", provider_github_models, "openai/gpt-4.1"),
    ("groq", provider_groq, "openai/gpt-oss-120b"),
    ("gemini", provider_gemini, "gemini-2.5-flash"),
    ("llm7", provider_llm7, "gpt-oss:20b"),
    ("pollinations", provider_pollinations, "openai"),
]

FALLBACKS = {
    "github-models": ["openai/gpt-4o-mini", "meta/Llama-4-Scout-17B-16E-Instruct", "deepseek/DeepSeek-V3-0324"],
    "groq": ["llama-3.3-70b-versatile", "qwen/qwen3.8-27b"],
    "gemini": ["gemini-2.5-pro", "gemini-2.0-flash"],
    "llm7": ["gemma4:31b", "mistral-Nemo-Instruct-2407"],
    "pollinations": ["openai-fast"],
}


def try_provider(name, fn, primary, prompt):
    models = [primary] + FALLBACKS.get(name, [])
    last_err = None
    for m in models:
        try:
            ans = fn(prompt, m)
            if not ans:
                raise RuntimeError("empty answer")
            return m, ans
        except Exception as e:
            last_err = e
            continue
    raise last_err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt", nargs="+", help="prompt text")
    ap.add_argument("--provider", default="auto", help="auto or one of: " + ",".join(p[0] for p in PROVIDERS))
    ap.add_argument("--out", help="write answer to file")
    ap.add_argument("--list", action="store_true", help="list providers and exit")
    args = ap.parse_args()

    if args.list:
        for name, _, model in PROVIDERS:
            print("{:18} default model: {}".format(name, model))
        return 0

    prompt = " ".join(args.prompt)

    if args.provider != "auto":
        chosen = [p for p in PROVIDERS if p[0] == args.provider]
        if not chosen:
            print("unknown provider: " + args.provider, file=sys.stderr)
            return 2
        order = chosen
    else:
        order = PROVIDERS

    for name, fn, primary in order:
        print("[{}] trying {} ...".format(name, primary), file=sys.stderr)
        try:
            model, ans = try_provider(name, fn, primary, prompt)
            print("[{}] OK (model={})".format(name, model), file=sys.stderr)
            print(ans)
            if args.out:
                with open(args.out, "w", encoding="utf-8") as f:
                    f.write(ans)
            return 0
        except Exception as e:
            print("[{}] FAILED: {}".format(name, e), file=sys.stderr)
            continue

    print("all providers failed", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
