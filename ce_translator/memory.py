"""Profile-scoped SQLite translation memory, exact-source snapshots."""
from collections import Counter, defaultdict
from contextlib import contextmanager
import csv
import json
from pathlib import Path
import sqlite3

from .batch import FIELDS, write_csv
from .localization import TOKEN
from .locres import DEMO
from .languages import culture, require_csv_language, language_pair, csv_tags

IDENT = ("mod_id", "namespace", "key", "source")
SCHEMA = """
CREATE TABLE IF NOT EXISTS strings (
    mod_id TEXT NOT NULL, namespace TEXT NOT NULL, key TEXT NOT NULL,
    source TEXT NOT NULL, asset TEXT NOT NULL, method TEXT NOT NULL,
    offset INTEGER NOT NULL, translation TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
    PRIMARY KEY (mod_id, namespace, key, source)
);
CREATE INDEX IF NOT EXISTS ix_active ON strings(active, mod_id);
"""
WHERE = "mod_id=? AND namespace=? AND key=? AND source=?"

@contextmanager
def database(path, create=False, target_language=None, source_language=None):
    requested=culture(target_language) if target_language is not None else None
    requested_source=culture(source_language) if source_language is not None else None
    if not create and not path.is_file():
        raise ValueError(f"Translation memory not found: {path}")
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version == 0 and create:
            existing = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            if existing:
                raise ValueError("Not a Conan CE Translator memory database")
            source,target=language_pair(requested_source or "en",requested or "ru")
            if (source,target)==("en","ru"):
                conn.executescript(SCHEMA + "PRAGMA user_version=1;")
            else:
                # Non-Russian memories use a new schema version so older builds
                # cannot accidentally treat them as Russian.
                conn.executescript("BEGIN;"+SCHEMA+"CREATE TABLE metadata (name TEXT PRIMARY KEY,value TEXT NOT NULL);")
                conn.execute("INSERT INTO metadata VALUES('target_language',?)",(target,))
                if source!="en":
                    conn.execute("INSERT INTO metadata VALUES('source_language',?)",(source,))
                conn.execute(f"PRAGMA user_version={2 if source=='en' else 3}")
                conn.commit()
        elif version not in (1,2,3):
            raise ValueError(f"Unsupported translation memory schema: {version}")
        actual_source,actual=connection_pair(conn)
        if (requested is not None and actual!=requested) or (requested_source is not None and actual_source!=requested_source):
            raise ValueError(f"Database language pair is {actual_source} -> {actual}. Use a separate database.")
        with conn:
            yield conn
    finally:
        conn.close()

def connection_pair(conn):
    version=conn.execute("PRAGMA user_version").fetchone()[0]
    if version==1:
        return "en","ru"
    if version in (2,3):
        data=dict(conn.execute("SELECT name,value FROM metadata"))
        if "target_language" not in data or (version==3 and "source_language" not in data):
            raise ValueError("Missing database language metadata")
        return language_pair(data.get("source_language","en"),data["target_language"])
    raise ValueError(f"Unsupported translation memory schema: {version}")

def connection_language(conn):
    return connection_pair(conn)[1]

def db_pair(path):
    with database(path) as conn:
        return connection_pair(conn)

def db_language(path):
    return db_pair(path)[1]

def read_rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(fields) <= set(reader.fieldnames or []):
            raise ValueError(f"Missing columns: {path}")
        for row in reader:
            if None in row or any(row[k] is None for k in fields):
                raise ValueError(f"Malformed CSV row {reader.line_num}: {path}")
            yield row

def identity(row):
    values = tuple(row[k] for k in IDENT)
    mod, ns, key, source = values
    if not mod.isascii() or not mod.isdigit() or not key or not source or any("\0" in s for s in values):
        raise ValueError(f"Invalid record identity: {mod}/{key}")
    return values

def validate_translation(source, text):
    if "\0" in text or Counter(TOKEN.findall(source)) != Counter(TOKEN.findall(text)):
        raise ValueError("Translation contains NUL or has mismatched placeholders/tags")

def sync_snapshot(db, folder, seed_demo=False, target_language=None, source_language=None):
    """Import a complete batch snapshot. Archive old records, never delete them."""
    report = json.loads((folder / "report.json").read_text(encoding="utf-8-sig"))
    mods = report["mods"]
    if report.get("complete") is not True or not mods or any(m["status"] != "ok" for m in mods):
        raise ValueError("Incomplete batch: refusing to change the active snapshot")
    expected = {m["mod_id"]: m["review_rows"] for m in mods}
    if len(expected) != len(mods):
        raise ValueError("Duplicate mod in batch report")
    rows = list(read_rows(folder / "catalog.csv", FIELDS))
    actual = Counter(r["mod_id"] for r in rows)
    if len(rows) != report["review_rows"] or any(actual[k] != n for k,n in expected.items()) or set(actual)-set(expected):
        raise ValueError("Catalog counts do not match complete batch report")
    if not rows:
        raise ValueError("Empty catalog: refusing to archive the existing snapshot")
    seen = set()
    sources = defaultdict(set)
    for row in rows:
        ident = identity(row)
        if ident in seen:
            raise ValueError(f"Duplicate catalog row: {ident[:3]}")
        seen.add(ident)
        sources[ident[1:3]].add(ident[3])
        if int(row["offset"]) < 0:
            raise ValueError("Negative asset offset")
        if row["translation"].strip():
            raise ValueError("Snapshot must be an unedited catalog; use tm-import for translations")
    if any(len(s)>1 for s in sources.values()):
        raise ValueError("Conflicting keys in catalog; resolve conflicts before sync")
    if seed_demo:
        old_source,old_target=db_pair(db) if db.is_file() else ("en","ru")
        if language_pair(source_language or old_source,target_language or old_target)!=("en","ru"):
            raise ValueError("Demo requires an English -> Russian database")
    with database(db, create=True, target_language=target_language, source_language=source_language) as conn:
        conn.execute("BEGIN IMMEDIATE")
        old = conn.execute("SELECT COUNT(*) FROM strings WHERE active=1").fetchone()[0]
        conn.execute("UPDATE strings SET active=0")
        conn.executemany("""
            INSERT INTO strings(mod_id,namespace,key,source,asset,method,offset,active)
            VALUES(?,?,?,?,?,?,?,1)
            ON CONFLICT(mod_id,namespace,key,source) DO UPDATE SET
                asset=excluded.asset, method=excluded.method, offset=excluded.offset, active=1
            """, [(*identity(r),r["asset"],r["method"],int(r["offset"])) for r in rows])
        if seed_demo:
            for src, tr in DEMO.items():
                validate_translation(src,tr)
                conn.execute("""UPDATE strings SET translation=? WHERE active=1 AND
                    mod_id='3723450478' AND namespace='' AND source=? AND translation=''""",(tr,src))
        # Two mods can use the same runtime identity; avoid silently merging divergent translations.
        reject_runtime_conflicts(conn)
        print(f"Snapshot imported: {len(rows)} active rows (previously {old})")
        print_stats(conn)
    return 0

def reject_runtime_conflicts(conn):
    conflict = conn.execute("""SELECT namespace,key FROM strings
        WHERE active=1 AND translation!=''
        GROUP BY namespace,key
        HAVING COUNT(DISTINCT translation)>1 LIMIT 1""").fetchone()
    if conflict:
        raise ValueError(f"Different translations for shared runtime identity: {tuple(conflict)!r}")

def print_stats(conn):
    rows = conn.execute("""SELECT mod_id, COUNT(*) AS active_rows,
        SUM(CASE WHEN translation!='' THEN 1 ELSE 0 END) AS translated,
        COUNT(DISTINCT source) AS unique_sources
        FROM strings WHERE active=1 GROUP BY mod_id ORDER BY mod_id""").fetchall()
    active = sum(r["active_rows"] for r in rows)
    translated = sum(r["translated"] for r in rows)
    inactive = conn.execute("SELECT COUNT(*) FROM strings WHERE active=0").fetchone()[0]
    for r in rows:
        print(f"{r['mod_id']}: {r['translated']}/{r['active_rows']} translated; {r['unique_sources']} distinct sources")
    print(f"Active: {active}; translated: {translated}; pending: {active-translated}; archived: {inactive}")

def status(db):
    with database(db) as conn:
        print_stats(conn)
    return 0

def export_csv(db, output, pending=False):
    with database(db) as conn:
        query = "SELECT "+",".join(FIELDS)+" FROM strings WHERE active=1"
        if pending:
            query += " AND translation=''"
        rows = [dict(r) for r in conn.execute(query+" ORDER BY mod_id,namespace,key,source")]
        tags=csv_tags(*connection_pair(conn))
    output.parent.mkdir(parents=True, exist_ok=True)
    fields=FIELDS+list(tags)
    if tags:
        rows=[dict(r,**tags) for r in rows]
    write_csv(output, rows, fields)
    print(f"Exported {len(rows)} rows: {output}")
    return 0

def import_csv(db, path):
    source,target=db_pair(db)
    require_csv_language(path,target,source)
    updates = {}
    for row in read_rows(path, (*IDENT, "translation")):
        ident = identity(row)
        text = row["translation"]
        if not text.strip():
            continue  # blank cells never clear existing translations
        validate_translation(ident[-1],text)
        if ident in updates and updates[ident] != text:
            raise ValueError(f"Duplicate row with different translations: {ident[:3]}")
        updates[ident] = text
    with database(db) as conn:
        conn.execute("BEGIN IMMEDIATE")
        for ident, text in updates.items():
            current = conn.execute("SELECT active FROM strings WHERE "+WHERE, ident).fetchone()
            if not current or current["active"] != 1:
                raise ValueError(f"Unknown or archived row; export current catalog: {ident[:3]}")
            conn.execute("UPDATE strings SET translation=? WHERE "+WHERE, (text,*ident))
        reject_runtime_conflicts(conn)
        print(f"Imported {len(updates)} nonblank translations")
        print_stats(conn)
    return 0
