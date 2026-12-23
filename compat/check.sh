#!/usr/bin/env bash
# Run from the package root. Keep cases and traces to reproduce mismatches.
set -euo pipefail
driver=${1:-.build/compat}
cli=${RATTLEX_ANYTHING:-rattlex-anything}
python=${PYTHON:-python3}
[[ -x "$driver" ]] || { echo "Missing executable driver: $driver" >&2; exit 1; }
mkdir -p .build
out=$(mktemp -d .build/compat-check.XXXXXXXX)
echo "Cases and recordings in $out" >&2
version=$("$python" -c 'import platform; assert platform.python_implementation() == "CPython"; print("CPython", platform.python_version())')
for split in train heldout; do
    "$python" compat/cases.py --split "$split" > "$out/$split.jsonl"
    RATTLEX_REFERENCE_VERSION="$version" "$cli" record "$out/$split.jsonl" \
        "$out/$split.trace.jsonl" -- "$python" compat/adapter.py reference
    "$cli" compare "$out/$split.trace.jsonl" -- "$python" compat/adapter.py candidate "$driver"
done
