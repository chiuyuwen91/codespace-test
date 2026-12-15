# Incident Memory Guard

## Goal
A review agent that checks a code diff against past incidents and team standards stored in Cognee memory. It says whether the change repeats a past mistake, cites the source, and blocks risky pushes with a git hook. Built at Agentic AI Hackathon 2.0 (Track 4), SF, Dec 15 2026. Submission deadline 4:30 PM PST.

## Layers (keep them separate)
- presentation/  CLI (guard.py), terminal report, git hook
- backend/       judge logic, Cognee memory client, prompts
- database/      Cognee data folder, sample incident and standards files, sample diffs

## Rules
- Never write an API key in code or files. Keys come from .env. Never commit .env.
- Public repo and public checkpoints: sample data only, no real company or personal data.
- Cognee must be called at runtime (recall) for every review. Never hard-code or cache answers.
- Never use fake results. Anything mocked must be labeled MOCK in the output.
- A verdict of high needs at least one citation from recalled memory. No citation means it cannot be high.
- Entire is already enabled. Commit small and often so each step has a checkpoint.
- Do not add features outside the scope below without asking me first.
- No em dashes in any text I will read or submit.
- Before changing code, say what you will change and why. I must understand every change.
- No syntax errors. After editing Python files, run python -m py_compile on them and run the tests before saying the work is done.
- Tool calling must work. After changing anything that calls Cognee or the LLM, run one real call (guard.py load, then guard.py review on a sample diff) and show me the actual output. Never claim it works without running it.
- Do not grant, change or request permissions without asking me first. This covers file permissions, network access, git pushes, the GitHub App, API scopes and any approval prompt. Do not run destructive commands (rm -rf, force push, reset --hard) without asking.

## Entire and privacy (checkpoints are public)
Entire checkpoints contain the full agent transcript and this repo is public. Secret redaction is best effort only.
- Never read, open, print or search .env, cognee_data/, or any file that holds keys. If you need a config value, ask me.
- Never paste or echo any API key, token, login code or callback URL, in a prompt, a command or a file.
- Do not run env, printenv, cat .env, or any command that prints environment variables.
- Do not change git remotes, Entire settings, hooks, or files in .entire/ without asking me first.
- Before every git push: run entire checkpoint list, then entire checkpoint explain <id> --full, and show me the output. Push only after I say yes.
- Push with: git push origin main. Checkpoints sync to origin.
- If a secret ever appears in a transcript, stop and tell me. Do not push.
- Entire moved my old git hooks to .git/hooks/*.pre-entire and still runs them after its own. Our pre-push guard must work with this. Do not overwrite .git/hooks/pre-push. Ask me first.

## Environment
- Runs in GitHub Codespaces (Linux), repo chiuyuwen91/codespace-test, venv folder agentic-ai-hackathon-2/ (activate it first).
- Cognee 1.6.13. Config is in .env (never read it). It sets: custom LLM via the AIsa gateway (OpenAI compatible), model qwen3.7-flash, local fastembed embeddings (all-MiniLM-L6-v2, 384 dims), and fresh storage under cognee_data/.
- Do not change the embedding model or dimensions. Changing them breaks existing data (EmbeddingDimensionMismatchError).
- Our own LLM calls (judge.py) must use the same gateway: OpenAI client with base_url from env LLM_ENDPOINT, api_key from env LLM_API_KEY, model qwen3.7-flash. Read these from the environment only, never print them.
- Recall must be limited to our own dataset (not all datasets). Check the exact parameter name in the Cognee docs before using it.
- The AIsa trial balance is limited and some models need paid balance. Keep prompts short and avoid loops that call the LLM many times.
- Entire CLI needs ENTIRE_TOKEN_STORE=file in the terminal (no system keyring in Codespaces).

## Scope
Must have:
1. Two sources loaded into Cognee: incident note and coding standards.
2. guard.py review reads a diff, recalls from Cognee, returns JSON (risk, reason, citations, suggestion).
3. Memory survives a restart.
4. pre-push hook runs the review and blocks on high risk.
5. One decision checkpoint I can explain.

Bonus, in this order, only if time allows:
Snyk scan and fixes, improve feedback, visible memory source output, load the decision checkpoint into Cognee.

Also in scope: evals (8 labeled diffs: 4 bad, 2 good, 2 tricky; compare with memory and without memory), a short error analysis, a reflection step (check that each citation exists in recalled memory and supports the verdict, one correction round), open an Entire Trail and act on at least one review agent finding before submission. Ask a mentor for the Track 4 prepared repo.

Out of scope: intent-vs-diff comparison, multi-agent.

## How to run
    source agentic-ai-hackathon-2/bin/activate
    python guard.py load                          # load data/ into Cognee
    python guard.py review samples/bad_retry.diff # review one diff
    python guard.py review --staged               # review staged changes
    python -m pytest -q

## Definitions (I write these before testing)
- high = the diff adds or changes behavior that matches an incident's root cause (for example a retry loop with no limit or no backoff) or breaks a numbered rule, AND recall returned that incident or rule as a citation.
- medium = the diff touches an area covered by a rule or incident but the match is unclear, or the citation is weak.
- low (safe) = the diff follows the rule (for example retry has a limit and backoff) or touches unrelated code, and memory returns no matching incident.

## Demo checks
- Restart the terminal, run review on bad_retry.diff: high, cites INC-2041 and RULE-7.
- Run review on good_retry.diff: not high.
- git push with the bad diff is blocked. With the good diff it passes.

## Known facts
- Cognee API: cognee.remember(text, dataset_name=...) and cognee.recall(question). Check docs.cognee.ai for improve and the exact recall return format.
- cognee-cli remember and recall worked with this setup (test: Alice works at Anthropic in San Francisco).
- Entire commands: entire status, entire checkpoint list, entire checkpoint explain <id> (--full for transcript).

## Status
Cognee works end to end (remember and recall tested). Entire is enabled, remote "entire" added, mirror ready. Claude Code installed in the Codespace. Next: first checkpoint (hello.py), then sample data, backend/memory.py, backend/judge.py.
