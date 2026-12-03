import csv
import json
from pathlib import Path
import tempfile
import unittest
from ce_translator.batch import FIELDS, write_csv
from ce_translator.memory import sync_snapshot, import_csv, export_csv, status, database

def row(key="K", source="Open {Name}", mod="1", translation=""):
    return dict(mod_id=mod,asset="a",namespace="",key=key,source=source,method="serialized",offset=0,translation=translation)

class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.db=self.root/"tm.sqlite"
        self.i=0

    def snapshot(self, rows, complete=True):
        self.i+=1
        folder=self.root/f"batch{self.i}"
        folder.mkdir()
        write_csv(folder/"catalog.csv",rows)
        mods=[dict(mod_id=m,status="ok",review_rows=sum(r["mod_id"]==m for r in rows)) for m in sorted({r["mod_id"] for r in rows})]
        (folder/"report.json").write_text(json.dumps(dict(complete=complete,mods=mods,review_rows=len(rows))))
        return folder

    def translations(self,rows):
        self.i+=1
        p=self.root/f"tr{self.i}.csv"
        write_csv(p,rows)
        return p

    def rows(self):
        with database(self.db) as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM strings ORDER BY source,mod_id,key")]

    def test_exact_sync_preserves_translation(self):
        batch=self.snapshot([row()])
        sync_snapshot(self.db,batch)
        import_csv(self.db,self.translations([row(translation="Открыть {Name}")]))
        sync_snapshot(self.db,batch)
        self.assertEqual(self.rows()[0]["translation"],"Открыть {Name}")
        status(self.db)

    def test_changed_source_archived_and_reactivated(self):
        old=self.snapshot([row(source="Old\r\ntext")])
        sync_snapshot(self.db,old)
        import_csv(self.db,self.translations([row(source="Old\r\ntext",translation="Старый текст")]))
        sync_snapshot(self.db,self.snapshot([row(source="New text")]))
        records={r["source"]:r for r in self.rows()}
        self.assertEqual((records["Old\r\ntext"]["active"],records["Old\r\ntext"]["translation"]),(0,"Старый текст"))
        self.assertEqual((records["New text"]["active"],records["New text"]["translation"]),(1,""))
        sync_snapshot(self.db,old)
        self.assertEqual(next(r for r in self.rows() if r["active"])["translation"],"Старый текст")

    def test_bad_import_rolls_back(self):
        sync_snapshot(self.db,self.snapshot([row(),row(key="B",source="Close")]))
        with self.assertRaises(ValueError):
            import_csv(self.db,self.translations([row(translation="Открыть {Name}"),row(key="missing",source="Close",translation="Закрыть")]))
        self.assertTrue(all(not r["translation"] for r in self.rows()))
        with self.assertRaises(ValueError):
            import_csv(self.db,self.translations([row(translation="Открыть")]))

    def test_incomplete_snapshot_rejected(self):
        sync_snapshot(self.db,self.snapshot([row()]))
        with self.assertRaises(ValueError):
            sync_snapshot(self.db,self.snapshot([row(source="Different")],False))
        self.assertEqual(len(self.rows()),1)
        self.assertEqual(self.rows()[0]["source"],"Open {Name}")

    def test_shared_runtime_identity_conflict(self):
        sync_snapshot(self.db,self.snapshot([row(mod="1"),row(mod="2")]))
        with self.assertRaisesRegex(ValueError,"shared runtime"):
            import_csv(self.db,self.translations([row(mod="1",translation="Открыть {Name}"),row(mod="2",translation="Раскрыть {Name}")]))
        self.assertTrue(all(not r["translation"] for r in self.rows()))

    def test_export_pending_and_demo_seed(self):
        sync_snapshot(self.db,self.snapshot([row(mod="3723450478",source="Sorcerer's Grimoire"),row(key="B",source="Other")]),True)
        path=self.root/"pending.csv"
        export_csv(self.db,path,True)
        with path.open(encoding="utf-8-sig",newline="") as stream:
            self.assertEqual([r["source"] for r in csv.DictReader(stream)],["Other"])
        path=self.root/"all.csv"
        export_csv(self.db,path)
        with path.open(encoding="utf-8-sig",newline="") as stream:
            self.assertEqual(len(list(csv.DictReader(stream))),2)

    def test_blank_does_not_clear(self):
        sync_snapshot(self.db,self.snapshot([row()]))
        import_csv(self.db,self.translations([row(translation="Открыть {Name}")]))
        import_csv(self.db,self.translations([row()]))
        self.assertEqual(self.rows()[0]["translation"],"Открыть {Name}")
