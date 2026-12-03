import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ce_translator.batch import catalog, workshop_ids, run_batch
from ce_translator.ftext import Entry

def row(mod, key, src, ns=""):
    return {"mod_id":mod,"namespace":ns,"key":key,"source":src,"asset":"a","method":"serialized","offset":0,"translation":""}

class BatchTests(unittest.TestCase):
    def test_exact_identity(self):
        rows = [row("1","A","Open"), row("1","A","Open"), row("1","B","Open"), row("2","A","Open","UI")]
        ready, conflicts, technical = catalog(rows)
        self.assertEqual(len(ready),3)
        self.assertFalse(conflicts or technical)

    def test_cross_mod_conflict(self):
        ready, blocked, technical = catalog([row("1","A","Open"), row("2","A","Close"),row("1","B","/Game/X.Y")])
        self.assertFalse(ready)
        self.assertEqual(len(blocked),2)
        self.assertEqual(len(technical),1)

    def test_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=root/"profile.json"
            p.write_text(json.dumps({"workshop_ids":["2","1","2"]}))
            self.assertEqual(workshop_ids(root,p),["2","1"])
            p.write_text(json.dumps({"workshop_ids":["../bad"]}))
            with self.assertRaises(ValueError):
                workshop_ids(root,p)

    def test_batch_missing_and_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            workshop=root/"workshop"
            (workshop/"1").mkdir(parents=True)
            (workshop/"1"/"sample.pak").touch()
            profile=root/"profile.json"
            profile.write_text(json.dumps({"workshop_ids":["1","2"]}))
            repak,retoc=root/"repak.exe",root/"retoc.exe"
            repak.touch(); retoc.touch()
            out=root/"result"
            def extract(pak,dst,*args):
                dst.mkdir()
            entries=[Entry("a","", "Key","Open","serialized",0)]
            with patch("ce_translator.batch.extract_mod",side_effect=extract), patch("ce_translator.batch.scan_folder",return_value=entries):
                rc=run_batch(workshop,out,profile,repak,retoc)
            self.assertEqual(rc,1)
            report=json.loads((out/"report.json").read_text())
            self.assertFalse(report["complete"])
            self.assertEqual([m["status"] for m in report["mods"]],["ok","missing"])
            with (out/"catalog.csv").open(encoding="utf-8-sig",newline="") as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),1)
            self.assertFalse(list(out.glob("ce-batch-*")))
            with self.assertRaises(ValueError):
                run_batch(workshop,out,profile,repak,retoc)

    def test_partial_mod_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            workshop=root/"workshop"
            (workshop/"1").mkdir(parents=True)
            for name in ("a.pak","b.pak"):
                (workshop/"1"/name).touch()
            repak,retoc=root/"repak.exe",root/"retoc.exe"
            repak.touch(); retoc.touch()
            def extract(pak,dst,*args):
                if pak.name=="b.pak":
                    raise ValueError("bad archive")
                dst.mkdir()
            with patch("ce_translator.batch.extract_mod",side_effect=extract), patch("ce_translator.batch.scan_folder",return_value=[Entry("a","","K","Open","serialized",0)]):
                self.assertEqual(run_batch(workshop,root/"out",repak=repak,retoc=retoc),1)
            report=json.loads((root/"out"/"report.json").read_text())
            self.assertEqual(report["review_rows"],0)
            self.assertEqual(report["raw_candidates"],1)
