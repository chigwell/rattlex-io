"""CPython BytesIO scenario times, including the interpreter and method calls.

The source, offsets, destination slices and mutable stream storage are prepared
before timing. BytesIO gets a bytearray to avoid a deferred copy of immutable
initial bytes during the first timed overwrite. CPython exposes no equivalent
of Vec's capacity reservation. The separate grow workload includes allocation.
These numbers give context and are excluded from the native Rust comparison.
"""

import io
from time import monotonic_ns

TOTAL = 4 * 1024 * 1024
BLOCKS = (16, 256, 4096, 65536)
WORKLOADS = ("read", "grow", "random", "mixed")


def measure(workload, block, initial):
    count = TOTAL // block
    stream = io.BytesIO() if workload == "grow" else io.BytesIO(initial)
    src = bytes((i + 7) % 251 for i in range(block))
    dest = bytearray(TOTAL)
    view = memoryview(dest)
    offsets = [(i * 2654435761 % count) * block for i in range(count)]
    if workload in ("read", "mixed"):
        chunks = [view[i : i + block] for i in range(0, TOTAL, block)]

    if workload == "read":
        start = monotonic_ns()
        for chunk in chunks:
            stream.readinto(chunk)
    elif workload == "grow":
        start = monotonic_ns()
        for _ in range(count):
            stream.write(src)
    elif workload == "random":
        start = monotonic_ns()
        for offset in offsets:
            stream.seek(offset)
            stream.write(src)
    elif workload == "mixed":
        start = monotonic_ns()
        for i, offset in enumerate(offsets):
            stream.seek(offset)
            if i % 2 == 0:
                stream.write(src)
            else:
                stream.readinto(chunks[i])
    else:
        raise ValueError(workload)
    elapsed = monotonic_ns() - start

    # The odd multiplier permutes a power-of-two block count. Every block
    # is visited exactly once, so each mixed read sees the initial bytes.
    expected_dest = bytearray(TOTAL)
    if workload == "read":
        expected_data = initial
        expected_dest = initial
    elif workload == "mixed":
        expected_data = initial.copy()
        for i in range(0, count, 2):
            first, second = offsets[i], offsets[i + 1]
            expected_data[first : first + block] = src
            p = (i + 1) * block
            expected_dest[p : p + block] = initial[second : second + block]
    else:
        expected_data = src * count
    expected_pos = offsets[-1] + block if workload in ("random", "mixed") else TOTAL
    data, pos = stream.getvalue(), stream.tell()
    if data != expected_data or dest != expected_dest or pos != expected_pos:
        raise AssertionError((workload, block, "unexpected stream, destination or cursor"))
    return elapsed, sum(data) + 3 * sum(dest) + pos


def main():
    initial = bytearray(i % 251 for i in range(TOTAL))
    for block in BLOCKS:
        for workload in WORKLOADS:
            print(workload, block, *measure(workload, block, initial))


if __name__ == "__main__":
    main()
