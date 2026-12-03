"""Frozen entry point shared by the GUI and console executables."""
import sys
from pathlib import Path
from ce_translator.__main__ import main

if __name__ == "__main__":
    if len(sys.argv)==1 and Path(sys.executable).stem.lower()=="conancetranslator":
        sys.argv.append("gui")
    sys.exit(main())
