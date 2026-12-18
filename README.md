# Free AI Agent

Free cloud AI agent that runs on GitHub (Actions) and uses only free providers.

Providers (tried in order, with fallback models):
1. GitHub Models (uses `gh` token, no card)
2. Groq (needs free `GROQ_API_KEY`)
3. Google Gemini (needs free `GEMINI_API_KEY`)
4. LLM7.io (no key)
5. Pollinations (no key)

## Local use
```
python agent.py "Explain quicksort"
python agent.py --provider llm7 "Say hi"
python agent.py --out answer.txt "Write a haiku"
python agent.py --list
```

## Cloud use (GitHub Actions)
- Actions -> "Free AI Agent" -> Run workflow, enter a prompt.
- Answer is saved as an artifact.
- Add `GROQ_API_KEY` / `GEMINI_API_KEY` in repo Secrets for stronger models (both free, no card).

## Background search
- "Search free models" workflow runs daily and updates `free-models-status.md`.
- Run it manually anytime from the Actions tab.

## Student / researcher upgrades (need .edu or status)
- GitHub Student Developer Pack: https://education.github.com/pack
- Google Gemini Free Student Plan
- Anthropic AI for Science, Modal for Academics, Arcee Trinity Builders, etc.
See the report in `~/Desktop/ai-agents-report/report.md`.
