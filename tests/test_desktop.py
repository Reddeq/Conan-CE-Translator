import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from datetime import datetime
from unittest.mock import patch
import zipfile
from ce_translator.desktop import load_modlist,write_profile,database_stats,backup_db,package_release,create_memory,unique_path
from ce_translator.memory import database

class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def test_modlist(self):
        file=self.root/"modlist.txt"
        file.write_text("*D:\\Steam\\steamapps\\workshop\\content\\440900\\123/A.pak\n*D:/Steam/steamapps/workshop/content/440900/456/B.pak\n123\n# comment\n",encoding="utf-8-sig")
        self.assertEqual(load_modlist(file),["123","456"])
        file.write_text("*D:/unknown.pak",encoding="utf-8")
        with self.assertRaises(ValueError):
            load_modlist(file)

    def test_profile(self):
        path=self.root/"profile.json"
        write_profile(path,["123","456"])
        self.assertEqual(load_modlist(path),["123","456"])
        with self.assertRaises(FileExistsError):
            write_profile(path,["789"])

    def test_stats_backup(self):
        db=self.root/"test.sqlite"
        self.assertEqual(database_stats(db),([],0))
        with database(db,create=True) as conn:
            conn.execute("INSERT INTO strings(mod_id,namespace,key,source,asset,method,offset,translation) VALUES('1','','K','Hello','a','serialized',0,'Привет')")
        self.assertEqual(database_stats(db),([("1",1,1)],0))
        backup=backup_db(db,self.root/"backups")
        self.assertEqual(database_stats(backup),database_stats(db))
        with database(db) as conn:
            conn.execute("UPDATE strings SET translation=''")
        self.assertEqual(database_stats(backup),([("1",1,1)],0))

    def test_package(self):
        game=self.root/"Game"
        (game/"en").mkdir(parents=True)
        (game/"ru").mkdir()
        for name in ("Game.locmeta","en/Game.locres","ru/Game.locres"):
            (game/name).write_bytes(b"test")
        (game/"private.txt").write_text("not shipped")
        archive=self.root/"test.zip"
        package_release(game,archive)
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(set(z.namelist()),{"Game/Game.locmeta","Game/en/Game.locres","Game/ru/Game.locres","README.txt"})
        with self.assertRaises(FileExistsError):
            package_release(game,archive)

    def test_incomplete_package(self):
        game=self.root/"Game"
        game.mkdir()
        archive=self.root/"bad.zip"
        with self.assertRaises(ValueError):
            package_release(game,archive)
        self.assertFalse(archive.exists())

    def test_create_memory(self):
        path=self.root/"new.sqlite"
        self.assertEqual(create_memory(path),path.resolve())
        self.assertEqual(database_stats(path),([],0))
        with database(path) as conn:
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0],1)
            conn.execute("INSERT INTO strings(mod_id,namespace,key,source,asset,method,offset,translation) VALUES('1','','K','Hello','a','serialized',0,'Привет')")
        with self.assertRaises(FileExistsError):
            create_memory(path)
        self.assertEqual(database_stats(path),([("1",1,1)],0))

    def test_create_memory_preserves_unrelated_file(self):
        path=self.root/"existing.sqlite"
        path.write_bytes(b"do not replace")
        with self.assertRaises(FileExistsError):
            create_memory(path)
        self.assertEqual(path.read_bytes(),b"do not replace")

    def test_unique_paths_with_identical_timestamp(self):
        fixed=datetime(2026,12,4,6,7,40,116721)
        with patch("ce_translator.desktop.datetime") as clock:
            clock.now.return_value=fixed
            paths=[unique_path(self.root,"profile",".json") for _ in range(100)]
        self.assertEqual(len(set(paths)),100)
        for path in paths:
            self.assertEqual(path.parent,self.root)
            self.assertEqual(path.suffix,".json")
            write_profile(path,["123"])
        self.assertEqual(len(list(self.root.glob("profile-*.json"))),100)
