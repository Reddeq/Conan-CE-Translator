import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import zipfile
from ce_translator.languages import culture,csv_language,language_pair,csv_pair
from ce_translator.memory import database,db_language,db_pair,export_csv,import_csv
from ce_translator.desktop import create_memory,package_release,database_stats
from ce_translator.locres import compile_csv,locmeta,locres
from ce_translator.glossary import match_resources,extract_glossary,read_locres
from ce_translator.exchange import export_exchange,import_exchange
from ce_translator.compact import export_compact
from ce_translator.translate import translate

class LanguageTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.db=create_memory(self.root/"de.sqlite","de")
        with database(self.db) as conn:
            conn.execute("INSERT INTO strings(mod_id,namespace,key,source,asset,method,offset) VALUES('1','UI','K','Open','a','serialized',0)")
        self.ru=create_memory(self.root/"ru.sqlite")
        with database(self.ru) as conn:
            conn.execute("INSERT INTO strings(mod_id,namespace,key,source,asset,method,offset) VALUES('1','UI','K','Open','a','serialized',0)")

    def test_db_isolation(self):
        self.assertEqual(db_language(self.db),"de")
        self.assertEqual(db_language(self.ru),"ru")
        self.assertEqual(database_stats(self.db),([("1",1,0)],0))
        with self.assertRaises(ValueError):
            with database(self.db,create=True,target_language="ru"):
                pass
        self.assertEqual(culture("zh-hans"),"zh-Hans")
        with self.assertRaises(ValueError):
            language_pair("en","en")
        for bad in ("../de","de/../../evil"):
            with self.assertRaises(ValueError):
                culture(bad)

    def test_exchange_compile_package(self):
        for export in (export_exchange,export_compact):
            path=self.root/(export.__name__+".jsonl")
            export(self.db,Path("-"),path)
            records=[json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(records[0]["target_language"],"de")
            self.assertIn("German",records[0]["instructions"])
            records[1]["translation"]="Öffnen"
            path.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in records),encoding="utf-8")
            with self.assertRaises(ValueError):
                import_exchange(self.ru,path)
            import_exchange(self.db,path,True)
            import_exchange(self.db,path)
            # reset only the fixture to exercise the other format
            with database(self.db) as conn:
                conn.execute("UPDATE strings SET translation=''")
        with database(self.db) as conn:
            conn.execute("UPDATE strings SET translation='Öffnen'")
        ready=self.root/"ready.csv"
        export_csv(self.db,ready)
        self.assertEqual(csv_language(ready),"de")
        with self.assertRaises(ValueError):
            import_csv(self.ru,ready)
        game=self.root/"Game"
        compile_csv([ready],game,version=1)
        self.assertEqual(read_locres((game/"de/Game.locres").read_bytes())[("UI","K")][1],"Öffnen")
        self.assertEqual((game/"Game.locmeta").read_bytes(),locmeta("de"))
        self.assertFalse((game/"ru").exists())
        archive=self.root/"de.zip"
        package_release(game,archive,"de")
        with zipfile.ZipFile(archive) as z:
            self.assertIn("Game/de/Game.locres",z.namelist())
            self.assertIn("German",z.read("README.txt").decode())

    def test_glossary_and_api(self):
        pak=self.root/"base.pak"
        repak=self.root/"repak.exe"
        pak.touch()
        repak.touch()
        prefix="ConanSandbox/Content/Localization/UI"
        paths=[f"{prefix}/{lang}/UI.locres" for lang in ("en","de","ru")]
        self.assertEqual(set(match_resources(paths,"de")["UI/UI.locres"]),{"en","de"})
        def fake(cmd,**kwargs):
            from types import SimpleNamespace
            if cmd[1]=="list":
                return SimpleNamespace(stdout="\n".join(paths).encode())
            text="Open" if "/en/" in cmd[-1] else "Öffnen"
            return SimpleNamespace(stdout=locres({("UI","K"):("Open",text)},1))
        out=self.root/"glossary"
        with patch("ce_translator.glossary.subprocess.run",side_effect=fake):
            self.assertEqual(extract_glossary(pak,out,repak,"de"),0)
        self.assertEqual(csv_language(out/"glossary.csv"),"de")
        with self.assertRaises(ValueError):
            export_exchange(self.ru,out/"glossary.csv",self.root/"wrong.jsonl")
        plan=self.root/"plan.jsonl"
        translate(self.db,out/"glossary.csv",plan,dry_run=True)
        self.assertIn("German (de)",json.loads(plan.read_text())["messages"][0]["content"])

    def test_non_english_source_to_english(self):
        from ce_translator.locres import source_hash
        db=create_memory(self.root/"zh-en.sqlite","en","zh-Hans")
        self.assertEqual(db_pair(db),("zh-Hans","en"))
        with database(db) as conn:
            conn.execute("INSERT INTO strings(mod_id,namespace,key,source,asset,method,offset) VALUES('1','UI','K','开门','a','serialized',0)")
        for exporter in (export_exchange,export_compact):
            path=self.root/(exporter.__name__+"-zh.jsonl")
            exporter(db,Path("-"),path)
            records=[json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual((records[0]["source_language"],records[0]["target_language"]),("zh-Hans","en"))
            records[1]["translation"]="Open door"
            path.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in records),encoding="utf-8")
            import_exchange(db,path)
            with self.assertRaises(ValueError):
                import_exchange(self.ru,path)
            with database(db) as conn:
                conn.execute("UPDATE strings SET translation=''")
        with database(db) as conn:
            conn.execute("UPDATE strings SET translation='Open door'")
        ready=self.root/"zh-en.csv"
        export_csv(db,ready)
        self.assertEqual(csv_pair(ready),("zh-Hans","en"))
        game=self.root/"EnglishGame"
        compile_csv([ready],game,version=1)
        self.assertEqual(read_locres((game/"en/Game.locres").read_bytes())[("UI","K")],(source_hash("开门"),"Open door"))
        self.assertEqual((game/"Game.locmeta").read_bytes(),locmeta("en"))
        archive=self.root/"en.zip"
        package_release(game,archive,"en")
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(z.namelist().count("Game/en/Game.locres"),1)

    def test_pair_glossary_hints_not_exact_reuse(self):
        from ce_translator.reuse import reuse
        db=create_memory(self.root/"fr-ru.sqlite","ru","fr")
        with database(db) as conn:
            conn.execute("INSERT INTO strings(mod_id,namespace,key,source,asset,method,offset) VALUES('1','UI','K','Ouvrir','a','serialized',0)")
        pak=self.root/"pair.pak"
        repak=self.root/"repak-pair.exe"
        pak.touch()
        repak.touch()
        prefix="ConanSandbox/Content/Localization/UI"
        def fake(cmd,**kwargs):
            from types import SimpleNamespace
            if cmd[1]=="list":
                return SimpleNamespace(stdout="\n".join(f"{prefix}/{lang}/UI.locres" for lang in ("en","fr","ru")).encode())
            text="Ouvrir" if "/fr/" in cmd[-1] else "Открыть"
            return SimpleNamespace(stdout=locres({("UI","K"):("Open",text)},1))
        out=self.root/"pair-glossary"
        with patch("ce_translator.glossary.subprocess.run",side_effect=fake):
            self.assertEqual(extract_glossary(pak,out,repak,"ru","fr"),0)
        self.assertEqual(csv_pair(out/"glossary.csv"),("fr","ru"))
        reuse(db,out/"pairs.csv",True)
        with database(db) as conn:
            self.assertEqual(conn.execute("SELECT translation FROM strings").fetchone()[0],"")
        exchange=self.root/"fr-ru.jsonl"
        export_exchange(db,out/"glossary.csv",exchange)
        item=json.loads(exchange.read_text(encoding="utf-8").splitlines()[1])
        self.assertIn({"source":"Ouvrir","translation":"Открыть"},item["glossary_hints"])
        with self.assertRaises(ValueError):
            import_exchange(self.ru,exchange)
