# Large profile translation optimization

After syncing a complete profile snapshot into a backed-up database, run:

```powershell
.\.venv\Scripts\python.exe -m ce_translator tm-reuse work/isekai.sqlite work/game-glossary/pairs.csv
.\.venv\Scripts\python.exe -m ce_translator tm-reuse work/isekai.sqlite work/game-glossary/pairs.csv --apply
.\.venv\Scripts\python.exe -m ce_translator export-translation work/isekai.sqlite work/game-glossary/glossary.csv work/for-codex-v2.jsonl --group-repeats
```

tm-reuse previews by default. With --apply, it fills pending exact namespace/key/source matches from official pairs or an existing shared runtime identity. Ambiguous candidates and formatting mismatches are skipped. Existing translations are not overwritten. Source-only matches remain hints.

The optional v2 JSONL groups identical sources of at least two English words and 12 characters within one mod and namespace, excluding ambiguous exact glossary/memory hints and already-known runtime translations. A group has one editable translation and a members array with original identities and asset contexts. All member rows receive that translation. Context can still vary within a mod and namespace: instruct the translator to leave ambiguous groups blank; later use ordinary v1 export (without --group-repeats) for remaining entries. The v1 format remains the default. --limit still counts runtime identities before grouping.

Import both versions using the same import-translation command; --check validates and rolls back. Member identity, counts, current sources, formatting, duplicate records, runtime conflicts and attempted overwrites are checked. The grouping does not affect the database schema. New tests still require local execution.
