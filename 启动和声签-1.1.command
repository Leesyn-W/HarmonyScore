#!/bin/zsh
cd "${0:A:h}"
py=/usr/bin/python3
alt="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
if [[ -x "$alt" ]]; then py="$alt"; fi
"$py" -B ipad-local/serve.py --unified
