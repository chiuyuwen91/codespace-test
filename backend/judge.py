"""Judge: recalls memory from Cognee, asks the LLM for a verdict, enforces hard rules.

LLM config is read from the environment only (LLM_ENDPOINT, LLM_API_KEY).
Nothing here prints or logs those values.
"""

import json
import os
import re
import sys
from typing import Any

from openai import OpenAI

from backend.memory import recall_text
from backend.prompts import SYSTEM_PROMPT, build_user_prompt

MODEL = "qwen3.7-flash"
VALID_RISKS = ("high", "medium", "low")
ID_PATTERN = re.compile(r"\b(?:INC-\d+|RULE-\d+)\b")
MAX_DIFF_CHARS_IN_QUESTION = 1500  # keep recall questions short


def _client() -> OpenAI:
    """OpenAI-compatible client for the gateway, config from env only."""
    return OpenAI(base_url=os.environ["LLM_ENDPOINT"], api_key=os.environ["LLM_API_KEY"])


def _summarize_diff(diff_text: str) -> str:
    """One neutral sentence about what the diff does (no verdict), used as the recall topic."""
    resp = _client().chat.completions.create(
        model=MODEL,
        temperature=0,
        messages=[
            {
                "role": "system",
                "content": (
                    "Describe what a code diff does in ONE short neutral sentence. "
                    "State only the behavior and the technical area (for example retries, "
                    "database queries, logging, HTTP calls, worker loops). "
                    "Do not judge it. Do not use words like bad, risky, safe, unsafe, "
                    "dangerous, good, correct or wrong. Output the sentence only."
                ),
            },
            {"role": "user", "content": diff_text[:MAX_DIFF_CHARS_IN_QUESTION]},
        ],
    )
    raw = resp.choices[0].message.content or ""
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    return " ".join(raw.split())  # one line


def _build_memory_context(diff_text: str) -> str:
    """Two live Cognee recalls. Questions ask for facts only, never a verdict."""
    topic = _summarize_diff(diff_text)
    incident_q = (
        f"Which past incidents involved {topic}? Give each incident ID, cause and fix."
    )
    standards_q = (
        f"Which coding rules (RULE IDs) apply to {topic}? Give each rule ID and its exact text."
    )
    incidents = recall_text(incident_q)
    standards = recall_text(standards_q)
    return f"PAST INCIDENTS:\n{incidents}\n\nCODING STANDARDS:\n{standards}"


def _parse_json(raw: str) -> dict[str, Any]:
    """Parse model output as a JSON object. Strips think tags and code fences."""
    text = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # Fall back to the outermost braces if the model added extra text
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise
        data = json.loads(text[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError("model output is not a JSON object")
    return data


def _ask_llm(diff_text: str, memory_context: str) -> dict[str, Any]:
    """Call the LLM. If the JSON is bad, retry once with a short reminder."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_prompt(diff_text, memory_context)},
    ]
    client = _client()
    last_error: Exception | None = None
    for _ in range(2):  # first try plus one retry
        resp = client.chat.completions.create(model=MODEL, messages=messages, temperature=0)
        raw = resp.choices[0].message.content or ""
        try:
            return _parse_json(raw)
        except (json.JSONDecodeError, ValueError) as err:
            last_error = err
            messages = messages + [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": "That was not valid JSON. Reply with the JSON object only."},
            ]
    raise ValueError(f"LLM returned invalid JSON twice: {last_error}")


def _enforce_rules(
    data: dict[str, Any], memory_context: str, apply_citation_rules: bool = True
) -> dict[str, Any]:
    """Hard rules in code: valid risk, real citations only, high needs a citation.

    With apply_citation_rules=False (no-memory baseline) the citation checks are
    skipped and citations are always empty, since no memory means none can be valid.
    """
    reason = str(data.get("reason", "")).strip()
    suggestion = str(data.get("suggestion", "")).strip()

    risk = str(data.get("risk", "")).strip().lower()
    if risk not in VALID_RISKS:
        risk = "medium"
        reason += " [Note: model gave an invalid risk value, set to medium.]"

    if not apply_citation_rules:
        return {
            "risk": risk,
            "reason": reason.strip(),
            "citations": [],
            "suggestion": suggestion,
            "memory_context": memory_context,
        }

    # Keep only citations whose IDs really appear in the recalled memory
    known_ids = set(ID_PATTERN.findall(memory_context))
    raw_cites = data.get("citations", [])
    if not isinstance(raw_cites, list):
        raw_cites = []
    citations: list[str] = []
    for c in raw_cites:
        cid = str(c).strip().upper()
        if cid in known_ids and cid not in citations:
            citations.append(cid)

    if risk == "high" and not citations:
        risk = "medium"
        reason += " [Note: downgraded from high to medium because no valid citation was found in recalled memory.]"

    return {
        "risk": risk,
        "reason": reason.strip(),
        "citations": citations,
        "suggestion": suggestion,
        "memory_context": memory_context,
    }


def review_diff(diff_text: str, use_memory: bool = True) -> dict[str, Any]:
    """Review one diff. Cognee is recalled at runtime on every call.

    use_memory=False is only for the eval baseline: no recall, empty context,
    no citation rules.
    """
    if not use_memory:
        data = _ask_llm(diff_text, "")
        return _enforce_rules(data, "", apply_citation_rules=False)
    memory_context = _build_memory_context(diff_text)
    data = _ask_llm(diff_text, memory_context)
    return _enforce_rules(data, memory_context)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python -m backend.judge <diff_file>")
        return 1
    with open(argv[1], encoding="utf-8") as f:
        diff_text = f.read()
    print(json.dumps(review_diff(diff_text), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
