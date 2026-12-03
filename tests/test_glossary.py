import json
import struct
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ce_translator.locres import locres
from ce_translator.glossary import read_locres, match_resources, pair_entries, build_index, extract_glossary

class GlossaryTests(unittest.TestCase):
    def test_v1_roundtrip(self):
        entries={("UI","Key"):("Open","Открыть"),("","K"):("Line\r\nTwo","Строка\r\nДва")}
        data=locres(entries,1)
        self.assertEqual({k:v[1] for k,v in read_locres(data).items()},{k:v[1] for k,v in entries.items()})

    def test_v3_shared_strings(self):
        entries={("","A"):("A","X"),("UI","B"):("B","X")}
        with patch("ce_translator.locres.key_hash",return_value=0):
            data=locres(entries,3)
        self.assertEqual({k:v[1] for k,v in read_locres(data).items()},{k:"X" for k in entries})

    def test_invalid_resources(self):
        data=locres({("","K"):("Open","Open")},1)
        with self.assertRaises(ValueError):
            read_locres(data[:-1])
        with self.assertRaises(ValueError):
            read_locres(data[:16]+b"\x07"+data[17:])

    def test_pair_crc(self):
        en=read_locres(locres({("","A"):("Open","Open"),("","B"):("Old","Old"),("","C"):("Native","Not native")},1))
        ru=read_locres(locres({("","A"):("Open","Открыть"),("","B"):("New","Новый"),("","C"):("Native","Текст")},1))
        rows, stats=pair_entries("UI",en,ru)
        self.assertEqual([r["translation"] for r in rows],["Открыть"])
        self.assertEqual(stats["source_crc_mismatch"],1)
        self.assertEqual(stats["english_crc_mismatch"],1)

    def test_index_ambiguity(self):
        rows=[dict(source="Open",translation="Открыть"),dict(source="Open",translation="Открыто"),dict(source="Close",translation="Закрыть")]
        self.assertEqual([r["ambiguous"] for r in build_index(rows)],[0,1,1])

    def test_extract_from_pak(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            pak, repak=root/"game.pak",root/"repak.exe"
            pak.touch(); repak.touch()
            prefix="ConanSandbox/Content/Localization/UI"
            paths=[f"{prefix}/en/UI.locres",f"{prefix}/ru/UI.locres","Other/ru/UI.locres"]
            class Result:
                def __init__(self, stdout):
                    self.stdout=stdout
            def fake_run(cmd,**kwargs):
                if cmd[1]=="list":
                    return Result(("\n".join(paths)+"\n").encode())
                text="Open" if "/en/" in cmd[-1] else "Открыть"
                return Result(locres({("","K"):("Open",text)},1))
            self.assertEqual(len(match_resources(paths)),1)
            with patch("ce_translator.glossary.subprocess.run",side_effect=fake_run):
                self.assertEqual(extract_glossary(pak,root/"out",repak),0)
            report=json.loads((root/"out/report.json").read_text())
            self.assertEqual(report["matched_entries"],1)
            self.assertTrue(report["complete"])
