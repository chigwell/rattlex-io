#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p .build
# Keep identical loops, assertions, fixtures, and timing boundaries.
sed -e '1d' -e 's/use rattlex_io::BytesIO;/use std::io::{Cursor, Read, Write, Seek, SeekFrom};/' \
    -e 's/BytesIO::new()/Cursor::new(Vec::new())/' \
    -e 's/BytesIO::with_capacity(TOTAL)/Cursor::new(Vec::with_capacity(TOTAL))/' \
    -e 's/BytesIO::from_bytes(initial)/Cursor::new(initial.to_vec())/' \
    -e 's/\.readinto(/.read(/g' \
    -e 's/f.seek(off as i64, 0)/f.seek(SeekFrom::Start(off as u64))/g' \
    -e 's/f.getvalue().unwrap()/f.get_ref().clone()/' \
    -e 's/f.tell().unwrap()/f.position() as usize/' bench/src/main.rt > .build/rust.rs
rustc --edition=2021 -C opt-level=3 -C target-cpu=native .build/rust.rs -o .build/rust
case "${1:-local}" in
    local) bash tools/native.sh bench/src/main.rt .build/rx ;;
    linux)
        bazel build //bench:io_bench
        cp bazel-bin/bench/io_bench .build/rx
        ;;
    *) echo 'usage: bash bench/build.sh [local|linux]' >&2; exit 2 ;;
esac
