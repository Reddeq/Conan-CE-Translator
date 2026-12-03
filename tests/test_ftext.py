import struct
import unittest
from ce_translator.ftext import scan_bytes, read_fstring

KEY = b"0123456789ABCDEF0123456789ABCDEF"
def fs(data):
    return struct.pack("<i", len(data)+1) + data + b"\0"

class FTextTests(unittest.TestCase):
    def test_serialized(self):
        data = bytes(4) + fs(KEY) + fs(b"Open\r\nDoor")
        rows = list(scan_bytes(data, "x.uexp"))
        self.assertEqual([(r.namespace, r.source) for r in rows], [("", "Open\r\nDoor")])

    def test_named_key(self):
        data = bytes(4) + fs(b"DT_Items_123_Name") + fs(b"Magic sword")
        self.assertEqual(list(scan_bytes(data, "x.uexp"))[0].key, "DT_Items_123_Name")

    def test_blueprint(self):
        data = b"\x29\x01\x1fOpen {Name}\0\x1f"+KEY+b"\0\x1fMenu\0"
        self.assertEqual(list(scan_bytes(data, "x.uexp"))[0].namespace, "Menu")

    def test_utf16(self):
        text = "Меч"
        self.assertEqual(read_fstring(struct.pack("<i", -4)+text.encode("utf-16-le")+b"\0\0", 0)[0], text)

    def test_truncation(self):
        self.assertEqual(list(scan_bytes(bytes(4)+fs(KEY)+b"\xff", "x.uexp")), [])
