"""Conservative exact-identity reuse. No source-only automatic matching."""
from collections import defaultdict, Counter
from .memory import database, read_rows, reject_runtime_conflicts, print_stats, db_pair
from .languages import require_csv_language
from .locres import source_hash
from .translate import validate_proposal, NEWLINES

def reuse(db, pairs, apply=False):
    source_language,target=db_pair(db)
    require_csv_language(pairs,target,source_language)
    official = defaultdict(set)
    for row in read_rows(pairs, ("namespace","key","source","translation")):
        # A localized source-language gloss may carry the native English CRC.
        # Such a pair is a hint, not proof of an exact original FText match.
        if source_language!="en" and row.get("source_crc","").lower()!=f"{source_hash(row['source']):08x}":
            continue
        if row["translation"].strip():
            official[(row["namespace"],row["key"],row["source"])].add(row["translation"])
    with database(db) as conn:
        conn.execute("BEGIN IMMEDIATE")
        groups = defaultdict(list)
        for row in conn.execute("SELECT mod_id,namespace,key,source,translation FROM strings WHERE active=1"):
            groups[(row["namespace"],row["key"],row["source"])].append(row)
        counts = Counter()
        for ident, rows in groups.items():
            pending = [row for row in rows if not row["translation"]]
            if not pending:
                continue
            existing = {row["translation"] for row in rows if row["translation"]}
            options = existing or official.get(ident,set())
            if not options:
                continue
            if len(options)!=1:
                counts["ambiguous"] += len(pending)
                continue
            tr = next(iter(options))
            try:
                validate_proposal(ident[2],tr)
                if NEWLINES.findall(ident[2]) != NEWLINES.findall(tr):
                    raise ValueError("Newlines differ")
            except ValueError:
                counts["invalid_format"] += len(pending)
                continue
            origin = "shared_identity" if existing else "official"
            counts[origin] += len(pending)
            if apply:
                conn.executemany("""UPDATE strings SET translation=? WHERE active=1
                    AND translation='' AND mod_id=? AND namespace=? AND key=? AND source=?""",
                    [(tr,row["mod_id"],*ident) for row in pending])
        reject_runtime_conflicts(conn)
        print(f"Official exact matches: {counts['official']}; shared identity: {counts['shared_identity']}; ambiguous skipped: {counts['ambiguous']}; format mismatch skipped: {counts['invalid_format']}")
        if apply:
            print_stats(conn)
        else:
            conn.rollback()
            print("Preview only; use --apply to fill pending records")
    return 0
