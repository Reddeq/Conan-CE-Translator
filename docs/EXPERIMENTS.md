# Extraction experiment — 2026-12-03

User-reported Windows test, Crawling Chaos, Workshop ID 3723450478.
- repak_cli 0.2.3: relative output failed (path validation); absolute path with existing parent succeeded, 11 files.
- retoc_cli 0.1.5: Windows client container; ReplaceIoChunkHashWithIoHash, SoftPackageReferencesOffset, Oodle, 920 chunks, 597 packages.
- retoc unpack: 726 files, including 591 .uasset, 6 .umap, 128 .ubulk and 1 shader bytecode.
- Original FText scanner: 484 distinct source values according to PowerShell Sort-Object -Unique; 773 rows with an empty namespace. Sample contained actual UI and magic-related strings and at least one internal object path.
- These are candidate counts, not a coverage measurement; no LocRes compilation or in-game test yet.

Do not publish proprietary extracted assets or full source-text inventories. Use trusted local Workshop archives.

## Native localization experiment — 2026-12-03

User-reported test on Windows: CPython 3.12.16 with cityhash 0.4.10, 18/18 unit tests passed. Native v3 demo compiled 8 entries for 6 unique sources; Russian resource 736 bytes. Self-check: 9 hashes, zero mismatches. Independent Krinik resource: 54,460 namespace/key hashes, zero mismatches. The user's screenshot shows “Гримуар колдуна” in the item tooltip after installing the generated Game target. This confirms end-to-end translation of at least one mod text without DevKit or UE4SS. Full coverage, game locale regression, and whether the screenshot came from a BattlEye-protected session are unverified.

## Complete Isekai Exiles batch — 2026-12-03

User-reported 23/23 unit tests passed. Profile scan: 3723450478 (777 candidates, 726 review rows), 3729640272 (4442 candidates, 4306 review rows, 54 conflicting rows), 3778881456 (3396 candidates, 3246 review rows). Total 8615 raw candidates, 8278 review rows, 4786 distinct review sources, 54 conflict rows and 2 technical rows; complete=true. Extraction succeeded, not verified translation coverage.

## Translation memory — 2026-12-03

User-reported 30/30 tests passed. Complete snapshot imported 8278 active rows, seeded 8 demo translations, 8270 pending, 0 archived. Pending CSV export succeeded. No LLM translation yet.

## Base game glossary — 2026-12-03

User-reported 36/36 tests passed. All 18 paired localization targets in pakchunk0-Windows.pak parsed successfully: 81,713 matched entries, 33,952 distinct sources, 468 ambiguous sources, 0 cross-culture source CRC mismatches; 661 English CRC mismatches excluded. complete=true for this PAK. No translation provider used yet.
