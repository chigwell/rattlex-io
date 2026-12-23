# How to reproduce the speed comparison

Use one quiet Linux x86-64 AVX2 machine. Keep the toolchain and the CPU
affinity fixed. From the root of this checkout, after the [checks](../README.md)
have passed, run the commands below with the reported versions on PATH.

```sh
bash bench/build.sh linux
rattlex-anything benchmark -- python3 bench/run.py --cpu 3 --rounds 30 \
    --rattlex-version v0.0.4 --output .build/report.json --markdown .build/report.md
```

Select an allowed logical CPU with `--cpu`. The CLI returns a failing status
when the speed goal is missed. The JSON and Markdown still report the results.
Use `bash bench/build.sh` on macOS for a development run. The experimental
Apple Silicon backend also receives `-O3`. Its results cannot
substitute for the Linux result.

## Work per measurement

Each cell transfers 4 MiB in blocks of 16, 256, 4096 or 65536 bytes.
The [shared workload](../bench/src/main.rt) is compiled with Rattlex O3.
The [build script](../bench/build.sh) derives the Rust program by replacing
only the stream type and API calls, using optimized rustc with native CPU
features. Inspect `.build/rust.rs` after building. The comparison uses
`Cursor<Vec<u8>>` and the default allocator for each implementation.

| Workload | Operation |
|---|---|
| read | Sequential read into a preallocated destination |
| grow | Append to an empty stream, including allocation and growth |
| reserve | Append to a stream with 4 MiB reserved before timing |
| random | Seek and overwrite each block of an existing stream in permuted order |
| mixed | Seek before every block, alternating writes and reads into distinct output slices |

The permutation uses the odd multiplier 2654435761 modulo the power-of-two
block count. Each block is visited once. Initial bytes follow `i % 251`.
Each write uses the same source block with bytes `(i + 7) % 251`.
This measures a hot source, including cache reuse. Preallocation does not
guarantee resident pages. Page faults, allocator behavior and internal copies
during the timed operations contribute to these numbers.

Both native timers use a monotonic clock around the operation loop. The loop
checks each transfer count. Black boxes bracket the stream and read destination.
Validation after timing checks every stream and destination byte and the final
cursor against the expected state. A second check compares digests across
implementations and rounds. Program startup, input generation, initial allocation
outside the loop, snapshots for validation and process communication are excluded.

[CPython](../bench/python.py) includes interpreter and method dispatch time,
using prebuilt memoryview slices and mutable initial data. It has no equivalent
reserve method. It runs separately after native measurements. Its results
do not contribute to the Rust comparison.

## Acceptance rule

[The driver](../bench/run.py) pins processes to one logical CPU. After one
warmup per engine, 30 pairs alternate execution order in fresh processes.
Each process runs all 20 cells in the same fixed order. Within a cell take
the median of paired Rust time divided by Rattlex time. Give all cells equal
weight in the geometric mean. Resample complete pairs with replacement
10,000 times using seed 1308 to obtain the percentile 95% interval.

Both the estimate and the lower limit must exceed 1. Report all cells,
including slower ones. The interval describes variation within this run.
It cannot account for systematic differences between machines or runtimes.

## Allocator sensitivity

After the primary comparison, rerun the same Linux binaries with glibc
allocation thresholds set in the environment. The Rust executable links
glibc dynamically and the Rattlex executable is statically linked.
This separate experiment follows a 12-pair exploratory run. It does not
change the original acceptance rule. Both Linux reports include binary
hashes and all per-round timings.

```sh
MALLOC_MMAP_THRESHOLD_=16777216 MALLOC_TRIM_THRESHOLD_=33554432 \
    python3 bench/run.py --cpu 3 --rounds 30 --no-python --rattlex-version v0.0.4 \
    --output .build/control.json --markdown .build/control.md
```

Changing these thresholds can alter page reuse between cells. The comparison
does not isolate the cost of individual instructions. Read the
[default Linux](results.md), [allocator control](control.md) and
[macOS](mac.md) results separately.
