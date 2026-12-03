"""Prepare a small empty-namespace GatherText compilation proof of concept."""
from collections import Counter
import csv
import json
import re
from pathlib import Path

TOKEN = re.compile(r"\{[^{}\r\n]+\}|%(?:\d+\$)?[sdif]|\</?[A-Za-z][^>]*>")
TARGET = "Game"

def load_entries(paths):
    entries = {}
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not {"namespace", "key", "source", "translation"} <= set(reader.fieldnames or []):
                raise ValueError(f"Missing columns: {path}")
            for row in reader:
                ns, key, src, ru = (row[k] for k in ("namespace", "key", "source", "translation"))
                if not ru.strip():
                    continue
                if ns:
                    raise ValueError(f"Nonempty namespace not supported by this PoC: {ns!r}")
                if not key or not src:
                    raise ValueError("Empty key or source")
                if Counter(TOKEN.findall(src)) != Counter(TOKEN.findall(ru)):
                    raise ValueError(f"Placeholder/tag mismatch: {key}")
                if key in entries and entries[key] != (src, ru):
                    raise ValueError(f"Conflicting source or translation: {key}")
                entries[key] = (src, ru)
    if not entries:
        raise ValueError("No translated rows")
    return entries

def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

def prepare(inputs, output: Path):
    entries = load_entries(inputs)
    output = output.resolve()
    if any(c in str(output) for c in "\r\n"):
        raise ValueError("Invalid output path")
    output.mkdir(parents=True, exist_ok=False)
    by_source = {}
    for key, (src, _) in sorted(entries.items()):
        by_source.setdefault(src, []).append({"Key": key, "Path": ""})
    write_json(output / "Game.manifest", {
        "FormatVersion": 1, "Namespace": "", "Children": [
            {"Source": {"Text": src}, "Keys": keys} for src, keys in by_source.items()
        ], "Subnamespaces": []
    })
    for culture in ("en", "ru"):
        (output / culture).mkdir()
        write_json(output / culture / "Game.archive", {
            "FormatVersion": 2, "Namespace": "", "Children": [
                {"Source": {"Text": src}, "Translation": {"Text": ru if culture == "ru" else src}, "Key": key}
                for key, (src, ru) in sorted(entries.items())
            ], "Subnamespaces": []
        })
    base = output.as_posix()
    (output / "Compile.ini").write_text(
        f"[CommonSettings]\nSourcePath={base}\nDestinationPath={base}\n"
        "ManifestName=Game.manifest\nArchiveName=Game.archive\nResourceName=Game.locres\n"
        "NativeCulture=en\nCulturesToGenerate=en\nCulturesToGenerate=ru\n"
        "[GatherTextStep0]\nCommandletClass=GenerateTextLocalizationResource\n",
        encoding="utf-8"
    )
    print(f"Prepared {len(entries)} entries in {output}; compile with Enhanced DevKit")
    return 0
