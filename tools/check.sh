#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
cli=${RATTLEX_ANYTHING:-rattlex-anything}
python3 -B compat/test_adapter.py
python3 -B -m unittest bench.test_run
rpack install --locked
rpack check
case "${1:-local}" in
    local)
        bash tools/consumer.sh --check-only
        bash tools/native.sh tests/src/main.rt .build/tests
        .build/tests
        bash tools/native.sh compat/src/main.rt .build/compat
        bash compat/check.sh .build/compat
        ;;
    linux)
        "$cli" prove -- bazel build //verify:io_kernel
        "$cli" prove -- bazel build //:rattlex_io
        bazel build //tests:io_tests //compat:compat //bench:io_bench
        bazel-bin/tests/io_tests
        bash compat/check.sh bazel-bin/compat/compat
        bash tools/consumer.sh
        ;;
    *) echo 'usage: bash tools/check.sh [local|linux]' >&2; exit 2 ;;
esac
