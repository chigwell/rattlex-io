# BytesIO in Rattlex

The native API models the public binary stream operations of [CPython 3.12 io.BytesIO](https://docs.python.org/3.12/library/io.html#io.BytesIO). It uses a growable vector and an independent cursor. This lets a seek go beyond the current end while an empty write still leaves the length unchanged.

```rattlex
#![dialect(Rust)]
use rattlex_io::BytesIO;

fn main() {
    let mut f = BytesIO::from_bytes(b"abc");
    let a = f.getbuffer().unwrap();
    let b = f.getbuffer().unwrap();
    f.view_set(a, 1, b'X').unwrap();
    assert_eq!(f.view(b).unwrap(), b"aXc");
    f.release(a).unwrap();
    f.release(b).unwrap();
    assert_eq!(f.read(-1).unwrap(), b"aXc".to_vec());
    f.close().unwrap();
}
```

## Call mapping

Methods return `Result<T, Error>` with the success value shown below, except for constructors, `closed()` and iterator construction. Byte offsets count from zero. Errors use `rattlex_io::Error` variants named after Python exception classes.

| Python | Rattlex | Result and effect |
| --- | --- | --- |
| `BytesIO()`, `BytesIO(data)` | `BytesIO::new()`, `BytesIO::from_bytes(&[u8])` | Open stream at position zero with empty data or a copy of the initial bytes. |
| `tell()` | `tell()` | Current position as `usize`. |
| `seek(offset, whence=0)` | `seek(i64, i32)` | Return the new position. Origin 0 uses an absolute position. Origins 1 and 2 add to the current position or length, clamping negative results to zero. |
| `truncate(size=None)` | `truncate(Option<i64>)` | Default to the position. Return the requested size, shortening the data if necessary. Never extend or move the cursor. |
| `read(size=-1)`, `read1(size=-1)` | `read(i64)`, `read1(i64)` | Return a `Vec<u8>` of at most the requested size. Negative sizes read to EOF. Advance by the number of bytes read. |
| `readinto(b)`, `readinto1(b)` | `readinto(&mut [u8])`, `readinto1(&mut [u8])` | Return and advance by the number of bytes copied. Leave the rest of the destination unchanged. |
| `write(b)` | `write(&[u8])` | Return and advance by the input length. Overwrite existing bytes. For a nonempty write beyond EOF, fill the gap with zeros. |
| `readline(size=-1)` | `readline(i64)` | Read through LF, including it, subject to the same size limit as read. |
| `readlines(hint=-1)` | `readlines(i64)` | Return a vector of lines. Stop at EOF or after reaching a positive hint in bytes, without splitting a line. |
| `writelines(lines)` | `writelines(&[Vec<u8>])` | Write each input in order without inserting separators. Earlier successful writes survive a later error. |
| `next(f)` | `next_line()` | Return `Some(line)`, or `None` at EOF. |
| `for line in f` | `for line in &mut f` or `f.lines()` | Yield `Result<Vec<u8>, Error>` from the current position. The iterator stops after EOF or its first error. |
| `getvalue()` | `getvalue()` | Return an independent `Vec<u8>` snapshot of all data. Preserve the cursor. |
| `getbuffer()` | `getbuffer()` | Register a writable view and return its stream-local `usize` handle. See below. |
| `readable()`, `writable()`, `seekable()` | Same methods | Return true on an open stream. |
| `isatty()`, `flush()` | Same methods | Return false or unit, respectively, while open. |
| `fileno()`, `detach()` | Same methods | Always return `UnsupportedOperation`, including after close. |
| `closed`, `close()` | `closed()`, `close()` | Query a plain boolean or release storage and close the stream. Closing twice succeeds. |
| `with f` | `enter()` and `exit()` | Explicit open check and close. The native caller controls when to call exit. |

`BytesIO::with_capacity(n)` preallocates space for an empty stream. The reservation has no effect on length or cursor position.

## Views and errors

Use the issuing stream for every handle. `view(id)` and `view_mut(id)` lend a slice directly from the backing vector. The borrow ends before the next conflicting operation. Several handles can coexist without creating overlapping mutable references. `view_get(id, index)` and `view_set(id, index, byte)` accept signed indices relative to the end when negative. An invalid index returns `IndexError`. Changes are visible through every active view and the stream without moving the cursor.

Call `release(id)` explicitly for each handle. A second release succeeds. A released handle or unknown identifier cannot access bytes and returns `ValueError`. Identifiers are local to a single stream and may have the same numeric value in different streams. Handles do not keep the stream alive.

Any active view causes `write`, including an empty write, `truncate`, and `close` to return `BufferError`. An empty sequence passed to `writelines` performs no writes. Reads, snapshots and seeks remain available.

Closed streams return `ValueError` for operations that require an open stream. An invalid seek origin, a negative absolute position or a negative truncation size also returns `ValueError`. A relative seek or a write past the signed 64-bit maximum returns `OverflowError` and leaves the cursor unchanged. Fallible allocations report `MemoryError`. As with other Rattlex programs, exhausting memory during an infallible allocation can abort execution.

## Compatibility boundary

The target is the observable stream behavior for typed, representable inputs. Use `-1` for an omitted or unbounded read and `None` for default truncation. Positions and sizes use 64-bit machine words. Native slices cannot alias a conflicting mutable borrow. Python object protocols such as pickling, dynamic coercion, arbitrary attributes, garbage collection of memoryviews and Python exception text have no direct native equivalent. A snapshot always owns its bytes, even when CPython could reuse existing storage.

See [native tests](../tests/src/main.rt) and the [differential scenarios](../compat/cases.py). The separate proof target covers the specified kernel functions. Comparison against CPython checks concrete sequences and does not establish equivalence for all possible inputs.
