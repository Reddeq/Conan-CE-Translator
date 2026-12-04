"""Exercise GUI job closures without opening a Tk window."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from ce_translator.gui import Desktop


class GuiLanguageTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        self.root=root
        self.desktop=Desktop.__new__(Desktop)
        d=self.desktop
        modlist=root/"modlist.txt"
        modlist.write_text("3723450478\n",encoding="utf-8")
        workshop=root/"workshop"
        (workshop/"3723450478").mkdir(parents=True)
        for key,value in {
            "modlist":modlist,"workshop":workshop,"db":root/"memory.sqlite",
            "repak":root/"repak.exe","retoc":root/"retoc.exe",
            "pak":root/"base.pak","oodle":"",
        }.items():
            setattr(d,key,Mock(get=Mock(return_value=str(value))))
        d.keep=Mock(get=Mock(return_value=False))
        d.path=lambda var,kind=None: Path(var.get())
        d.workspace=lambda: root
        d.current_pair=lambda: ("en","ru")
        d.guard=lambda action: action()
        d.confirm_sync=lambda db,ids: True
        d.backup=Mock()
        d.events=Mock()
        d.run_cli=Mock()
        # Run the actual job synchronously; do not invoke GUI callbacks.
        d.start=lambda label,job,*args: job()

    def test_glossary_preserves_source_language(self):
        for frozen,library in ((False,None),(True,None),
                               (True,self.root/"oo2core_9_win64.dll")):
            with self.subTest(frozen=frozen,library=library):
                self.desktop.run_cli.reset_mock()
                with patch("sys.frozen",frozen,create=True), patch(
                    "ce_translator.gui.prepare_local_oodle",return_value=library
                ) as prepare:
                    self.desktop.extract_glossary()
                    self.assertEqual(prepare.called,frozen)
                args=self.desktop.run_cli.call_args.args
                self.assertEqual(args[0],"glossary")
                self.assertEqual(args[args.index("--source-language")+1],"en")
                self.assertEqual(args[args.index("--target-language")+1],"ru")

    def test_scan_preserves_source_language(self):
        self.desktop.current_pair=lambda: ("zh-Hans","de")
        for frozen,library in ((False,None),(True,None),
                               (True,self.root/"oo2core_9_win64.dll")):
            with self.subTest(frozen=frozen,library=library):
                self.desktop.run_cli.reset_mock()
                with patch("sys.frozen",frozen,create=True), patch(
                    "ce_translator.gui.prepare_local_oodle",return_value=library
                ) as prepare:
                    self.desktop.scan()
                    self.assertEqual(prepare.called,frozen)
                calls=self.desktop.run_cli.call_args_list
                self.assertEqual(len(calls),2)
                self.assertEqual(calls[0].args[0],"batch")
                args=calls[1].args
                self.assertEqual(args[0],"tm-sync")
                self.assertEqual(args[args.index("--source-language")+1],"zh-Hans")
                self.assertEqual(args[args.index("--target-language")+1],"de")
