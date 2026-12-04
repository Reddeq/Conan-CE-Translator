import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ce_translator.desktop import prepare_local_oodle
from ce_translator.runtime import application_root,cli_command

class RuntimeTests(unittest.TestCase):
    def test_frozen_child(self):
        with patch("sys.frozen",True,create=True),patch("sys.executable",str(Path("portable/ConanCETranslator.exe").resolve())):
            self.assertEqual(cli_command("tm-status","x")[0],str(application_root()/"ConanCETranslator-cli.exe"))
            self.assertEqual(cli_command("tm-status","x")[1:],["tm-status","x"])

    def test_source_child(self):
        with patch("sys.frozen",False,create=True):
            self.assertEqual(cli_command("scan")[1:],["-u","-m","ce_translator","scan"])

    def test_local_oodle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            pak=root/"Game/ConanSandbox/Content/Paks/base.pak"
            pak.parent.mkdir(parents=True)
            pak.touch()
            dll=root/"Game/Engine/Binaries/oo2core_9_win64.dll"
            dll.parent.mkdir(parents=True)
            dll.write_bytes(b"synthetic DLL")
            tools=[root/"repak/repak.exe",root/"retoc/retoc.exe"]
            for tool in tools:
                tool.parent.mkdir()
                tool.touch()
            prepare_local_oodle(pak,tools)
            for tool in tools:
                self.assertEqual((tool.parent/dll.name).read_bytes(),b"synthetic DLL")
            dll.write_bytes(b"changed")
            prepare_local_oodle(pak,tools)
            self.assertEqual((tools[0].parent/dll.name).read_bytes(),b"synthetic DLL")

    def test_missing_oodle(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                prepare_local_oodle(None,[Path(tmp)/"repak.exe"])

    def test_explicit_local_oodle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            dll=root/"oo2core_9_win64.dll"
            dll.write_bytes(b"synthetic DLL")
            tool=root/"tools/repak.exe"
            tool.parent.mkdir()
            tool.touch()
            self.assertEqual(prepare_local_oodle(None,[tool],dll),dll.resolve())
            self.assertEqual((tool.parent/dll.name).read_bytes(),b"synthetic DLL")

    def test_reuse_oodle_from_other_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            repak=root/"repak/repak.exe"
            retoc=root/"retoc/retoc.exe"
            for tool in (repak,retoc):
                tool.parent.mkdir()
                tool.touch()
            dll=retoc.parent/"oo2core_9_win64.dll"
            dll.write_bytes(b"existing library")
            self.assertEqual(prepare_local_oodle(None,[repak,retoc]),dll.resolve())
            self.assertEqual((repak.parent/dll.name).read_bytes(),b"existing library")

    def test_wrong_oodle_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            dll=root/"oo2core_8_win64.dll"
            dll.touch()
            with self.assertRaises(ValueError):
                prepare_local_oodle(None,[root/"repak.exe"],dll)
            self.assertFalse((root/"oo2core_9_win64.dll").exists())
