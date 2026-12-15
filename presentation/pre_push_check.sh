#!/bin/sh
# Incident Memory Guard: pre-push check.
# Called from .git/hooks/pre-push.pre-entire (run with sh, no execute bit needed).
# Usage: sh presentation/pre_push_check.sh [--diff-file <path>]
#   --diff-file is for testing: review that file instead of the outgoing commits.
# Exit codes: 0 = push may continue, 1 = blocked (high risk), 3 = guard error (blocked, fail closed).
# This script never reads stdin, so git lfs pre-push still gets git's ref list.

if [ "${GUARD_SKIP:-}" = "1" ]; then
    echo "GUARD SKIPPED (GUARD_SKIP=1)" >&2
    exit 0
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)" || exit 3
PY="$ROOT/agentic-ai-hackathon-2/bin/python"
cd "$ROOT" || exit 3

if [ ! -x "$PY" ]; then
    echo "[guard] venv python not found at agentic-ai-hackathon-2/bin/python. Push blocked (fail closed)." >&2
    exit 3
fi

tmp="$(mktemp "${TMPDIR:-/tmp}/guard-diff.XXXXXX")" || exit 3
trap 'rm -f "$tmp"' EXIT

if [ "$1" = "--diff-file" ] && [ -n "$2" ]; then
    cp "$2" "$tmp" || { echo "[guard] cannot read $2. Push blocked (fail closed)." >&2; exit 3; }
else
    # Review everything that is about to leave: local HEAD against the upstream (or origin/main)
    ref="$(git rev-parse --verify -q '@{upstream}' </dev/null 2>/dev/null || git rev-parse --verify -q origin/main </dev/null 2>/dev/null)"
    if [ -n "$ref" ]; then
        base="$(git merge-base "$ref" HEAD </dev/null)" || { echo "[guard] merge-base failed. Push blocked (fail closed)." >&2; exit 3; }
    else
        base="$(git hash-object -t tree /dev/null)"  # no remote branch yet: review everything
    fi
    git diff "$base" HEAD > "$tmp" </dev/null || { echo "[guard] git diff failed. Push blocked (fail closed)." >&2; exit 3; }
fi

echo "[guard] Reviewing outgoing changes against past incidents and team rules..."
# Cognee logs go to stderr and are hidden. Guard output (verdict or error) is on stdout.
"$PY" -m presentation.guard review "$tmp" </dev/null 2>/dev/null
status=$?

case "$status" in
    0)
        echo "[guard] Passed. Push may continue."
        exit 0
        ;;
    1)
        echo "[guard] PUSH BLOCKED: high risk. See Risk, Reason and Citations above."
        exit 1
        ;;
    *)
        echo "[guard] Guard error (exit $status). Push blocked (fail closed)."
        exit 3
        ;;
esac
