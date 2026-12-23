#!/usr/bin/env bash
# Fast execution build. AnTT is checked separately via Bazel.
set -eu
cd "$(dirname "$0")/.."
rx=${RX_ROOT:-../rattlex/rattlex}
compiler=${RATTLEX:-$rx/build/rattlex}
lib=$rx/library
mkdir -p .build "$(dirname "$2")"
options=(-O3)
if [[ $(uname) == Darwin ]]; then
    options+=(--target arm64-macos)
fi
args=("core=$lib/core/src/lib.rt" "os=$lib/os/src/lib.rt,core"
    "global=$lib/global/src/lib.rt,core" "access=$lib/access/src/lib.rt,core,os"
    "alloc=$lib/alloc/src/lib.rt,core,global" "heap=$lib/heap/src/lib.rt,core,os,access,alloc"
    "std=$lib/std/src/lib.rt,core,os,access,heap,global,alloc")
if [[ $(uname) == Darwin ]]; then
    caches=("$rx"/build/stdlib-*)
    if [[ ${#caches[@]} -eq 1 && -s ${caches[0]}/std.rti ]]; then
        args=()
        for crate in core os global access alloc heap std; do
            args+=("$crate=${caches[0]}/$crate.rti")
        done
    fi
fi
"$compiler" build --unproved "${options[@]}" --threads 3 --crate-name app --output "$2" \
    --library-crates core,os,global,access,alloc,heap,std "${args[@]}" \
    rattlex_io=src/lib.rt,core,std "app=$1,core,os,std,rattlex_io"
