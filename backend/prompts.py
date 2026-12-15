"""Prompts for the review judge. Kept separate from the logic in judge.py."""

SYSTEM_PROMPT = (
    "You are a code review agent. You judge whether a code diff repeats a past "
    "production incident or breaks a coding standard. "
    "Use ONLY the memory context given in the user message. "
    "Never invent incident or rule IDs. Only cite IDs that appear in the memory context. "
    "Risk levels: high = the diff matches an incident root cause or breaks a numbered rule; "
    "medium = the area is covered but the match is unclear; "
    "low = the diff follows the rule or touches unrelated code. "
    "Output JSON only, with exactly these keys: "
    '"risk" ("high", "medium" or "low"), "reason" (short string), '
    '"citations" (list of IDs such as INC-2041 or RULE-7), "suggestion" (short string). '
    "No text outside the JSON."
)


def build_user_prompt(diff_text: str, memory_context: str) -> str:
    """Build the user message from the diff and the recalled memory."""
    return (
        "MEMORY CONTEXT (from past incidents and team standards):\n"
        f"{memory_context}\n\n"
        "DIFF TO REVIEW:\n"
        f"{diff_text}\n\n"
        "Return the JSON verdict now."
    )
