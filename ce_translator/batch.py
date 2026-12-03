"""Batch extraction and review catalog generation; no game files are modified."""
from collections import defaultdict
from dataclasses import asdict
import csv
import json
from pathlib import Path
import subprocess
import tempfile
from .extraction import extract_mod
from .ftext import scan_folder, technical_path

FIELDS = ["mod_id", "asset", "namespace", "key", "source", "method", "offset", "translation"]

def workshop_ids(root, profile=None):
    if not root.is_dir():
        raise ValueError(f"Workshop directory not found: {root}")
    ids = json.loads(profile.read_text(encoding="utf-8-sig"))["workshop_ids"] if profile else sorted(p.name for p in root.iterdir() if p.is_dir() and p.name.isascii() and p.name.isdigit())
    if not isinstance(ids, list) or not ids:
        raise ValueError("No Workshop IDs selected")
    for value in ids:
        if not isinstance(value, str) or not value.isascii() or not value.isdigit():
            raise ValueError(f"Invalid Workshop ID: {value!r}")
    return list(dict.fromkeys(ids))

def write_csv(path, rows, fields=FIELDS):
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def classify(source):
    # Only a narrow filter is used automatically; all other entries are candidates.
    return "technical_path" if technical_path(source) else "candidate"

def catalog(rows):
    """Deduplicate by mod, exact text identity and source, not by English text."""
    unique = {}
    identities = defaultdict(set)
    for row in rows:
        identity = (row["namespace"], row["key"])
        identities[identity].add(row["source"])
        unique.setdefault((row["mod_id"], *identity, row["source"]), row)
    conflicts = {k for k, sources in identities.items() if len(sources) > 1}
    ready, blocked, technical = [], [], []
    for row in unique.values():
        identity = (row["namespace"], row["key"])
        if identity in conflicts:
            blocked.append(row)
        elif classify(row["source"]) == "technical_path":
            technical.append(row)
        else:
            ready.append(row)
    return ready, blocked, technical

def run_batch(root, output, profile=None, repak=Path("tools/repak/repak.exe"), retoc=None, unrealpak=None, keep_assets=False):
    root, output = root.resolve(), output.resolve()
    ids = workshop_ids(root, profile)
    if output.exists():
        raise ValueError(f"Output must not exist: {output}")
    repak = repak.resolve(strict=True)
    from .extraction import DEFAULT_RETOC
    backend = (unrealpak or retoc or DEFAULT_RETOC).resolve(strict=True)
    if unrealpak is not None:
        unrealpak = backend
    else:
        retoc = backend
    output.mkdir(parents=True, exist_ok=False)
    (output / "mods").mkdir()
    if keep_assets:
        (output / "assets").mkdir()
    rows, reports = [], []
    with tempfile.TemporaryDirectory(prefix="ce-batch-", dir=output) as temp:
        for mod_id in ids:
            mod_dir = root / mod_id
            paks = sorted(p for p in mod_dir.rglob("*.pak") if p.is_file()) if mod_dir.is_dir() else []
            # Do not silently drop any archive or publish a partial mod as complete.
            report = {"mod_id": mod_id, "status": "ok", "archives": len(paks), "candidates": 0, "unique_sources": 0, "errors": []}
            mod_rows = []
            if not paks:
                report["status"] = "missing"
                report["errors"].append("No PAK found")
            for number, pak in enumerate(paks):
                destination = (output / "assets" if keep_assets else Path(temp)) / f"{mod_id}-{number}"
                try:
                    extract_mod(pak, destination, repak, retoc, unrealpak)
                    for entry in scan_folder(destination):
                        row = dict(mod_id=mod_id, **asdict(entry), translation="")
                        row["asset"] = f"{pak.relative_to(mod_dir).as_posix()}/{entry.asset}"
                        mod_rows.append(row)
                except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                    report["status"] = "error"
                    report["errors"].append(f"{pak.name}: {exc}")
                finally:
                    if not keep_assets and destination.exists():
                        import shutil
                        shutil.rmtree(destination)
            report["candidates"] = len(mod_rows)
            report["unique_sources"] = len({r["source"] for r in mod_rows})
            write_csv(output / "mods" / f"{mod_id}.csv", mod_rows)
            # Include even partially extracted candidates in collision detection,
            # but never offer them for compilation.
            rows.extend(mod_rows)
            reports.append(report)
            print(f"{mod_id}: {report['status']}; {len(mod_rows)} candidates")
    ready, conflicts, technical = catalog(rows)
    ok_ids = {r["mod_id"] for r in reports if r["status"] == "ok"}
    ready = [r for r in ready if r["mod_id"] in ok_ids]
    write_csv(output / "catalog.csv", ready)
    write_csv(output / "conflicts.csv", conflicts)
    write_csv(output / "technical.csv", technical)
    for report in reports:
        report["review_rows"] = sum(r["mod_id"] == report["mod_id"] for r in ready)
        report["conflict_rows"] = sum(r["mod_id"] == report["mod_id"] for r in conflicts)
        report["technical_rows"] = sum(r["mod_id"] == report["mod_id"] for r in technical)
    summary = {"mods": reports, "raw_candidates": len(rows), "review_rows": len(ready),
               "unique_review_sources": len({r["source"] for r in ready}),
               "conflict_rows": len(conflicts), "technical_rows": len(technical),
               "complete": len(ok_ids) == len(ids)}
    (output / "report.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(f"Review catalog: {len(ready)} rows; {len(conflicts)} conflicting; {len(technical)} technical")
    print(f"Report: {output / 'report.json'}")
    return 0 if summary["complete"] else 1
