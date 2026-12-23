# Checking the BytesIO port

Run from the package root with a matching Rattlex compiler, CPython and
[rattlex-anything](https://github.com/chigwell/rattlex-anything) on your path.
Set `PYTHON` or `RATTLEX_ANYTHING` to select specific executables.

```sh
bash tools/native.sh compat/src/main.rt .build/compat
bash compat/check.sh .build/compat
```

The second command keeps the inputs and recordings under a fresh
`.build/compat-check.*` directory. Its JSON reports show the Python version,
step count and recording checksum. A mismatch includes the first divergent
step, the expected and actual observations, and the replay command. After
rebuilding a candidate, reuse the original recording to check the fix.

```sh
rattlex-anything compare "$TRACE" -- python3 compat/adapter.py candidate .build/compat
```

## What a replay checks

`compat/cases.py` generates ordered JSONL. Each row contains a split, seed,
case, zero-based step, operation and arguments. Byte strings use hex. A
`new` operation starts a fresh stream and resets view IDs and saved snapshots.
Replay from the start to preserve the state leading up to each call.

The reference adapter executes CPython's [io.BytesIO](https://docs.python.org/3/library/io.html#io.BytesIO).
The candidate adapter forwards only the calls as decimal arguments and
length-prefixed bytes to a single native process. The Rattlex driver calls
the package directly. Its output contains these observations after every
successful or failed call.

- Return value or exception category
- `tell()` and `getvalue()`, including any exceptions
- Closed flag
- All bytes of the caller's destination for `readinto` and `readinto1`,
  including untouched bytes

The reference and candidate never exchange buffer contents between steps.
The driver reads trusted synthetic test cases. It is not a network service or a
benchmark. Copying each observed buffer is intentionally outside the timed suite.

## Native equivalents

The table covers every public method and attribute of CPython 3.12.3
`io.BytesIO`, along with iteration and context management. Names without
an explicit mapping are unchanged.

| Python | Rattlex | Checks |
|---|---|---|
| `BytesIO(initial_bytes)` | `BytesIO::from_bytes` | Empty and binary initial values, position zero |
| `read`, `read1` | Explicit signed size, negative for all remaining bytes | EOF, partial reads, zero length |
| `readinto`, `readinto1` | Mutable byte slice | Short destination and untouched suffix |
| `write` | Byte slice | Overwrite, append, holes, empty write beyond EOF |
| `seek`, `tell` | Signed 64-bit offset and signed 32-bit origin | All three origins, clipping negative relative positions, invalid origins and overflow |
| `truncate` | Optional signed size | Cursor beyond EOF, smaller or larger size, negative size |
| `readline`, `readlines` | Explicit signed limit or hint | Partial lines, empty lines, CRLF, missing final delimiter |
| `writelines` | Slice of byte vectors | Empty sequence, binary data, active exports |
| `iter`, `next` | `next_line` | EOF becomes `Ok(None)`, errors remain distinct |
| `getvalue` | Owned vector | Saved snapshot survives mutations and close |
| `getbuffer` | Stream-local handle, `view`, `view_get`, `view_set`, `release` | Simultaneous views, mutation visibility, negative indices, release twice, stale views, blocked writes, truncation and close |
| `closed`, `close`, `flush` | `closed()`, `close()`, `flush()` | Repeated close, queries and calls after close |
| `readable`, `writable`, `seekable`, `isatty` | Boolean results | Open and closed streams |
| `detach`, `fileno` | Typed errors | UnsupportedOperation on open and closed streams |
| `with` | `enter`, `exit` | Exit with and without an exported view |

## Coverage and limits

The default development split includes five hand-written sequences and 64
random sequences (seed 379). A separate split uses 64 random sequences (seed
12539). The latter is reproducible and public. It is separate from the fixed
examples, not confidential. CPython 3.12.3 generates 3,064 and 2,924 steps,
respectively. Use `python3 compat/cases.py --help` to generate longer runs.

Native arguments are typed. These comparisons cover values representable by
the package, not Python's dynamic argument dispatch, arbitrary iterables,
pickle, subclass hooks, or the full Python memoryview API. A handle requires
its owning stream and explicit release. Tests compare exception categories,
not message text. They do not force allocator exhaustion. A successful replay
establishes agreement on the recorded inputs. AnTT checks on the library
are separate.
