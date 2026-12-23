"""Protocol checks independent of compiling Rattlex."""
import io
import unittest

from adapter import Reference, SIGNATURES, decode, parse_native, wire
from cases import records


class AdapterTests(unittest.TestCase):
    def test_coverage(self):
        operations = {row["op"] for row in records("train")}
        public = {name for name in dir(io.BytesIO) if not name.startswith("_")}
        self.assertFalse(public - operations)
        self.assertEqual(set(SIGNATURES), operations)

    def test_state_and_error_encoding(self):
        model = Reference()
        model.step("new", [b"ab"])
        self.assertEqual(model.step("readinto", [b"???"]),
                         parse_native("Ok(2)|Ok(2)|Ok([97, 98])|false|[97, 98, 63]"))
        model.step("getbuffer", [])
        self.assertEqual(model.step("close", []),
                         parse_native("Err(BufferError)|Ok(2)|Ok([97, 98])|false|[]"))
        model.step("release", [1])
        self.assertEqual(model.step("close", []),
                         parse_native("Ok(())|Err(ValueError)|Err(ValueError)|true|[]"))

    def test_binary_arguments(self):
        event = {"op": "writelines", "args": ["00ff", "", "0a"]}
        self.assertEqual(wire(*decode(event)), "writelines 2 0 255 0 1 10\n")

    def test_bad_protocol_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_native("panic")
        with self.assertRaises(ValueError):
            decode({"op": "seek", "args": [1 << 63, 1]})
        with self.assertRaises(ValueError):
            decode({"op": "read", "args": [True]})
        with self.assertRaises(KeyError):
            decode({"op": "__dict__", "args": []})


if __name__ == "__main__":
    unittest.main()
