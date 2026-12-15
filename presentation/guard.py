"""CLI for Incident Memory Guard.

  python -m presentation.guard load
  python -m presentation.guard review <diff_file>
  python -m presentation.guard review --staged

Exit codes: 0 = pass, 1 = high risk, 2 = bad usage, 3 = guard error (not a verdict).
"""

import subprocess
import sys
from typing import Any

from backend.judge import review_diff
from backend.memory import load_data

EXIT_OK, EXIT_HIGH, EXIT_USAGE, EXIT_ERROR = 0, 1, 2, 3
MAX_DIFF_CHARS = 20000  # cap on the diff text sent to the LLM


def _print_report(result: dict[str, Any]) -> None:
    """Readable terminal report."""
    print(f"Risk:        {result['risk'].upper()}")
    print(f"Reason:      {result['reason']}")
    cites = ", ".join(result["citations"]) or "none"
    print(f"Citations:   {cites}")
    print(f"Suggestion:  {result['suggestion']}")


def _cap_diff(diff_text: str) -> str:
    """Limit the diff sent to the LLM and tell the user if it was cut."""
    if len(diff_text) <= MAX_DIFF_CHARS:
        return diff_text
    print(
        f"NOTICE: diff truncated from {len(diff_text)} to {MAX_DIFF_CHARS} characters. "
        "The part after the cut was not reviewed."
    )
    return diff_text[:MAX_DIFF_CHARS]


def _staged_diff() -> str:
    out = subprocess.run(
        ["git", "diff", "--cached"], capture_output=True, text=True, check=True
    )
    return out.stdout


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "load":
        load_data()
        return 0

    if len(argv) == 3 and argv[1] == "review":
        try:
            if argv[2] == "--staged":
                diff_text = _staged_diff()
            else:
                with open(argv[2], encoding="utf-8") as f:
                    diff_text = f.read()
            if not diff_text.strip():
                print("No changes to review.")
                return EXIT_OK
            result = review_diff(_cap_diff(diff_text))
        except Exception as err:  # noqa: BLE001 - any failure is a guard error, not a verdict
            print(f"GUARD ERROR: {type(err).__name__}: {str(err)[:300]}")
            return EXIT_ERROR
        _print_report(result)
        return EXIT_HIGH if result["risk"] == "high" else EXIT_OK

    print("Usage: python -m presentation.guard load | review <diff_file> | review --staged")
    return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main(sys.argv))
