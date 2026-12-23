"""JSONL adapter for CPython BytesIO and the native Rattlex compat driver."""
import argparse
import io
import json
import subprocess
import sys


SIGNATURES = {
    "new": "b", "write": "b", "read": "i", "read1": "i", "readinto": "b",
    "readinto1": "b", "seek": "ii", "tell": "", "truncate": "?", "getvalue": "",
    "getbuffer": "", "view": "i", "view_get": "ii", "view_set": "iii",
    "release": "i", "readline": "i", "readlines": "i", "writelines": "*",
    "next_line": "", "enter": "", "exit": "", "fileno": "", "detach": "",
    "close": "", "closed": "", "readable": "", "writable": "", "seekable": "",
    "isatty": "", "flush": "", "save": "", "snapshot": "",
}


def decode(event):
    op, args = event["op"], event["args"]
    sig = SIGNATURES[op]
    if sig == "*":
        sig = "b" * len(args)
    elif sig == "?":
        sig = "i" if args else ""
    if len(sig) != len(args):
        raise ValueError(f"wrong arity for {op}")
    decoded = []
    for kind, arg in zip(sig, args):
        if kind == "i":
            if type(arg) is not int or not -(2**63) <= arg < 2**63:
                raise ValueError("expected signed 64-bit integer")
            decoded.append(arg)
        else:
            decoded.append(bytes.fromhex(arg))
    if op == "seek" and not -(2**31) <= args[1] < 2**31:
        raise ValueError("expected signed 32-bit whence")
    if op == "view_set" and not 0 <= args[2] < 256:
        raise ValueError("expected a byte")
    return op, decoded


def normalize(value):
    if isinstance(value, bytes):
        return list(value)
    if isinstance(value, list):
        return [normalize(item) for item in value]
    return value


def observe(call):
    try:
        return {"ok": normalize(call())}
    except (ValueError, BufferError, IndexError, OverflowError, MemoryError,
            io.UnsupportedOperation) as error:
        return {"error": type(error).__name__}


class Reference:
    def __init__(self):
        self.stream = io.BytesIO()
        self.views = {}
        self.snapshot = b""

    def invoke(self, op, args):
        stream = self.stream
        if op == "new":
            self.views.clear()
            self.stream = io.BytesIO(*args)
            self.snapshot = b""
        elif op == "save":
            self.snapshot = stream.getvalue()
        elif op == "snapshot":
            return self.snapshot
        elif op == "getbuffer":
            handle = len(self.views) + 1
            self.views[handle] = stream.getbuffer()
            return handle
        elif op == "view":
            return self.views[args[0]].tobytes()
        elif op == "view_get":
            return self.views[args[0]][args[1]]
        elif op == "view_set":
            self.views[args[0]][args[1]] = args[2]
        elif op == "release":
            self.views[args[0]].release()
        elif op == "next_line":
            return next(stream, None)
        elif op == "enter":
            stream.__enter__()
        elif op == "exit":
            stream.__exit__(None, None, None)
        elif op == "closed":
            return stream.closed
        elif op == "writelines":
            return stream.writelines(args)
        else:
            return getattr(stream, op)(*args)

    def step(self, op, args):
        dest = bytearray()
        if op in ("readinto", "readinto1"):
            dest = bytearray(args[0])
            args = [dest]
        result = observe(lambda: self.invoke(op, args))
        return {"return": result, "position": observe(self.stream.tell),
                "contents": observe(self.stream.getvalue), "closed": self.stream.closed,
                "destination": list(dest)}


def wire(op, args):
    fields = [op]
    for arg in args:
        if isinstance(arg, bytes):
            fields.append(str(len(arg)))
            fields.extend(map(str, arg))
        else:
            fields.append(str(arg))
    return " ".join(fields) + "\n"


def parse_result(text):
    if text.startswith("Err(") and text.endswith(")"):
        return {"error": text[4:-1]}
    if not text.startswith("Ok(") or not text.endswith(")"):
        raise ValueError(f"unexpected result {text!r}")
    value = text[3:-1]
    if value in ("()", "None"):
        return {"ok": None}
    if value.startswith("Some(") and value.endswith(")"):
        value = value[5:-1]
    return {"ok": json.loads(value)}


def parse_native(line):
    result, pos, contents, closed, dest = line.split("|")
    return {"return": parse_result(result), "position": parse_result(pos),
            "contents": parse_result(contents), "closed": json.loads(closed),
            "destination": json.loads(dest)}


def replay(binary, calls):
    payload = "".join(wire(op, args) for op, args in calls)
    completed = subprocess.run([binary], input=payload, stdout=subprocess.PIPE,
                               text=True, check=True, timeout=120)
    lines = completed.stdout.splitlines()
    if len(lines) != len(calls):
        raise ValueError(f"native driver returned {len(lines)} lines for {len(calls)} calls")
    return map(parse_native, lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", choices=["reference", "candidate"])
    parser.add_argument("binary", nargs="?")
    opts = parser.parse_args()
    if (opts.backend == "candidate") != bool(opts.binary):
        parser.error("only candidate requires a path to the native driver")
    calls = [decode(json.loads(line)) for line in sys.stdin]
    if not calls or calls[0][0] != "new":
        parser.error("replay a sequence starting with new")
    if opts.binary:
        results = replay(opts.binary, calls)
    else:
        reference = Reference()
        results = (reference.step(op, args) for op, args in calls)
    for result in results:
        print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
