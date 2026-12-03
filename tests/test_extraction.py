import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ce_translator.extraction import extract_mod
from ce_translator.ftext import technical_path, scan_folder

class ExtractionTests(unittest.TestCase):
    def test_retoc_client_only_absolute_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pak, repak, retoc = (root / n for n in ("sample.pak", "repak.exe", "retoc.exe"))
            for p in (pak, repak, retoc):
                p.touch()
            calls = []
            def fake_run(cmd, **kwargs):
                calls.append(cmd)
                if Path(cmd[0]).samefile(repak):
                    outer = Path(cmd[cmd.index("-o")+1])
                    self.assertTrue(outer.is_absolute())
                    self.assertTrue(outer.parent.is_dir())
                    outer.mkdir()
                    for platform in ("Windows", "WindowsServer", "LinuxServer"):
                        (outer / f"sample-{platform}.utoc").touch()
                else:
                    self.assertTrue(Path(cmd[0]).samefile(retoc))
                    self.assertEqual(Path(cmd[2]).name, "sample-Windows.utoc")
                    dst = Path(cmd[3])
                    dst.mkdir()
                    (dst / "test.uasset").touch()
            out = root / "nested" / "assets"
            with patch("ce_translator.extraction.subprocess.run", side_effect=fake_run):
                extract_mod(pak, out, repak, retoc)
            self.assertEqual(len(calls), 2)
            self.assertTrue((out / "container-0/test.uasset").is_file())
            with self.assertRaisesRegex(ValueError, "must not exist"):
                extract_mod(pak, out, repak, retoc)

    def test_failed_extraction_leaves_no_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pak, repak, retoc = (root / n for n in ("sample.pak", "repak.exe", "retoc.exe"))
            for p in (pak, repak, retoc):
                p.touch()
            out = root / "assets"
            def fake_run(cmd, **kwargs):
                outer = Path(cmd[cmd.index("-o")+1])
                outer.mkdir()
                (outer / "sample-WindowsServer.utoc").touch()
            with patch("ce_translator.extraction.subprocess.run", side_effect=fake_run):
                with self.assertRaisesRegex(ValueError, "client IoStore"):
                    extract_mod(pak, out, repak, retoc)
            self.assertFalse(out.exists())

    def test_filter(self):
        self.assertTrue(technical_path("/ACLPlugin/ACLAnimCurveCompressionSettings.ACLAnimCurveCompressionSettings:AnimCurveCompressionCodec_ACL_0"))
        self.assertFalse(technical_path("You are unworthy!"))
        self.assertFalse(technical_path("Open/Close"))
