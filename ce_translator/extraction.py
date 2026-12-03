"""Read-only Workshop extraction; retoc is the default backend."""
from pathlib import Path
import subprocess
import tempfile

import sys
from .runtime import application_root
DEFAULT_RETOC = (application_root() if getattr(sys,"frozen",False) else Path("."))/"tools/retoc/retoc.exe"

def extract_mod(pak: Path, output: Path, repak: Path, retoc=None, unrealpak=None):
    if retoc is not None and unrealpak is not None:
        raise ValueError("Choose only one IoStore backend")
    pak = pak.resolve(strict=True)
    repak = repak.resolve(strict=True)
    backend = (unrealpak or retoc or DEFAULT_RETOC).resolve(strict=True)
    out = output.resolve()
    if not pak.is_file() or pak.suffix.lower() != ".pak":
        raise ValueError("Expected a .pak file")
    if out.exists():
        raise ValueError(f"Output must not exist: {out}")
    # repak 0.2.3 needs an absolute output path and existing parent on Windows.
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ce-translator-", dir=out.parent) as tmp:
        root = Path(tmp).resolve()
        outer = root / "outer"
        subprocess.run([str(repak), "unpack", "-q", "-s", "../../../ConanSandbox/Mods/", "-o", str(outer), str(pak)], check=True)
        containers = sorted(outer.rglob("*-Windows.utoc"))
        if not containers:
            raise ValueError("No Enhanced Windows client IoStore containers found")
        staged = root / "assets"
        staged.mkdir()
        for index, container in enumerate(containers):
            dst = staged / f"container-{index}"
            if unrealpak:
                dst.mkdir()
                cmd = [str(backend), str(container), "-Extract", str(dst), "-Filter=*.uasset"]
            else:
                cmd = [str(backend), "unpack", str(container), str(dst)]
            subprocess.run(cmd, check=True)
            if not dst.is_dir() or not any(p.is_file() and p.suffix.lower() in {".uasset", ".uexp", ".umap"} for p in dst.rglob("*")):
                raise ValueError(f"No extracted assets for {container.name}")
        if out.exists():
            raise ValueError(f"Output appeared during extraction: {out}")
        staged.rename(out)
    print(f"Extracted {len(containers)} client container(s) to {out}")
