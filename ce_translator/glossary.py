"""Read base-game localization resources and pair exact localization identities."""
from collections import defaultdict
import csv
import json
from pathlib import Path, PurePosixPath
import struct
import subprocess
from .locres import RES_MAGIC, source_hash
from .languages import culture, language_pair, csv_tags

class Reader:
    def __init__(self, data, pos=0, end=None):
        self.data = data
        self.pos = pos
        self.end = len(data) if end is None else end

    def take(self, n):
        if n < 0 or self.pos+n > self.end:
            raise ValueError("Truncated LocRes")
        result = self.data[self.pos:self.pos+n]
        self.pos += n
        return result

    def i32(self):
        return struct.unpack("<i", self.take(4))[0]

    def u32(self):
        return struct.unpack("<I", self.take(4))[0]

    def count(self):
        n = self.i32()
        if n < 0 or n > (self.end-self.pos)//4:
            raise ValueError("Invalid LocRes count")
        return n

    def string(self):
        n = self.i32()
        if n == 0:
            return ""
        width = 2 if n < 0 else 1
        raw = self.take(abs(n)*width)
        if not raw.endswith(bytes(width)):
            raise ValueError("Unterminated FString")
        text = raw[:-width].decode("utf-16-le" if n < 0 else "latin-1")
        if "\0" in text:
            raise ValueError("Embedded NUL in FString")
        return text

def read_locres(data):
    """Read v1 compact or v3 CityHash resources; return identity -> (source CRC, text)."""
    if len(data) < 29 or data[:16] != RES_MAGIC:
        raise ValueError("Unsupported LocRes magic")
    version = data[16]
    if version not in (1, 3):
        raise ValueError(f"Unsupported LocRes version: {version}")
    start = 29 if version == 3 else 25
    offset = struct.unpack_from("<q", data, 17)[0]
    if not start+4 <= offset <= len(data)-4:
        raise ValueError("Invalid string table offset")
    total = struct.unpack_from("<I", data, 25)[0] if version == 3 else None
    r = Reader(data, offset)
    strings = []
    for _ in range(r.count()):
        strings.append(r.string())
        if version == 3:
            r.i32()  # serialized reference count
    if r.pos != r.end:
        raise ValueError("Unexpected trailing bytes in string table")
    r = Reader(data, start, offset)
    entries = {}
    for _ in range(r.count()):
        if version == 3:
            r.u32()
        ns = r.string()
        for _ in range(r.count()):
            if version == 3:
                r.u32()
            key = r.string()
            crc, index = r.u32(), r.i32()
            if not 0 <= index < len(strings):
                raise ValueError("Invalid localized string index")
            identity = (ns, key)
            if identity in entries:
                raise ValueError(f"Duplicate LocRes identity: {identity!r}")
            entries[identity] = (crc, strings[index])
    if r.pos != offset or (total is not None and total != len(entries)):
        raise ValueError("LocRes entry count/offset mismatch")
    return entries

def match_resources(paths, target_language="ru", source_language="en"):
    """Pair same target/path, varying only the culture directory."""
    source_language,target_language=language_pair(source_language,target_language)
    groups = defaultdict(dict)
    for path in paths:
        parts = PurePosixPath(path.replace("\\", "/")).parts
        if len(parts) < 6 or tuple(p.lower() for p in parts[:3]) != ("conansandbox","content","localization"):
            continue
        if any(p in (".","..") for p in parts) or not parts[-1].lower().endswith(".locres"):
            continue
        language = parts[-2].lower()
        if language not in (source_language.lower(), target_language.lower()):
            continue
        language = source_language if language==source_language.lower() else target_language
        target = "/".join((*parts[3:-2], parts[-1]))
        if language in groups[target] and groups[target][language] != path:
            raise ValueError(f"Duplicate culture resource: {target}/{language}")
        groups[target][language] = path
    return dict(groups)

def pair_entries(target, en, ru, require_native_source=True):
    rows = []
    stats = {"en":len(en), "ru":len(ru), "matched":0, "source_crc_mismatch":0, "english_crc_mismatch":0, "empty":0}
    for (ns, key), (crc, source) in sorted(en.items()):
        other = ru.get((ns,key))
        if other is None:
            continue
        ru_crc, text = other
        if crc != ru_crc:
            stats["source_crc_mismatch"] += 1
            continue
        if not source.strip() or not text.strip():
            stats["empty"] += 1
            continue
        if require_native_source and source_hash(source) != crc:
            stats["english_crc_mismatch"] += 1
            continue
        rows.append(dict(target=target,namespace=ns,key=key,source=source,translation=text,source_crc=f"{crc:08x}"))
    stats["matched"] = len(rows)
    return rows, stats

def build_index(rows):
    by_source = defaultdict(set)
    for row in rows:
        by_source[row["source"]].add(row["translation"])
    return [{"source":src,"translation":tr,"ambiguous":int(len(values)>1)}
            for src,values in sorted(by_source.items()) for tr in sorted(values)]

def write_rows(path, rows, fields):
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def extract_glossary(pak: Path, output: Path, repak: Path, target_language="ru", source_language="en"):
    source,language=language_pair(source_language,target_language)
    pak, repak = pak.resolve(strict=True), repak.resolve(strict=True)
    if not pak.is_file() or pak.suffix.lower() != ".pak":
        raise ValueError("Expected base game PAK file")
    if output.exists():
        raise ValueError(f"Output must not exist: {output}")
    result = subprocess.run([str(repak),"list",str(pak)], check=True, stdout=subprocess.PIPE)
    paths = result.stdout.decode("utf-8-sig").splitlines()
    groups = match_resources(paths,language,source)
    if not any(set(g)=={source,language} for g in groups.values()):
        raise ValueError(f"No matching {source}/{language} game LocRes pairs in this PAK")
    rows, reports = [], []
    for target, group in sorted(groups.items()):
        report = {"target":target}
        if set(group) != {source,language}:
            report.update(status="unpaired",cultures=sorted(group))
        else:
            try:
                pair = {}
                for lang in (source,language):
                    data = subprocess.run([str(repak),"get",str(pak),group[lang]],check=True,stdout=subprocess.PIPE).stdout
                    pair[lang] = read_locres(data)
                matched, stats = pair_entries(target,pair[source],pair[language],require_native_source=source=="en")
                if (source,language)!=("en","ru"):
                    stats["source_entries"]=stats.pop("en")
                    stats["target_entries"]=stats.pop("ru")
                rows.extend(matched)
                report.update(status="ok",**stats)
            except (ValueError,OSError,subprocess.CalledProcessError) as exc:
                report.update(status="error",error=str(exc))
        reports.append(report)
        print(f"{target}: {report['status']}; {report.get('matched',0)} matched")
    index = build_index(rows)
    output.mkdir(parents=True,exist_ok=False)
    tags=csv_tags(source,language)
    tag=list(tags)
    if tag:
        rows=[dict(r,**tags) for r in rows]
        index=[dict(r,**tags) for r in index]
    write_rows(output/"pairs.csv",rows,["target","namespace","key","source","translation","source_crc"]+tag)
    write_rows(output/"glossary.csv",index,["source","translation","ambiguous"]+tag)
    summary = {"source_language":source,"target_language":language,"pak":pak.name,"targets":reports,"matched_entries":len(rows),
               "unique_sources":len({r["source"] for r in index}),
               "ambiguous_sources":len({r["source"] for r in index if r["ambiguous"]}),
               "complete":all(r["status"]=="ok" for r in reports) and bool(rows)}
    (output/"report.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Matched {len(rows)} entries; {summary['unique_sources']} distinct sources; {summary['ambiguous_sources']} ambiguous")
    print(f"Report: {output/'report.json'}")
    return 0 if summary["complete"] else 1
