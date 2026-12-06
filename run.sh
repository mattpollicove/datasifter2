#!/usr/bin/env bash

script_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)" || exit 1
cd "$script_dir" || exit 1

if [ -x "$script_dir/.venv/bin/python" ]; then
    python="$script_dir/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    python="$(command -v python3)"
elif command -v python >/dev/null 2>&1; then
    python="$(command -v python)"
else
    printf '%s\n' "Python 3.10 or newer was not found. Install Python and project dependencies first." >&2
    exit 1
fi

exec "$python" -m datasifter "$@"
