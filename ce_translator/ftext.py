"""Conservative candidate scanner; not a full Unreal asset deserializer."""
from dataclasses import dataclass
import re
import struct
from pathlib import Path

GUID = rb"[0-9A-Fa-f]{32}"
# Named keys require a recognizable identifier structure to limit false positives.
KEY = rb"(?:" + GUID + rb"|[A-Za-z][A-Za-z0-9_]{2,100}_[A-Za-z0-9_]{1,100})"
SERIAL = re.compile(rb"(" + KEY + rb")\x00")
BYTECODE = re.compile(rb"\x29\x01\x1f([^\x00]{1,8192})\x00\x1f(" + KEY + rb")\x00\x1f([^\x00]{0,255})\x00")
ASSET_SUFFIXES = {".uasset", ".uexp", ".uheader", ".umap"}

@dataclass(frozen=True)
class Entry:
    asset: str
    namespace: str
    key: str
    source: str
    method: str
    offset: int

def read_fstring(data: bytes, pos: int):
    if pos < 0 or pos + 4 > len(data):
        return None
    n = struct.unpack_from("<i", data, pos)[0]
    start = pos + 4
    if n == 0:
        return "", start
    if abs(n) > 16384:
        return None
    width = 2 if n < 0 else 1
    end = start + abs(n) * width
    if end > len(data) or data[end-width:end] != bytes(width):
        return None
    raw = data[start:end-width]
    try:
        if width == 2:
            value = raw.decode("utf-16-le")
        else:
            try:
                value = raw.decode("utf-8")
            except UnicodeDecodeError:
                value = raw.decode("latin-1")
    except UnicodeDecodeError:
        return None
    if "\x00" in value:
        return None
    return value, end

def readable(value: str) -> bool:
    return bool(value.strip()) and any(c.isalpha() for c in value) and all(
        c.isprintable() or c in "\r\n\t" for c in value
    )

def namespace_before(data: bytes, end: int):
    # A namespace FString immediately precedes the key FString.
    if end >= 4 and data[end-4:end] == bytes(4):
        return ""
    if end >= 5 and data[end-5:end] == b"\x01\x00\x00\x00\x00":
        return ""
    candidates = []
    for pos in range(max(0, end-516), end-4):
        parsed = read_fstring(data, pos)
        if parsed and parsed[1] == end and readable(parsed[0]):
            candidates.append(parsed[0])
    return candidates[0] if len(candidates) == 1 else None

def scan_bytes(data: bytes, asset: str):
    for m in SERIAL.finditer(data):
        start = m.start()-4
        if start < 0 or struct.unpack_from("<i", data, start)[0] != len(m.group(1))+1:
            continue
        ns = namespace_before(data, start)
        source = read_fstring(data, m.end())
        if ns is not None and source and readable(source[0]):
            yield Entry(asset, ns, m.group(1).decode("ascii"), source[0], "serialized", start)
    for m in BYTECODE.finditer(data):
        try:
            src = m.group(1).decode("utf-8")
            ns = m.group(3).decode("utf-8")
        except UnicodeDecodeError:
            continue
        if readable(src) and (not ns or readable(ns)):
            yield Entry(asset, ns, m.group(2).decode("ascii"), src, "blueprint", m.start())

# Deliberately narrow and opt-in: never discard names/descriptions by length.
OBJECT_PATH = re.compile(r"^/(?:[A-Za-z0-9_]+/)+[A-Za-z0-9_]+\.[A-Za-z0-9_]+(?::[A-Za-z0-9_.]+)?$")

def technical_path(source: str) -> bool:
    return bool(OBJECT_PATH.fullmatch(source.strip()))

def scan_folder(root: Path):
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.is_symlink() and path.suffix.lower() in ASSET_SUFFIXES:
            yield from scan_bytes(path.read_bytes(), path.relative_to(root).as_posix())
