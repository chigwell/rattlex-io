#!/usr/bin/env bash
# Exercise a distinct Bazel module that resolves the library through rpack.
set -euo pipefail
case "${1:-}" in
    ""|--check-only) ;;
    *) echo "usage: $0 [--check-only]" >&2; exit 2 ;;
esac
cd "$(dirname "$0")/../examples/consumer"
rpack install --locked
rpack check
rpack tree
if [[ ${1:-} != --check-only ]]; then
    bazel run //:consumer
fi
