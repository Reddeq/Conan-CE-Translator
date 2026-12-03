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
