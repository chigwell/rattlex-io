# What is checked

The [kernel target](../verify/BUILD.bazel) uses the same
[kernel source](../src/kernel.rt) as the library via a relative symbolic link.
The library additionally contains the [storage helpers](../src/storage.rt).
These are contracts on the functions used by the implementation.

| Function | Claim |
|---|---|
| read_count | Count is the smaller of available bytes and destination capacity. A positive count ends in bounds even though the initial position may be past EOF. |
| copy_out | The destination starts with the selected source range and retains its untouched suffix. |
| end | Cursor addition saturates at the machine limit. The public write checks the signed stream limit first. |
| relative | Backward seeks stop at zero. A forward seek beyond the supplied limit returns no position. |
| overwrite | An in-bounds replacement keeps the prefix and suffix. An out-of-bounds request leaves the slice unchanged. |
| shrink and shorten | Length is capped at the old size and truncation preserves the corresponding prefix. |
| pad | Resizing to the requested position preserves the prefix and fills any gap with zero bytes. |
| append | Success appends the supplied bytes. Failure preserves the original contents. |

Use `rattlex-anything prove -- bazel build //verify:io_kernel` for the core
and `rattlex-anything prove -- bazel build //:rattlex_io` for the library.
The proof target checks contracts via AnTT. Rust-dialect wrapper methods
lack a complete functional model. Replay tests cover composition, CPython
errors, stream lifecycle, iteration and view behavior. Neither these checks
nor the proof of the individual helpers establishes equivalence to CPython
for every input. See the [Rattlex threat model](https://github.com/chigwell/rattlex/blob/v0.0.4/rattlex/docs/THREAT_MODEL.md).
