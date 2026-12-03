import csv
import json
import tempfile
import unittest
from pathlib import Path
from ce_translator.memory import database
from ce_translator.compact import export_compact
from ce_translator.exchange import import_exchange
from ce_translator.reuse import reuse

class CompactTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.db=self.root/"tm.sqlite"
        self.pairs=self.root/"pairs.csv"
        self.out=self.root/"compact.jsonl"
        with self.pairs.open("w",encoding="utf-8",newline="") as f:
            w=csv.writer(f)
            w.writerow(["namespace","key","source","translation"])
            w.writerow(["","A","A very long sword","Очень длинный меч"])
            w.writerow(["","X","Open","Открыть"])
        with database(self.db,create=True) as conn:
            for mod,ns,key,source,tr in [
                ("1","","A","A very long sword",""),
                ("1","","B","A very long sword",""),
                ("2","","C","A very long sword",""),
                ("1","UI","D","A very long sword",""),
                ("1","","E","Open",""),
                ("1","","F","Open",""),
                ("1","","G","Already done","Готово"),
                ("2","","G","Already done",""),
            ]:
                conn.execute("INSERT INTO strings(mod_id,namespace,key,source,asset,method,offset,translation) VALUES(?,?,?,?,?,?,?,?)",(mod,ns,key,source,key,"serialized",0,tr))

    def records(self):
        export_compact(self.db,self.pairs,self.out)
        return [json.loads(line) for line in self.out.read_text(encoding="utf-8").splitlines()]

    def save(self,records):
        self.out.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in records),encoding="utf-8")

    def get(self,mod,key):
        with database(self.db) as conn:
            return conn.execute("SELECT translation FROM strings WHERE mod_id=? AND key=?",(mod,key)).fetchone()[0]

    def test_exact_reuse_preview_apply(self):
        reuse(self.db,self.pairs)
        self.assertEqual(self.get("1","A"),"")
        reuse(self.db,self.pairs,True)
        self.assertEqual(self.get("1","A"),"Очень длинный меч")
        self.assertEqual(self.get("1","B"),"")
        self.assertEqual(self.get("1","E"),"")
        self.assertEqual(self.get("2","G"),"Готово")

    def test_group_scope_and_import(self):
        data=self.records()
        self.assertEqual((data[0]["items"],data[0]["runtime_identities"],data[0]["rows"]),(6,7,7))
        group=next(r for r in data[1:] if len(r["members"])==2)
        self.assertEqual({m["key"] for m in group["members"]},{"A","B"})
        group["translation"]="Очень длинный меч"
        self.save(data)
        import_exchange(self.db,self.out,True)
        self.assertEqual(self.get("1","A"),"")
        import_exchange(self.db,self.out)
        self.assertEqual(self.get("1","A"),"Очень длинный меч")
        self.assertEqual(self.get("1","B"),"Очень длинный меч")
        self.assertEqual(self.get("2","C"),"")
        self.assertEqual(self.get("1","D"),"")

    def test_modified_group_rejected(self):
        data=self.records()
        group=next(r for r in data[1:] if len(r["members"])==2)
        group["members"][0]["key"]="changed"
        self.save(data)
        with self.assertRaisesRegex(ValueError,"identity"):
            import_exchange(self.db,self.out)

    def test_stale_group_rolls_back(self):
        data=self.records()
        group=next(r for r in data[1:] if len(r["members"])==2)
        group["translation"]="Очень длинный меч"
        self.save(data)
        with database(self.db) as conn:
            conn.execute("UPDATE strings SET active=0 WHERE key='B'")
        with self.assertRaisesRegex(ValueError,"Stale"):
            import_exchange(self.db,self.out)
        self.assertEqual(self.get("1","A"),"")

    def test_ambiguous_official_match_not_reused(self):
        with self.pairs.open("a",encoding="utf-8",newline="") as f:
            csv.writer(f).writerow(["","A","A very long sword","Очень большой меч"])
        reuse(self.db,self.pairs,True)
        self.assertEqual(self.get("1","A"),"")
        data=self.records()
        self.assertFalse(any(len(r["members"])>1 for r in data[1:]))

    def test_incomplete_group_rejected(self):
        data=self.records()
        self.save(data[:-1])
        with self.assertRaisesRegex(ValueError,"incomplete"):
            import_exchange(self.db,self.out)
