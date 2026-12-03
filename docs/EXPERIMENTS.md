# Extraction experiment — 2026-12-03

User-reported Windows test, Crawling Chaos, Workshop ID 3723450478.
- repak_cli 0.2.3: relative output failed (path validation); absolute path with existing parent succeeded, 11 files.
- retoc_cli 0.1.5: Windows client container; ReplaceIoChunkHashWithIoHash, SoftPackageReferencesOffset, Oodle, 920 chunks, 597 packages.
- retoc unpack: 726 files, including 591 .uasset, 6 .umap, 128 .ubulk and 1 shader bytecode.
- Original FText scanner: 484 distinct source values according to PowerShell Sort-Object -Unique; 773 rows with an empty namespace. Sample contained actual UI and magic-related strings and at least one internal object path.
- These are candidate counts, not a coverage measurement; no LocRes compilation or in-game test yet.

Do not publish proprietary extracted assets or full source-text inventories. Use trusted local Workshop archives.
