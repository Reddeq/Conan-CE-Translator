"""Build Windows x64 portable distribution; run from a source checkout."""
import argparse
import hashlib
import importlib.metadata as md
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]
TOOLS=[
    ("repak","0.2.3","6720d602144d75df477a99d5bedb6ea780997546afc335901d4937cafeaa73fa",("LICENSE-MIT","LICENSE-APACHE")),
    ("retoc","0.1.5","cc036b06ad3bdcf7003690b00d82719980c374e48a95bf0654f9959148d263aa",("LICENSE",)),
]

def download(url):
    with urllib.request.urlopen(url,timeout=120) as r:
        return r.read()

def run(*args,**kwargs):
    subprocess.run(list(map(str,args)),check=True,**kwargs)

def bundle_tool(bundle,licenses,name,version,digest,license_names):
    url=f"https://github.com/trumank/{name}/releases/download/v{version}/{name}_cli-x86_64-pc-windows-msvc.zip"
    payload=download(url)
    if hashlib.sha256(payload).hexdigest()!=digest:
        raise ValueError(f"SHA256 mismatch for {name}")
    import io
    dest=bundle/"tools"/name
    dest.mkdir(parents=True)
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        candidates=[p for p in z.namelist() if Path(p).name.lower()==name+".exe"]
        if len(candidates)!=1:
            raise ValueError(f"Expected one {name}.exe, found {candidates}")
        (dest/(name+".exe")).write_bytes(z.read(candidates[0]))
        # Retain any upstream notices present in the official binary archive.
        for p in z.namelist():
            if not p.endswith("/") and re.match(r"(?i)(license|notice|copyright|third.party)",Path(p).name):
                (licenses/f"{name}-archive-{Path(p).name}").write_bytes(z.read(p))
    for license_name in license_names:
        url=f"https://raw.githubusercontent.com/trumank/{name}/v{version}/{license_name}"
        (licenses/f"{name}-{license_name}.txt").write_bytes(download(url))
    run(dest/(name+".exe"),"--version",cwd=dest)

def copy_notices(bundle,licenses):
    # Include available license files from Python and installed build wheels.
    prefix=Path(sys.base_prefix)
    for name in ("LICENSE.txt","LICENSE","tcl/tcl8.6/license.terms","tcl/tk8.6/license.terms"):
        path=prefix/name
        if path.is_file():
            shutil.copy2(path,licenses/("python-"+name.replace("/","-")))
    for name in ("cityhash","pyinstaller","pyinstaller-hooks-contrib","altgraph","packaging","pefile","pywin32-ctypes","setuptools"):
        try:
            dist=md.distribution(name)
        except md.PackageNotFoundError:
            continue
        for item in dist.files or []:
            if re.match(r"(?i)(license|notice|copying|copyright)",item.name):
                source=Path(dist.locate_file(item))
                if source.is_file():
                    dest=licenses/name
                    dest.mkdir(exist_ok=True)
                    shutil.copy2(source,dest/item.name)
    # Preserve license/notice files already collected by PyInstaller.
    (licenses/"THIRD-PARTY.txt").write_text(
        "Python: https://www.python.org/psf/license/\n"
        "Tcl/Tk: https://www.tcl-lang.org/software/tcltk/license.html\n"
        "SQLite: https://www.sqlite.org/copyright.html\n"
        "CityHash binding: https://github.com/escherba/python-cityhash\n"
        "PyInstaller: https://pyinstaller.org/en/stable/license.html\n"
        "repak 0.2.3: https://github.com/trumank/repak/tree/v0.2.3\n"
        "retoc 0.1.5: https://github.com/trumank/retoc/tree/v0.1.5\n"
        "Upstream Rust dependencies: consult the tagged Cargo.lock and source licenses.\n"
        "No Oodle binary or game content is included. Complete redistribution review before publication.\n",
        encoding="utf-8")

def smoke(bundle):
    cli=bundle/"ConanCETranslator-cli.exe"
    run(cli,"--help",cwd=bundle)
    # Test the bundled runtime with real v3 compile + verification and Tk initialization.
    run(cli,"runtime-check",cwd=bundle)
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        csv=temp/"test.csv"
        csv.write_text("namespace,key,source,translation\nDemo,Test,Hello,Привет\n",encoding="utf-8")
        run(cli,"compile",csv,temp/"Game",cwd=bundle)
        run(cli,"check-hashes",temp/"Game/ru/Game.locres",cwd=bundle)
        run(cli,"check-hashes",temp/"Game/en/Game.locres",cwd=bundle)
    if not (bundle/"ConanCETranslator.exe").is_file():
        raise ValueError("Missing GUI executable")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--version",required=True)
    args=parser.parse_args()
    version=args.version
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}",version):
        raise ValueError("Invalid version string")
    if sys.platform!="win32" or platform.machine().lower() not in ("amd64","x86_64"):
        raise ValueError("Build requires Windows x64")
    if sys.version_info[:2]!=(3,12):
        raise ValueError("Build requires Python 3.12")
    out=ROOT/"release-out"
    if out.exists():
        raise ValueError(f"Output already exists: {out}; remove it or use a clean checkout")
    out.mkdir()
    with tempfile.TemporaryDirectory(prefix="ce-release-") as tmp:
        tmp=Path(tmp)
        dist=tmp/"dist"
        run(sys.executable,"-m","PyInstaller","--noconfirm","--clean",
            "--distpath",dist,"--workpath",tmp/"build",ROOT/"packaging/translator.spec",cwd=ROOT)
        bundle=dist/"ConanCETranslator"
        licenses=bundle/"licenses"
        licenses.mkdir()
        for spec in TOOLS:
            bundle_tool(bundle,licenses,*spec)
        copy_notices(bundle,licenses)
        (bundle/"BUILD-INFO.txt").write_text(f"Version: {version}\nPython: {sys.version}\nrepak: 0.2.3\nretoc: 0.1.5\n"+
            subprocess.check_output([sys.executable,"-m","pip","freeze"],text=True),encoding="utf-8")
        shutil.copy2(ROOT/"packaging/PORTABLE-README.txt",bundle/"README.txt")
        # Required project license and acknowledgements in every release.
        for name in ("LICENSE","NOTICE.md"):
            shutil.copy2(ROOT/name,bundle/name)
        smoke(bundle)
        if any(p.name.lower().startswith(("oo2core","liboo2core")) for p in bundle.rglob("*")):
            raise ValueError("Unexpected Oodle binary in distribution")
        archive=Path(shutil.make_archive(str(out/f"ConanCETranslator-{version}-win64"),"zip",root_dir=dist,base_dir=bundle.name))
        digest=hashlib.sha256(archive.read_bytes()).hexdigest()
        archive.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n",encoding="ascii")
        print(f"Built {archive} ({archive.stat().st_size/1048576:.1f} MiB)")
    return 0

if __name__=="__main__":
    sys.exit(main())
