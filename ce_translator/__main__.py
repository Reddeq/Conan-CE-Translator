import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path
from dataclasses import asdict
from .ftext import scan_folder, technical_path
from .extraction import extract_mod
from .localization import prepare

FIELDS = ["mod_id", "asset", "namespace", "key", "source", "method", "offset", "translation"]

def discover(args):
    root = args.root
    if not root.is_dir():
        raise ValueError(f"Workshop directory not found: {root}")
    ids = json.loads(args.profile.read_text(encoding="utf-8"))["workshop_ids"] if args.profile else sorted(p.name for p in root.iterdir() if p.is_dir() and p.name.isdigit())
    for mod_id in ids:
        if not isinstance(mod_id, str) or not mod_id.isascii() or not mod_id.isdigit():
            raise ValueError("Invalid Workshop ID")
        paks = sorted(str(p) for p in (root / mod_id).rglob("*.pak") if p.is_file())
        print(json.dumps({"mod_id": mod_id, "paks": paks}, ensure_ascii=False))
    return 0

def unpack(args):
    extract_mod(args.pak, args.output, args.repak, args.retoc, args.unrealpak)
    return 0

def scan(args):
    if not args.root.is_dir():
        raise ValueError(f"Asset directory not found: {args.root}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with args.output.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for entry in scan_folder(args.root):
            if args.skip_technical and technical_path(entry.source):
                continue
            writer.writerow(dict(mod_id=args.mod_id, **asdict(entry), translation=""))
            count += 1
    print(f"{count} candidate(s); review before translation")
    return 0

def main():
    parser = argparse.ArgumentParser(description="Conan Exiles Enhanced localization research CLI")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("discover")
    p.add_argument("root", type=Path)
    p.add_argument("--profile", type=Path)
    p.set_defaults(run=discover)
    p = commands.add_parser("unpack")
    p.add_argument("pak", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--repak", type=Path, default=Path("tools/repak/repak.exe"))
    backend = p.add_mutually_exclusive_group()
    backend.add_argument("--retoc", type=Path, default=None)
    backend.add_argument("--unrealpak", type=Path, default=None)
    p.set_defaults(run=unpack)
    p = commands.add_parser("scan")
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--mod-id", required=True)
    p.add_argument("--skip-technical", action="store_true", help="omit obvious Unreal object paths")
    p.set_defaults(run=scan)
    p = commands.add_parser("prepare")
    p.add_argument("inputs", type=Path, nargs="+")
    p.add_argument("output", type=Path)
    p.set_defaults(run=lambda a: prepare(a.inputs, a.output))
    args = parser.parse_args()
    try:
        return args.run(args)
    except (OSError, ValueError, subprocess.CalledProcessError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
