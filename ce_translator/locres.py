"""Experimental native UE localization writer (compact v1 and CityHash v3)."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import struct
import zlib
from .localization import TOKEN
from .languages import culture, csv_pair

RES_MAGIC = bytes.fromhex("0e147475674a03fc4a15909dc3377f1b")
META_MAGIC = bytes.fromhex("4fee4ca1684855836c4c46bd70da507c")
DEMO = {
    "Sorcerer's Grimoire": "Гримуар колдуна",
    "Gaining Corruption": "Накопление порчи",
    "Tainted": "Осквернение",
    "You are unworthy!": "Ты недостоин!",
    "You have accessed the Dark Library": "Ты получил доступ к Тёмной библиотеке",
    "A SACRIFICE must be made": "Необходимо принести ЖЕРТВУ",
}

def u32(n):
    return struct.pack("<I", n)

def fstring(s):
    if "\0" in s:
        raise ValueError("Embedded NUL in FString")
    if s.isascii():
        data = s.encode("ascii") + b"\0"
        return struct.pack("<i", len(data)) + data
    data = s.encode("utf-16-le") + b"\0\0"
    return struct.pack("<i", -(len(data)//2)) + data

def source_hash(s):
    # FCrc::StrCrc32 on Windows TCHAR: each UTF-16 unit is zero-extended to 32 bits.
    raw = s.encode("utf-16-le")
    padded = bytearray(len(raw)*2)
    padded[0::4] = raw[0::2]
    padded[1::4] = raw[1::2]
    return zlib.crc32(padded)

def key_hash(s):
    if not s:
        return 0
    try:
        from cityhash import CityHash64
    except ImportError as exc:
        raise ValueError("v3 requires cityhash: python -m pip install cityhash; or use --version 1 for an experimental compact resource") from exc
    h = CityHash64(s.encode("utf-16-le"))
    return ((h & 0xffffffff) + 23*(h >> 32)) & 0xffffffff

def locres(entries, version=3):
    """entries: {(namespace, key): (source, localized text)}."""
    if version not in (1, 3):
        raise ValueError("Supported output versions: 1 and 3")
    groups = defaultdict(list)
    table, refs, index = [], [], {}
    for (ns, key), (src, tr) in sorted(entries.items()):
        if not key or not src or any("\0" in s for s in (ns, key, src, tr)):
            raise ValueError("Invalid text identity")
        groups[ns].append((key, src, tr))
    body = bytearray(u32(len(groups)))
    for ns, group in groups.items():
        if version == 3:
            body += u32(key_hash(ns))
        body += fstring(ns) + u32(len(group))
        for key, src, tr in group:
            if tr not in index:
                index[tr] = len(table)
                table.append(tr)
                refs.append(0)
            i = index[tr]
            refs[i] += 1
            if version == 3:
                body += u32(key_hash(key))
            body += fstring(key) + u32(source_hash(src)) + u32(i)
    header_size = 25 + (4 if version == 3 else 0)
    header = RES_MAGIC + bytes([version]) + struct.pack("<q", header_size+len(body))
    if version == 3:
        header += u32(len(entries))
    tail = bytearray(u32(len(table)))
    for tr, count in zip(table, refs):
        tail += fstring(tr)
        if version == 3:
            tail += u32(count)
    return header + body + tail

def locmeta(target_language="ru"):
    target=culture(target_language)
    # Version 2: native culture, native resource path, compiled cultures, UGC bool (32-bit).
    cultures=list(dict.fromkeys(("en",target)))
    return META_MAGIC + b"\x02" + fstring("en") + fstring("en/Game.locres") + u32(len(cultures)) + b"".join(fstring(lang) for lang in cultures) + u32(0)

def load_csv(paths, demo=False):
    entries = {}
    seen = defaultdict(set)
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if not {"namespace","key","source","translation"} <= set(reader.fieldnames or []):
                raise ValueError(f"Missing columns: {path}")
            for row in reader:
                ns,key,src,tr = (row[k] for k in ("namespace","key","source","translation"))
                if any(s is None for s in (ns,key,src,tr)):
                    raise ValueError(f"Incomplete CSV row: {path}")
                ident = (ns,key)
                seen[ident].add(src)
                if demo:
                    if ns or row.get("mod_id") != "3723450478":
                        continue
                    tr = DEMO.get(src, "")
                if not tr.strip():
                    continue
                if not key or not src or any("\0" in s for s in (ns,key,src,tr)):
                    raise ValueError(f"Invalid record: {ident}")
                if Counter(TOKEN.findall(src)) != Counter(TOKEN.findall(tr)):
                    raise ValueError(f"Placeholder/tag mismatch: {ident}")
                if ident in entries and entries[ident] != (src,tr):
                    raise ValueError(f"Conflicting translations: {ident}")
                entries[ident] = (src,tr)
    if not entries:
        raise ValueError("No matching translated rows")
    for ident in entries:
        if len(seen[ident]) != 1:
            raise ValueError(f"Conflicting sources for namespace/key: {ident}")
    return entries

def compile_csv(paths, output: Path, version=3, demo=False, target_language=None):
    pairs={csv_pair(p) for p in paths}
    if len(pairs)!=1:
        raise ValueError("Cannot compile CSVs with mixed language pairs")
    source,target=pairs.pop()
    if target_language is not None and culture(target_language)!=target:
        raise ValueError(f"CSV target language is {target}, not {target_language}")
    if demo and (source,target)!=("en","ru"):
        raise ValueError("Demo only supports English -> Russian")
    entries = load_csv(paths, demo)
    # Construct every payload before creating an output directory.
    translated = locres(entries, version)
    # The game's native target remains en. When translating into en, there
    # is only one resource: it contains the translation, not a second fallback.
    native = locres({k:(src,src) for k,(src,_) in entries.items()}, version) if target!="en" else translated
    meta = locmeta(target)
    output.mkdir(parents=True, exist_ok=False)
    (output / "en").mkdir()
    (output / "en/Game.locres").write_bytes(native)
    if target!="en":
        (output / target).mkdir()
        (output / target / "Game.locres").write_bytes(translated)
    (output / "Game.locmeta").write_bytes(meta)
    print(f"Compiled {len(entries)} entries (LocRes v{version}); {len(translated)} bytes in {target}/Game.locres")
    for source in sorted({src for src,_ in entries.values()}):
        if demo:
            print(f"  {source} -> {DEMO[source]}")
    return 0

def check_hashes(path: Path):
    """Check all stored v3 namespace/key hashes in a trusted existing LocRes."""
    data = path.read_bytes()
    if data[:17] != RES_MAGIC + b"\x03" or len(data)<33:
        raise ValueError("Expected LocRes v3")
    offset,total,ns_count = struct.unpack_from("<qII",data,17)
    if not 33 <= offset <= len(data) or ns_count > total + 1:
        raise ValueError("Invalid resource header")
    pos = 33
    def read_u32():
        nonlocal pos
        if pos+4 > offset:
            raise ValueError("Truncated entry table")
        v = struct.unpack_from("<I",data,pos)[0]
        pos += 4
        return v
    def read_string():
        nonlocal pos
        length = struct.unpack("<i",u32(read_u32()))[0]
        if length == 0:
            return ""
        width = 2 if length < 0 else 1
        size = abs(length)*width
        if pos+size > offset or data[pos+size-width:pos+size] != bytes(width):
            raise ValueError("Invalid FString")
        value = data[pos:pos+size-width].decode("utf-16-le" if width==2 else "latin-1")
        pos += size
        return value
    checked = bad = count = 0
    for _ in range(ns_count):
        h = read_u32()
        ns = read_string()
        checked += 1
        bad += h != key_hash(ns)
        n = read_u32()
        if n > total-count:
            raise ValueError("Invalid entry count")
        for _ in range(n):
            h = read_u32()
            key = read_string()
            checked += 1
            bad += h != key_hash(key)
            read_u32()  # source CRC
            read_u32()  # string index
            count += 1
    if count != total or pos != offset:
        raise ValueError("Entry table length mismatch")
    print(f"Namespace/key hashes checked: {checked}; mismatches: {bad}")
    return 1 if bad else 0
