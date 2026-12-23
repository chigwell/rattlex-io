# rattlex-io

A native in-memory byte stream for [Rattlex](https://github.com/chigwell/rattlex).
The first package implements the binary stream operations of CPython 3.12
`io.BytesIO`. It has no Python dependency at runtime.

```rattlex
#![dialect(Rust)]
use rattlex_io::BytesIO;

fn main() {
    let mut f = BytesIO::from_bytes(b"abc");
    f.seek(1, 0).unwrap();
    f.write(b"X").unwrap();
    assert_eq!(f.getvalue().unwrap().as_slice(), b"aXc");
}
```

Use [the API guide](docs/API.md) for reads, lines, views and error handling.
A view is a stream-local handle which you must release explicitly. The
typed interface covers representable inputs. Python object protocols,
dynamic argument conversion and automatic view lifetimes are outside it.

## Speed depends on the allocator

On the Linux VPS with its default settings, rattlex_io 0.1.0 passed the
predefined speed criterion against Rust's `Cursor<Vec<u8>>`. **Rust won
when we changed glibc allocation thresholds on the same host.** Rust also
won all 20 cells on the Apple Silicon Mac.

Each row compares implementations on one machine over 30 alternating
pairs. Ratios above 1 favor Rattlex. The score gives equal weight to the
20 combinations of workload and block size. The intervals resample whole
rounds. See the [method and reproduction commands](docs/measurement.md).

| Machine and settings | Rust time / Rattlex time | 95% interval | Raw times |
|---|---:|---:|---|
| [Linux x86-64, defaults](docs/results.md) | 1.870× | 1.801–1.938 | [JSON](docs/results.json) |
| [Same Linux binaries, glibc thresholds changed](docs/control.md) | 0.874× | 0.852–0.899 | [JSON](docs/control.json) |
| [macOS ARM64, unpinned](docs/mac.md) | 0.394× | 0.390–0.397 | [JSON](docs/mac.json) |

The largest gains on the default VPS came from appending blocks of 256
bytes or more. For mixed 16-byte transfers, Rust's median elapsed time
was slightly shorter (13.72 vs 13.76 ms). The median of paired ratios,
used for the score, was 1.03 for that cell. Some individual rounds
favored each implementation.

Tests used Rattlex v0.0.4 and rustc 1.100.1 with optimization enabled.
The Linux and macOS tables also show CPython 3.12.3 with interpreter
overhead. On default Linux the geometric mean of CPython median time
divided by Rattlex median time was 3.73× over 16 shared cells. The
Python timings are separate from the Rust score.

## Install

Install [Rattlex v0.0.4](https://github.com/chigwell/rattlex/releases/tag/v0.0.4)
with its matching sources. For a quick example, put this checkout beside
the installation directory named `rattlex`. On x86-64 Linux with AVX2 use
Bazel 9.3.1 and [rpack 0.2.0](https://github.com/chigwell/rpack/tree/v0.2.0).

```sh
bash tools/consumer.sh
```

The [example application](examples/consumer) is an independent module.
In an existing sibling project use `rpack add rattlex_io --path ../rattlex-io`,
then `rpack check`. Add `@rattlex_io//:rattlex_io` to your target's dependencies.

## Verify and measure

Install [rattlex-anything](https://github.com/chigwell/rattlex-anything)
at [21b71d2](https://github.com/chigwell/rattlex-anything/commit/21b71d2af353da192a59495578f4cf34e26d5436) on PATH. Use CPython 3.12 and the Rust toolchain to reproduce the checks.

```sh
bash tools/check.sh
bash tools/check.sh linux
bash bench/build.sh linux
rattlex-anything benchmark -- python3 bench/run.py --rattlex-version v0.0.4
```

The first command runs local smoke tests and differential replay. The Linux
command checks AnTT through Bazel, runs the test and compatibility binaries
and builds the separate consumer. Run benchmarks after the builds finish.

- [Compatibility scenarios and limits](docs/compatibility.md)
- [Contracts and scope](docs/proofs.md)
- [Benchmark method](docs/measurement.md)
- [All three benchmark runs](#speed-depends-on-the-allocator)

MIT licensed. The package uses the Rattlex standard library.
