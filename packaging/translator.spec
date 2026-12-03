# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
root = Path(SPECPATH).parent
a = Analysis([str(root/"packaging"/"entry.py")],
    pathex=[str(root)], binaries=[], datas=[],
    hiddenimports=["cityhash","tkinter","ce_translator.gui"],
    hookspath=[], runtime_hooks=[], excludes=[], noarchive=False)
pyz = PYZ(a.pure)
gui = EXE(pyz,a.scripts,[],exclude_binaries=True,name="ConanCETranslator",
    debug=False,strip=False,upx=False,console=False)
cli = EXE(pyz,a.scripts,[],exclude_binaries=True,name="ConanCETranslator-cli",
    debug=False,strip=False,upx=False,console=True)
coll = COLLECT(gui,cli,a.binaries,a.datas,strip=False,upx=False,name="ConanCETranslator")
