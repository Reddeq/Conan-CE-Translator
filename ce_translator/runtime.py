"""Source/frozen runtime paths and child command construction."""
from pathlib import Path
import sys

def application_root():
    if getattr(sys,"frozen",False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]

def cli_command(*args):
    if getattr(sys,"frozen",False):
        return [str(application_root()/"ConanCETranslator-cli.exe"),*map(str,args)]
    return [sys.executable,"-u","-m","ce_translator",*map(str,args)]
