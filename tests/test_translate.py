import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ce_translator.memory import database
from ce_translator.translate import glossary_index, hints, work_items, parse_response, provider_url, translate

class TranslateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.db=self.root/"tm.sqlite"
        self.glossary=self.root/"glossary.csv"
        with self.glossary.open("w",encoding="utf-8",newline="") as f:
            w=csv.writer(f)
            w.writerow(["source","translation","ambiguous"])
            w.writerows([["Iron Sword","Железный меч",0],["Sword","Меч",0],["Light","Свет",1],["Light","Лёгкий",1]])
        with database(self.db,create=True) as conn:
            conn.executemany("INSERT INTO strings(mod_id,namespace,key,source,asset,method,offset,translation) VALUES(?,?,?,?,?,?,?,?)",[
                ("1","","A","Iron Sword","a","serialized",0,""),
                ("2","","A","Iron Sword","b","serialized",0,""),
                ("1","","B","Open {Name}","c","serialized",0,""),
                ("1","","C","Open {Name}","d","serialized",0,"Открыть {Name}"),
                ("1","","D","Close","e","serialized",0,"Закрыть"),
                ("2","","D","Close","f","serialized",0,""),
            ])

    def test_hints(self):
        index=glossary_index(self.glossary)
        self.assertIn({"source":"Iron Sword","translation":"Железный меч"},hints("Equip an Iron Sword",index))
        self.assertEqual(len([h for h in hints("Light",index) if h["source"]=="Light"]),2)
        self.assertFalse(hints("Swordfish",index))

    def test_grouping(self):
        items=work_items(self.db,limit=0)
        self.assertEqual(len(items),3)
        self.assertEqual(len(items[0]["rows"]),2)
        self.assertEqual(items[1]["memory"],["Открыть {Name}"])
        self.assertEqual(items[2]["known"],"Закрыть")

    def test_valid_response(self):
        batch=[{"id":1,"source":"Open {Name}\nNow"}]
        result=parse_response(json.dumps({"translations":[{"id":1,"translation":"Открыть {Name}\nСейчас"}]}),batch)
        self.assertEqual(result[1],"Открыть {Name}\nСейчас")

    def test_invalid_response(self):
        batch=[{"id":1,"source":"Open {Name}"}]
        for rows in ([],[{"id":2,"translation":"Открыть {Name}"}],[{"id":1,"translation":"Открыть"}],[{"id":1,"translation":"Открыть {Name}"},{"id":1,"translation":"Открыть {Name}"}]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                parse_response(json.dumps({"translations":rows}),batch)

    def test_provider_url(self):
        self.assertEqual(provider_url("http://127.0.0.1:1234/v1/"),"http://127.0.0.1:1234/v1/chat/completions")
        with self.assertRaises(ValueError):
            provider_url("http://example.org/v1")

    def test_dry_run_no_network(self):
        out=self.root/"plan.jsonl"
        with patch("ce_translator.translate.complete",side_effect=AssertionError):
            translate(self.db,self.glossary,out,limit=0,dry_run=True)
        request=json.loads(out.read_text(encoding="utf-8").splitlines()[0])
        items=json.loads(request["messages"][1]["content"])["items"]
        self.assertEqual(len(items),2)
        self.assertEqual(items[0]["source"],"Iron Sword")

    def test_proposal_csv_does_not_change_database(self):
        out=self.root/"review.csv"
        def fake(base,model,batch,key):
            return {i["id"]:{"Iron Sword":"Железный меч","Open {Name}":"Открыть {Name}"}[i["source"]] for i in batch}
        with patch("ce_translator.translate.complete",side_effect=fake):
            translate(self.db,self.glossary,out,limit=0,base_url="https://example.org/v1",model="test")
        with out.open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),4)
        self.assertEqual(rows[0]["origin"],"shared_identity")
        with database(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM strings WHERE translation=''").fetchone()[0],4)

    def test_checkpoint_on_failure(self):
        out=self.root/"partial.csv"
        with patch("ce_translator.translate.complete",side_effect=[{1:"Железный меч"},ValueError("test failure")]):
            with self.assertRaises(ValueError):
                translate(self.db,self.glossary,out,limit=0,batch_size=1,base_url="https://example.org/v1",model="test")
        with out.open(encoding="utf-8-sig",newline="") as f:
            self.assertEqual(len(list(csv.DictReader(f))),3)
