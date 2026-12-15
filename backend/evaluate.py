"""Eval: run every labeled diff with and without memory, compute real metrics.

Nothing here is hardcoded. All numbers come from the review_diff results.
Run: python -m backend.evaluate
"""

import csv
import json
import sys
from pathlib import Path
from typing import Any

from backend.judge import ID_PATTERN, review_diff

ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / "database" / "draft_labels.csv"
SAMPLES = ROOT / "database" / "samples"
OUT_DIR = ROOT / "database" / "evals"


def load_labels() -> list[dict[str, Any]]:
    """Read the label CSV. Citations are separated by ';'."""
    rows: list[dict[str, Any]] = []
    with LABELS.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            cites = [c.strip() for c in r["expected_citations"].split(";") if c.strip()]
            rows.append(
                {
                    "diff_file": r["diff_file"].strip(),
                    "expected_risk": r["expected_risk"].strip().lower(),
                    "expected_citations": cites,
                    "note": r["note"].strip(),
                }
            )
    return rows


def _run(diff_text: str, use_memory: bool) -> dict[str, Any]:
    """Run one review. Errors are caught and recorded so the run continues."""
    try:
        res = review_diff(diff_text, use_memory=use_memory)
        return {
            "risk": res["risk"],
            "reason": res["reason"],
            "citations": res["citations"],
            "memory_context": res["memory_context"],
            "error": None,
        }
    except Exception as err:  # noqa: BLE001 - we want to record any failure
        return {"risk": None, "reason": "", "citations": [], "memory_context": "", "error": f"{type(err).__name__}: {err}"}


def _rate(num: int, den: int) -> float | None:
    return round(num / den, 3) if den else None


def compute_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Accuracy and false positive rate for both modes, citation correctness for memory."""
    metrics: dict[str, Any] = {}
    for mode in ("with_memory", "without_memory"):
        ok = [r for r in results if r[mode]["error"] is None]
        correct = sum(1 for r in ok if r[mode]["risk"] == r["expected_risk"])
        low = [r for r in ok if r["expected_risk"] == "low"]
        fp = sum(1 for r in low if r[mode]["risk"] == "high")
        metrics[mode] = {
            "runs_ok": len(ok),
            "runs_failed": len(results) - len(ok),
            "accuracy": _rate(correct, len(ok)),
            "false_positive_rate": _rate(fp, len(low)),
            "false_positive_count": f"{fp}/{len(low)}",
        }

    # Citation correctness (with memory only): share of expected IDs found among valid predictions
    scores: list[float] = []
    invalid = 0
    for r in results:
        m = r["with_memory"]
        if m["error"] is not None:
            continue
        known = set(ID_PATTERN.findall(m["memory_context"]))
        valid = {c for c in m["citations"] if c in known}
        invalid += len([c for c in m["citations"] if c not in known])
        if r["expected_citations"]:
            hit = len([c for c in r["expected_citations"] if c in valid])
            scores.append(hit / len(r["expected_citations"]))
    metrics["with_memory"]["citation_correctness"] = round(sum(scores) / len(scores), 3) if scores else None
    metrics["with_memory"]["citation_rows"] = len(scores)
    metrics["with_memory"]["invalid_predicted_citations"] = invalid
    return metrics


def _cell(r: dict[str, Any]) -> str:
    return "ERROR" if r["error"] else str(r["risk"])


def write_outputs(results: list[dict[str, Any]], metrics: dict[str, Any]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Memory context is long, so keep it out of the saved per-diff results
    slim = [
        {
            **{k: v for k, v in r.items() if k not in ("with_memory", "without_memory")},
            "with_memory": {k: v for k, v in r["with_memory"].items() if k != "memory_context"},
            "without_memory": {k: v for k, v in r["without_memory"].items() if k != "memory_context"},
        }
        for r in results
    ]
    (OUT_DIR / "results.json").write_text(
        json.dumps({"metrics": metrics, "results": slim}, indent=2), encoding="utf-8"
    )

    lines = [
        "| diff | expected | with memory | without memory | citations (with memory) |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        cites = ", ".join(r["with_memory"]["citations"]) or "-"
        lines.append(
            f"| {r['diff_file']} | {r['expected_risk']} | {_cell(r['with_memory'])} "
            f"| {_cell(r['without_memory'])} | {cites} |"
        )
    wm, wo = metrics["with_memory"], metrics["without_memory"]
    lines += [
        "",
        "| metric | with memory | without memory |",
        "|---|---|---|",
        f"| accuracy | {wm['accuracy']} | {wo['accuracy']} |",
        f"| false positive rate | {wm['false_positive_rate']} ({wm['false_positive_count']}) "
        f"| {wo['false_positive_rate']} ({wo['false_positive_count']}) |",
        f"| citation correctness | {wm['citation_correctness']} ({wm['citation_rows']} rows) | n/a |",
        f"| failed runs | {wm['runs_failed']} | {wo['runs_failed']} |",
        "",
    ]
    errors = [
        f"- {r['diff_file']} ({mode}): {r[mode]['error']}"
        for r in results
        for mode in ("with_memory", "without_memory")
        if r[mode]["error"]
    ]
    if errors:
        lines += ["Errors:", *errors, ""]
    (OUT_DIR / "results.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    results: list[dict[str, Any]] = []
    for label in load_labels():
        diff_text = (SAMPLES / label["diff_file"]).read_text(encoding="utf-8")
        print(f"Evaluating {label['diff_file']} ...", flush=True)
        results.append(
            {
                **label,
                "with_memory": _run(diff_text, use_memory=True),
                "without_memory": _run(diff_text, use_memory=False),
            }
        )
    metrics = compute_metrics(results)
    write_outputs(results, metrics)
    print((OUT_DIR / "results.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
