#!/bin/sh
set -eu
cd "$(dirname "$(readlink -f "$0")")"
if command -v uv >/dev/null 2>&1; then
    UV=$(command -v uv)
elif [ -x "${HOME}/.local/bin/uv" ]; then
    UV="${HOME}/.local/bin/uv"
else
    echo "uv not found" >&2
    exit 1
fi
exec "$UV" run python main.py --gui
