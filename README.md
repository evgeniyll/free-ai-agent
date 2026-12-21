# Free AI Agent

Free cloud AI agent that runs on GitHub (Actions) and uses only free providers.

Providers (tried in order, with fallback models):
1. FreeModel.in (free `FREEMODEL_API_KEY`)
2. Google Gemini (free `GEMINI_API_KEY`)
3. GitHub Models (uses `gh` token, no card)
4. OpenRouter (free `:free` models)
5. Groq (free `GROQ_API_KEY`)
6. NVIDIA NIM (free `NVIDIA_API_KEY`, Chinese models: GLM, MiniMax, DeepSeek)
7. Z.AI GLM (free `ZAI_API_KEY`)
8. GrexLabs (no key, Chinese models: GLM, Kimi, DeepSeek, Ernie, Ling)
9. LLM7.io (no key)
10. Pollinations (no key)

## Agent army (30 agents in parallel)
```
python army.py --tasks tasks.txt --agents 30 --concurrency 6 --out results
python army.py --goal "Build a todo app" --agents 10 --out results
python army.py --list-roster
```
Each of the 30 agents in `agents/` defaults to one provider. The army splits a goal into sub-tasks and runs them in parallel. Chinese models (GLM, Kimi, DeepSeek, Ernie, Ling) and US models (GPT, Gemini, Llama, Nemotron) are both in the roster.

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
