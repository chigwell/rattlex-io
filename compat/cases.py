"""Emit deterministic BytesIO calls. Each case starts with a fresh stream."""
import argparse
import json
import random


def examples():
    yield "exports", [
        ("new", b"abc"), ("save",), ("getbuffer",), ("getbuffer",),
        ("view_set", 1, 1, 88), ("view", 2), ("snapshot",), ("getvalue",),
        ("seek", 0, 0), ("readinto", b"????"), ("view_get", 1, -1),
        ("view_set", 2, -1, 255), ("view_get", 2, 3), ("view_set", 1, -4, 0),
        ("view_set", 2, 3, 0), ("seek", 0, 0), ("write", b"x"),
        ("write", b""), ("writelines", b"Y"), ("writelines",),
        ("truncate", 3), ("truncate", 1), ("close",), ("release", 1),
        ("view", 1), ("release", 1), ("view_set", 1, 0, 1), ("close",),
        ("view", 2), ("release", 2), ("write", b"z"), ("truncate", 2),
        ("getbuffer",), ("view", 3), ("release", 3), ("close",),
        ("snapshot",),
    ]
    yield "empty", [
        ("new", b""), ("read", -1), ("readinto", b""), ("read1", 0),
        ("getbuffer",), ("view", 1), ("view_get", 1, 0), ("release", 1),
        ("seek", 5, 0), ("write", b""), ("getvalue",), ("tell",),
        ("truncate",), ("write", b"\0\xff"), ("seek", -2, 2),
        ("readinto1", b"####"), ("seek", 0, 0), ("read", -3),
    ]
    yield "seek", [
        ("new", b"abcdef"), ("seek", -1, 0), ("seek", 5, 3),
        ("seek", 5, -1), ("seek", -99, 1), ("seek", -99, 2),
        ("seek", 3, 0), ("truncate", 1), ("read", 5), ("truncate", 7),
        ("truncate", -1), ("seek", 2, 2), ("write", b"x"), ("seek", 0, 0),
        ("readinto1", b"??"), ("readinto", b"??????"), ("tell",),
        ("seek", 2**63 - 1, 0), ("seek", 1, 1), ("seek", -(2**63), 1),
        ("seek", 2**63 - 1, 2), ("seek", 0, 2), ("read", -1),
    ]
    yield "lines", [
        ("new", b"\nA\r\nBC\0\n\xff"), ("readline", 0), ("readline", 1),
        ("readline", 2), ("readline", -3), ("readlines", 0), ("next_line",),
        ("seek", 0, 0), ("readlines", 1), ("readlines", 2), ("readlines", -1),
        ("seek", 0, 0), ("next_line",), ("next_line",), ("next_line",),
        ("next_line",), ("next_line",), ("truncate", 0), ("seek", 0, 0),
        ("writelines", b"one", b"", b"two\n", b"\x80\x81"), ("seek", 0, 0),
        ("read1", -2), ("readline", -1),
    ]
    yield "lifetime", [
        ("new", b"hello"), ("enter",), ("closed",), ("flush",), ("readable",),
        ("writable",), ("seekable",), ("isatty",), ("fileno",), ("detach",),
        ("getbuffer",), ("exit",), ("release", 1), ("exit",), ("close",),
        ("closed",), ("enter",), ("flush",), ("fileno",), ("detach",),
        ("readable",), ("writable",), ("seekable",), ("isatty",), ("tell",),
        ("seek", -2, 0), ("truncate",), ("write", b""), ("read", 0),
        ("read1", 1), ("readinto", b"abc"), ("readinto1", b""),
        ("writelines",), ("readline", -1), ("readlines", -1), ("next_line",),
        ("getvalue",), ("getbuffer",), ("exit",),
    ]


def random_cases(seed, count, steps):
    rng = random.Random(seed)
    for case in range(count):
        calls = [("new", rng.randbytes(rng.randrange(48)))]
        handles = 0
        for _ in range(steps):
            op = rng.choice([
                "read", "read1", "readinto", "readinto1", "write", "write",
                "seek", "seek", "truncate", "getvalue", "getbuffer", "release",
                "view", "view_set", "view_get", "save", "snapshot", "readline",
                "readlines", "writelines", "next_line", "tell",
            ])
            if op in ("view", "view_set", "view_get", "release") and not handles:
                op = "getbuffer"
            args = ()
            if op == "getbuffer":
                handles += 1
            elif op in ("view", "view_set", "view_get", "release"):
                args = (rng.randint(1, handles),)
                if op in ("view_set", "view_get"):
                    args += (rng.randint(-8, 32),)
                if op == "view_set":
                    args += (rng.randrange(256),)
            elif op in ("read", "read1", "readline", "readlines", "truncate"):
                args = (rng.choice([-3, -1, 0, 1, 2, 7, 32, 99]),)
            elif op in ("readinto", "readinto1", "write"):
                args = (rng.randbytes(rng.randrange(17)),)
            elif op == "seek":
                args = (rng.randint(-20, 40), rng.choice([0, 1, 2, 3]))
            elif op == "writelines":
                args = (b"abc", b"\n", rng.randbytes(3))
            calls.append((op, *args))
        calls.extend(("release", i) for i in range(1, handles + 1))
        calls.extend([("write", b"!"), ("close",)])
        yield f"random-{case}", calls


def records(split, count=64, steps=40):
    seed = {"train": 379, "heldout": 12539}[split]
    groups = list(examples()) if split == "train" else []
    groups.extend(random_cases(seed, count, steps))
    for name, calls in groups:
        for step, (op, *args) in enumerate(calls):
            yield {"split": split, "seed": seed, "case": name, "step": step,
                   "op": op, "args": [arg.hex() if isinstance(arg, bytes) else arg
                                      for arg in args]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["train", "heldout"], default="train")
    parser.add_argument("--count", type=int, default=64)
    parser.add_argument("--steps", type=int, default=40)
    opts = parser.parse_args()
    if opts.count < 1 or opts.steps < 1:
        parser.error("count and steps must be positive")
    for case in records(opts.split, opts.count, opts.steps):
        print(json.dumps(case, separators=(",", ":")))
