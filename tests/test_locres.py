import csv
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch
from ce_translator.locres import locres, locmeta, source_hash, fstring, compile_csv, check_hashes, RES_MAGIC, META_MAGIC

class NativeTests(unittest.TestCase):
    def test_source_crc(self):
        self.assertEqual(source_hash("A"), zlib.crc32(b"A\0\0\0"))
        self.assertEqual(source_hash("😀"), zlib.crc32(b"\x3d\xd8\0\0\x00\xde\0\0"))
        self.assertNotEqual(source_hash("a\r\nb"),source_hash("a\nb"))

    def test_fstring(self):
        self.assertEqual(fstring(""), b"\x01\0\0\0\0")
        self.assertEqual(fstring("М"), b"\xfe\xff\xff\xff\x1c\x04\0\0")

    def test_compact_layout(self):
        data = locres({("", "Key"):("Open", "Открыть")},1)
        self.assertEqual(data[:17],RES_MAGIC+b"\x01")
        offset = struct.unpack_from("<q",data,17)[0]
        self.assertEqual(data[25:offset], struct.pack("<I",1)+fstring("")+struct.pack("<I",1)+fstring("Key")+struct.pack("<II",source_hash("Open"),0))
        self.assertEqual(data[offset:],struct.pack("<I",1)+fstring("Открыть"))

    def test_meta(self):
        self.assertEqual(locmeta(),META_MAGIC+b"\x02"+fstring("en")+fstring("en/Game.locres")+struct.pack("<I",2)+fstring("en")+fstring("ru")+bytes(4))

    def test_v3_shared_translation(self):
        entries = {("","A"):("A","X"),("","B"):("B","X")}
        with patch("ce_translator.locres.key_hash",side_effect=lambda s: len(s)):
            data=locres(entries,3)
            offset,count=struct.unpack_from("<qI",data,17)
            self.assertEqual(count,2)
            self.assertEqual(data[offset:],struct.pack("<I",1)+fstring("X")+struct.pack("<I",2))
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/"test.locres"
                p.write_bytes(data)
                self.assertEqual(check_hashes(p),0)

    def test_demo_compilation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=root/"sample.csv"
            with p.open("w",encoding="utf-8",newline="") as stream:
                w=csv.writer(stream)
                w.writerow(["mod_id","namespace","key","source","translation"])
                w.writerow(["3723450478","","K","Sorcerer's Grimoire",""])
                w.writerow(["3723450478","Other","K","Sorcerer's Grimoire",""])
            out=root/"Game"
            compile_csv([p],out,version=1,demo=True)
            self.assertTrue((out/"ru/Game.locres").is_file())
            self.assertTrue((out/"en/Game.locres").is_file())
            self.assertTrue((out/"Game.locmeta").is_file())
