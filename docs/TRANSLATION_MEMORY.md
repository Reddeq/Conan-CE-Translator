# Translation memory

One SQLite database per server profile. The latest **complete** batch snapshot defines active rows. Do not mix a partial set of mods into the same profile database. Back up the database while the application is closed; it contains local extracted text and translations and should not be committed.

```powershell
.\.venv\Scripts\python.exe -m ce_translator tm-sync work/isekai.sqlite work/isekai-scan --seed-demo
.\.venv\Scripts\python.exe -m ce_translator tm-status work/isekai.sqlite
.\.venv\Scripts\python.exe -m ce_translator tm-export work/isekai.sqlite work/pending.csv --pending
```

Seed is optional; it fills only untranslated matching demo entries for Crawling Chaos. Edit only translation in the exported UTF-8 CSV using a tool preserving multiline fields and exact original text. Do not open untrusted CSV with formulas enabled. Import translations:

```powershell
.\.venv\Scripts\python.exe -m ce_translator tm-import work/isekai.sqlite work/pending.csv
.\.venv\Scripts\python.exe -m ce_translator tm-export work/isekai.sqlite work/ready.csv
.\.venv\Scripts\python.exe -m ce_translator compile work/ready.csv work/build/Game
```

Use new output filenames. Full export includes pending rows; the compiler ignores blank translations. No game files are modified. Compile only after reviewing translations.

On mod updates, run batch with the same profile and a fresh output directory, then tm-sync the new complete batch. Identity is (mod_id, namespace, key, exact source). Existing translations survive rescan; changed source or key is a new pending row; removed entries become inactive, not deleted. Reintroduced exact records recover their translation. No fuzzy matching or automatic reuse across distinct keys yet. Blank import cells never clear translations. Nonblank imports update existing active entries; unknown/archived entries, malformed placeholders and divergent shared-runtime translations reject the entire transaction. Conflicts excluded by batch remain outside active memory.

All rows are candidates; no approval workflow or LLM integration yet. A full export is a snapshot, not an automatic merge of concurrent edits. Import current exports and keep backups.
