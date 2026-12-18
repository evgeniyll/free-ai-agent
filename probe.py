#!/usr/bin/env python3
"""Probe free cloud providers and write free-models-status.md."""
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


def c_openrouter():
    status, raw = get("https://openrouter.ai/api/v1/models")
    d = json.loads(raw)
    free = [m["id"] for m in d.get("data", []) if m["id"].endswith(":free")]
    return status == 200, "{} free models".format(len(free))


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


def main():
    checks = [
        check("GitHub Models", c_gh_models),
        check("LLM7.io", c_llm7),
        check("Pollinations", c_pollinations),
        check("OpenRouter (list)", c_openrouter),
        check("Groq", c_groq),
        check("Google Gemini", c_gemini),
    ]
    lines = ["# Free provider status", "", "Checked: " + datetime.now(timezone.utc).isoformat(), "", "| Provider | Status | Detail |", "|---|---|---|"]
    for name, status, detail in checks:
        lines.append("| {} | {} | {} |".format(name, status, detail))
    out = "\n".join(lines) + "\n"
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "free-models-status.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
    print(out)


if __name__ == "__main__":
    main()
