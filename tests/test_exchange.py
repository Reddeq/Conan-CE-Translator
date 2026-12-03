import csv
import json
import tempfile
import unittest
from pathlib import Path
from ce_translator.memory import database
from ce_translator.exchange import export_exchange, import_exchange, stable_id

class ExchangeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.db=self.root/"tm.sqlite"
        self.glossary=self.root/"glossary.csv"
        self.out=self.root/"exchange.jsonl"
        with self.glossary.open("w",encoding="utf-8",newline="") as stream:
            w=csv.writer(stream)
            w.writerow(["source","translation"])
            w.writerow(["Sword","Меч"])
        with database(self.db,create=True) as conn:
            conn.executemany("INSERT INTO strings(mod_id,namespace,key,source,asset,method,offset,translation) VALUES(?,?,?,?,?,?,?,?)",[
                ("1","","A","Sword","a","serialized",0,""),
                ("2","","A","Sword","b","serialized",0,""),
                ("1","UI","B","Open {Name}\r\nNow","c","blueprint",0,""),
                ("1","","C","Close","d","serialized",0,"Закрыть"),
            ])

    def export(self,mod=None):
        export_exchange(self.db,self.glossary,self.out,mod)
        return [json.loads(s) for s in self.out.read_text(encoding="utf-8").splitlines()]

    def save(self, rows):
        self.out.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")

    def translations(self):
        with database(self.db) as conn:
            return [r[0] for r in conn.execute("SELECT translation FROM strings ORDER BY mod_id,key")]

    def test_roundtrip_check_and_import(self):
        data=self.export()
        self.assertEqual((data[0]["items"],data[0]["rows"]),(2,3))
        sword=next(r for r in data[1:] if r["source"]=="Sword")
        self.assertEqual(sword["mods"],["1","2"])
        self.assertIn({"source":"Sword","translation":"Меч"},sword["glossary_hints"])
        sword["translation"]="Меч"
        self.save(data)
        import_exchange(self.db,self.out,True)
        self.assertEqual(self.translations(),["","","Закрыть",""])
        import_exchange(self.db,self.out)
        self.assertEqual(self.translations(),["Меч","","Закрыть","Меч"])
        import_exchange(self.db,self.out) # idempotent

    def test_scope_and_stable_id(self):
        data=self.export("1")
        sword=next(r for r in data[1:] if r["source"]=="Sword")
        self.assertEqual(sword["mods"],["1"])
        self.assertEqual(sword["id"],stable_id("","A","Sword",["1"]))
        self.assertNotEqual(sword["id"],stable_id("","A","Sword",["1","2"]))
        sword["translation"]="Меч"
        self.save(data)
        import_exchange(self.db,self.out)
        self.assertEqual(self.translations(),["Меч","","Закрыть",""])

    def test_modified_source_rejected(self):
        data=self.export()
        data[1]["source"]="Modified"
        self.save(data)
        with self.assertRaisesRegex(ValueError,"identity"):
            import_exchange(self.db,self.out)
        self.assertEqual(self.translations(),["","","Закрыть",""])

    def test_stale_snapshot_rolls_back(self):
        data=self.export()
        for row in data[1:]:
            row["translation"]="Меч" if row["key"]=="A" else "Открыть {Name}\r\nСейчас"
        self.save(data)
        with database(self.db) as conn:
            conn.execute("UPDATE strings SET active=0 WHERE key='B'")
        with self.assertRaisesRegex(ValueError,"Stale"):
            import_exchange(self.db,self.out)
        self.assertEqual(self.translations(),["","","Закрыть",""])

    def test_no_overwrite(self):
        data=self.export()
        for row in data[1:]:
            if row["key"]=="A":
                row["translation"]="Меч"
        self.save(data)
        with database(self.db) as conn:
            conn.execute("UPDATE strings SET translation='Клинок' WHERE mod_id='2' AND key='A'")
        with self.assertRaisesRegex(ValueError,"overwrite"):
            import_exchange(self.db,self.out)
        self.assertEqual(self.translations(),["","","Закрыть","Клинок"])

    def test_preserve_placeholders_and_newlines(self):
        data=self.export()
        row=next(r for r in data[1:] if r["key"]=="B")
        for bad in ("Открыть\r\nСейчас","Открыть {Name}\nСейчас"):
            row["translation"]=bad
            self.save(data)
            with self.assertRaises(ValueError):
                import_exchange(self.db,self.out)
        row["translation"]="Открыть {Name}\r\nСейчас"
        self.save(data)
        import_exchange(self.db,self.out)
        self.assertIn("Открыть {Name}\r\nСейчас",self.translations())

    def test_incomplete_or_duplicate_file(self):
        data=self.export()
        self.save(data[:-1])
        with self.assertRaisesRegex(ValueError,"incomplete"):
            import_exchange(self.db,self.out)
        self.save(data+[data[1]])
        with self.assertRaisesRegex(ValueError,"duplicate"):
            import_exchange(self.db,self.out)
