import csv
import json
from pathlib import Path
import tempfile
import unittest
from ce_translator.localization import prepare

class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def csv(self, rows):
        path = self.root / "sample.csv"
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["namespace", "key", "source", "translation"])
            w.writerows(rows)
        return path

    def test_preserve_source(self):
        path = self.csv([["", "key", "Open {Name}\r\nNow", "Открыть {Name}\r\nСейчас"]])
        out = self.root / "loc"
        prepare([path], out)
        data = json.loads((out / "ru/Game.archive").read_text(encoding="utf-8"))
        self.assertEqual(data["Children"][0]["Source"]["Text"], "Open {Name}\r\nNow")

    def test_conflict(self):
        path = self.csv([["", "key", "Open", "Открыть"], ["", "key", "Close", "Закрыть"]])
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            prepare([path], self.root / "loc")

    def test_placeholder(self):
        path = self.csv([["", "key", "Open {Name}", "Открыть"]])
        with self.assertRaisesRegex(ValueError, "Placeholder"):
            prepare([path], self.root / "loc")

    def test_namespace_rejected(self):
        path = self.csv([["Menu", "key", "Open", "Открыть"]])
        with self.assertRaisesRegex(ValueError, "namespace"):
            prepare([path], self.root / "loc")
