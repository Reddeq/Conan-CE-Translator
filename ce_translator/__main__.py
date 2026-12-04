import argparse
import csv
import json
import subprocess
import sqlite3
import sys
from pathlib import Path
from dataclasses import asdict
from .ftext import scan_folder, technical_path
from .extraction import extract_mod
from .localization import prepare
from .locres import compile_csv, check_hashes
from .batch import run_batch
from .memory import sync_snapshot, export_csv, import_csv, status
from .glossary import extract_glossary
from .translate import translate
from .exchange import export_exchange, import_exchange
from .compact import export_compact
from .reuse import reuse
from .runtime import application_root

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

def runtime_check(args):
    import tkinter
    import cityhash
    import tempfile
    from .locres import key_hash
    from .runtime import application_root, cli_command
    tcl = tkinter.Tcl()
    print("Tcl:", tcl.eval("info patchlevel"))
    with sqlite3.connect(":memory:") as conn:
        print("SQLite:", conn.execute("select sqlite_version()").fetchone()[0])
    print("CityHash:", key_hash("RuntimeCheck"))
    if getattr(sys,"frozen",False):
        if not Path(cli_command("--help")[0]).is_file():
            raise ValueError("Missing bundled CLI")
    print("Runtime OK:", application_root())
    return 0

def launch_gui(args):
    from .gui import main as gui_main
    return gui_main()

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
    p.add_argument("--repak", type=Path, default=(application_root() if getattr(sys,"frozen",False) else Path("."))/"tools/repak/repak.exe")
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
    p = commands.add_parser("compile", help="experimental native LocRes writer")
    p.add_argument("inputs", type=Path, nargs="+")
    p.add_argument("output", type=Path)
    p.add_argument("--version", type=int, choices=[1, 3], default=3)
    p.add_argument("--demo", action="store_true", help="Crawling Chaos: six exact source strings; ignore CSV translations")
    p.add_argument("--target-language", help="expected target culture; inferred from CSV, legacy CSV is ru")
    p.set_defaults(run=lambda a: compile_csv(a.inputs, a.output, a.version, a.demo,a.target_language))
    p = commands.add_parser("check-hashes", help="compare v3 key hashes against an existing resource")
    p.add_argument("resource", type=Path)
    p.set_defaults(run=lambda a: check_hashes(a.resource))
    p = commands.add_parser("batch", help="extract and catalog installed Workshop mods")
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--profile", type=Path, help="if omitted, scan all numeric Workshop directories")
    p.add_argument("--repak", type=Path, default=(application_root() if getattr(sys,"frozen",False) else Path("."))/"tools/repak/repak.exe")
    backend = p.add_mutually_exclusive_group()
    backend.add_argument("--retoc", type=Path)
    backend.add_argument("--unrealpak", type=Path)
    p.add_argument("--keep-assets", action="store_true", help="retain unpacked assets for debugging")
    p.set_defaults(run=lambda a: run_batch(a.root, a.output, a.profile, a.repak, a.retoc, a.unrealpak, a.keep_assets))
    p = commands.add_parser("tm-sync", help="sync complete batch snapshot into profile SQLite memory")
    p.add_argument("database", type=Path)
    p.add_argument("batch_dir", type=Path)
    p.add_argument("--seed-demo", action="store_true", help="seed six Crawling Chaos demo texts without overwriting existing translations")
    p.add_argument("--target-language", help="culture for a new memory; existing memory language is immutable")
    p.add_argument("--source-language", help="expected source culture for a new memory; default en")
    p.set_defaults(run=lambda a: sync_snapshot(a.database, a.batch_dir, a.seed_demo,a.target_language,a.source_language))
    p = commands.add_parser("tm-status", help="show current memory statistics")
    p.add_argument("database", type=Path)
    p.set_defaults(run=lambda a: status(a.database))
    p = commands.add_parser("tm-export", help="export active rows to CSV")
    p.add_argument("database", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--pending", action="store_true", help="only rows without a translation")
    p.set_defaults(run=lambda a: export_csv(a.database, a.output, a.pending))
    p = commands.add_parser("tm-import", help="import edited translation CSV transactionally")
    p.add_argument("database", type=Path)
    p.add_argument("input", type=Path)
    p.set_defaults(run=lambda a: import_csv(a.database, a.input))
    p = commands.add_parser("glossary", help="extract aligned source/target-language base-game LocRes pairs")
    p.add_argument("pak", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--repak", type=Path, default=(application_root() if getattr(sys,"frozen",False) else Path("."))/"tools/repak/repak.exe")
    p.add_argument("--target-language", default="ru", help="target Unreal culture, e.g. de, fr, ja, zh-Hans")
    p.add_argument("--source-language", default="en", help="source culture used in terminology pairs")
    p.set_defaults(run=lambda a: extract_glossary(a.pak, a.output, a.repak,a.target_language,a.source_language))
    p = commands.add_parser("translate", help="generate reviewed-import CSV proposals with a configurable chat API")
    p.add_argument("database", type=Path)
    p.add_argument("glossary", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--mod-id")
    p.add_argument("--limit", type=int, default=30, help="runtime identities, 0 means all")
    p.add_argument("--batch-size", type=int, default=20)
    p.add_argument("--dry-run", action="store_true", help="write JSONL requests locally; no network")
    p.add_argument("--base-url", help="OpenAI-compatible API base, typically ending in /v1")
    p.add_argument("--model")
    p.set_defaults(run=lambda a: translate(a.database,a.glossary,a.output,a.mod_id,a.limit,a.batch_size,a.dry_run,a.base_url,a.model))
    p = commands.add_parser("export-translation", help="export pending texts and glossary hints as editable JSONL for an external translator")
    p.add_argument("database", type=Path)
    p.add_argument("glossary", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--mod-id", help="only this Workshop mod")
    p.add_argument("--limit", type=int, default=0, help="runtime identities; 0 means all")
    p.add_argument("--group-repeats", action="store_true", help="group identical longer texts within one mod and namespace (v2 JSONL)")
    p.set_defaults(run=lambda a: (export_compact if a.group_repeats else export_exchange)(a.database,a.glossary,a.output,a.mod_id,a.limit))
    p = commands.add_parser("import-translation", help="validate and import external JSONL translations without overwriting existing entries")
    p.add_argument("database", type=Path)
    p.add_argument("input", type=Path)
    p.add_argument("--check", action="store_true", help="validate only; roll back all changes")
    p.set_defaults(run=lambda a: import_exchange(a.database,a.input,a.check))
    p = commands.add_parser("tm-reuse", help="preview or fill exact official/shared-identity translations")
    p.add_argument("database", type=Path)
    p.add_argument("pairs", type=Path, help="official glossary pairs.csv (with namespace and key)")
    p.add_argument("--apply", action="store_true", help="fill pending records; default is preview")
    p.set_defaults(run=lambda a: reuse(a.database,a.pairs,a.apply))
    p = commands.add_parser("gui", help="launch desktop frontend (Tkinter)")
    p.set_defaults(run=launch_gui)
    p = commands.add_parser("runtime-check", help="check bundled Tcl, SQLite and CityHash runtime")
    p.set_defaults(run=runtime_check)
    args = parser.parse_args()
    try:
        return args.run(args)
    except (OSError, ValueError, subprocess.CalledProcessError, KeyError, sqlite3.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
