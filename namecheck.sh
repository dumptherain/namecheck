#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV="$SCRIPT_DIR/.venv"

if [ ! -d "$VENV" ]; then
    echo "Setting up namecheck (one-time)..."
    python3 -m venv "$VENV"
    "$VENV/bin/pip" install -e "$SCRIPT_DIR" --quiet 2>&1 | tail -1
    echo "Done."
fi

"$VENV/bin/python" -m namecheck "$@"
