#!/usr/bin/env python3
"""Probe free cloud providers and collect all available free models.

Writes free-models-status.md with:
- per-provider health status
- a collected list of free model ids from each aggregator that exposes one
"""
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone

TIMEOUT = 20


def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.status, r.read().decode("utf-8", "replace")


def post(url, headers, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.status, r.read().decode("utf-8", "replace")


def check(name, fn):
    try:
        ok, detail = fn()
        return name, "OK" if ok else "FAIL", detail
    except Exception as e:
        return name, "FAIL", str(e)[:120]


def gh_token():
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t
    try:
        import subprocess
        return subprocess.check_output(["gh", "auth", "token"], text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None


# ---------- health checks ----------

def c_gh_models():
    t = gh_token()
    if not t:
        return False, "no token"
    status, raw = post("https://models.github.ai/inference/chat/completions",
                      {"Authorization": "Bearer " + t, "Content-Type": "application/json"},
                      {"model": "openai/gpt-4o-mini", "messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 5})
    return status == 200, "HTTP {}".format(status)


def c_llm7():
    status, raw = post("https://api.llm7.io/v1/chat/completions", {"Content-Type": "application/json"},
                      {"model": "gpt-oss:20b", "messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 8})
    return status == 200, "HTTP {}".format(status)


def c_pollinations():
    status, raw = post("https://text.pollinations.ai/openai", {"Content-Type": "application/json"},
                      {"model": "openai", "messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 5})
    return status == 200, "HTTP {}".format(status)


def c_groq():
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        return False, "no key (GROQ_API_KEY)"
    status, raw = get("https://api.groq.com/openai/v1/models", {"Authorization": "Bearer " + key})
    return status == 200, "HTTP {}".format(status)


def c_gemini():
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        return False, "no key (GEMINI_API_KEY)"
    status, raw = get("https://generativelanguage.googleapis.com/v1beta/models?key=" + key)
    return status == 200, "HTTP {}".format(status)


def c_zai():
    key = os.environ.get("ZAI_API_KEY")
    if not key:
        return False, "no key (ZAI_API_KEY)"
    status, raw = post("https://api.z.ai/api/paas/v4/chat/completions",
                      {"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                      {"model": "glm-4.7-flash", "messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 5})
    return status == 200, "HTTP {}".format(status)

def c_nvidia():
    key = os.environ.get("NVIDIA_API_KEY")
    if not key:
        return False, "no key (NVIDIA_API_KEY)"
    status, raw = post("https://integrate.api.nvidia.com/v1/chat/completions",
                      {"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                      {"model": "z-ai/glm-5.3-flash", "messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 5})
    return status == 200, "HTTP {}".format(status)

def c_grexlabs():
    status, raw = post("https://www.grexlabs.in/api/v1/chat/completions", {"Content-Type": "application/json"},
                      {"model": "auto:free", "messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 5})
    return status == 200, "HTTP {}".format(status)


def c_freemodel():
    key = os.environ.get("FREEMODEL_API_KEY")
    if not key:
        return False, "no key (FREEMODEL_API_KEY)"
    status, raw = post("https://freemodel.in/v1/chat/completions",
                      {"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                      {"model": "deepseek-v4.1-flash-1017", "messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 5})
    return status == 200, "HTTP {}".format(status)


# ---------- free model collection ----------

def collect_openrouter():
    status, raw = get("https://openrouter.ai/api/v1/models")
    d = json.loads(raw)
    return [m["id"] for m in d.get("data", []) if str(m.get("id", "")).endswith(":free")]


def collect_freemodel(key):
    if not key:
        return []
    try:
        status, raw = get("https://freemodel.in/v1/models", {"Authorization": "Bearer " + key})
        d = json.loads(raw)
        items = d.get("data") or d.get("models") or []
        return [m.get("id") or m.get("model") for m in items if m.get("id") or m.get("model")]
    except Exception:
        return []


def main():
    results = []
    results.append(check("GitHub Models", c_gh_models))
    results.append(check("LLM7.io", c_llm7))
    results.append(check("Pollinations", c_pollinations))
    results.append(check("OpenRouter (list)", lambda: (True, "{} free models".format(len(collect_openrouter())))))
    results.append(check("Groq", c_groq))
    results.append(check("Google Gemini", c_gemini))
    results.append(check("Z.AI (GLM)", c_zai))
    results.append(check("NVIDIA NIM", c_nvidia))
    results.append(check("GrexLabs (keyless)", c_grexlabs))
    results.append(check("FreeModel.in", c_freemodel))

    # collect free model ids
    or_free = []
    try:
        or_free = collect_openrouter()
    except Exception:
        or_free = []
    fm_key = os.environ.get("FREEMODEL_API_KEY")
    fm_models = collect_freemodel(fm_key) if fm_key else []

    lines = []
    lines.append("# Free provider & model status")
    lines.append("")
    lines.append("Checked: " + datetime.now(timezone.utc).isoformat())
    lines.append("")
    lines.append("## Provider health")
    lines.append("")
    lines.append("| Provider | Status | Detail |")
    lines.append("|---|---|---|")
    for name, status, detail in results:
        lines.append("| {} | {} | {} |".format(name, status, detail))
    lines.append("")

    lines.append("## Collected free models")
    lines.append("")
    lines.append("### OpenRouter ({} free models)".format(len(or_free)))
    lines.append("")
    for m in sorted(or_free):
        lines.append("- `{}`".format(m))
    lines.append("")

    if fm_models:
        lines.append("### FreeModel.in ({} models)".format(len(fm_models)))
        lines.append("")
        for m in sorted(fm_models):
            lines.append("- `{}`".format(m))
        lines.append("")
    else:
        lines.append("### FreeModel.in")
        lines.append("")
        lines.append("_No FREEMODEL_API_KEY set or list unavailable. Free models: gpt-6.2-astra, gpt-6-luna, grok-4.7, claude-haiku-5.5, glm-5.3-flash, deepseek-v4.1-flash-1017._")
        lines.append("")

    lines.append("### Static free models (always available, no key)")
    lines.append("")
    lines.append("- GitHub Models: openai/gpt-4.1, openai/gpt-4o-mini, openai/o4-mini")
    lines.append("- LLM7.io: gpt-oss:20b, gemma4:31b")
    lines.append("- Pollinations: openai, openai-fast")
    lines.append("- Z.AI (free): glm-4.7-flash, glm-4.5-flash, glm-4.6v-flash")
    lines.append("")

    out = "\n".join(lines) + "\n"
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "free-models-status.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
    print(out)


if __name__ == "__main__":
    main()
