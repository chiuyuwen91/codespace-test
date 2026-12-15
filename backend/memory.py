"""Cognee memory client for Incident Memory Guard.

All Cognee and LLM config comes from the environment (handled by Cognee
itself). This file never reads or prints keys.
"""

import asyncio
import sys
from pathlib import Path
from typing import Any

import cognee

DATASET_NAME = "incident_guard"
DATA_DIR = Path(__file__).resolve().parents[1] / "database" / "data"
DATA_FILES = ("incidents.md", "standards.md")


async def _load_data() -> int:
    """Store each data file in Cognee, one remember call per file."""
    for name in DATA_FILES:
        text = (DATA_DIR / name).read_text(encoding="utf-8")
        await cognee.remember(text, dataset_name=DATASET_NAME)
        print(f"Loaded {name} into dataset '{DATASET_NAME}'")
    return len(DATA_FILES)


def load_data() -> int:
    """Load incidents and standards into Cognee. Returns number of files."""
    return asyncio.run(_load_data())


def _entry_text(entry: Any) -> str:
    """Pull the readable text out of one recall entry (shape depends on source)."""
    for field in ("answer", "text", "content"):
        value = getattr(entry, field, None)
        if value:
            return str(value)
    return str(entry)


async def _recall_text(question: str) -> str:
    # 'datasets' limits recall to our own dataset (checked in cognee.recall signature)
    # auto_route=False: the default router returned empty or junk answers for fact questions
    results = await cognee.recall(question, datasets=[DATASET_NAME], auto_route=False)
    return "\n\n".join(_entry_text(r) for r in results)


def recall_text(question: str) -> str:
    """Ask Cognee a question, limited to the incident_guard dataset. Plain text out."""
    return asyncio.run(_recall_text(question))


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[1] == "load":
        load_data()
        return 0
    if len(argv) >= 3 and argv[1] == "recall":
        print(recall_text(" ".join(argv[2:])))
        return 0
    print('Usage: python -m backend.memory load | recall "<question>"')
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
