# Roadmap

## Stage 0 — proof of concept
- [x] Record prior art and technical constraints.
- [x] Compile a small Game.locres natively without DevKit; screenshot confirms translated Grimoire in-game (2026-12-03).
- [ ] Optional DevKit comparison/fallback (not required for proven demo).
- [ ] Verify single-player and a normal multiplayer connection with BattlEye.
- [ ] Verify rollback and no vanilla localization regression.

## Stage 1 — extraction
- [x] Explicit Workshop root and profile discovery.
- [x] Experimental archive extraction wrapper and candidate FText scanner.
- [x] CSV export and synthetic unit-test suite.
- [x] Original 9 synthetic tests passed on Windows.
- [x] Manual repak + retoc extraction and original scanner validated on Crawling Chaos.
- [x] Integrate retoc as default, add optional object-path filter and map scanning.
- [x] 18/18 tests passed on Windows; Crawling Chaos demo works in-game.
- [x] Batch extraction succeeded on all three server-profile mods; in-game coverage of Tot unverified.
- [x] Implement experimental native LocRes v1/v3 and LocMeta v2 writer.
- [x] Verify v3 key/namespace hashes against independent Krinik resource: 54,460 checked, zero mismatches.
- [ ] Validate all source CRCs and broader runtime coverage.
- [x] Batch extraction from explicit Workshop root, profile or all numeric Workshop directories; collision and technical-path reports.
- [x] Batch tests passed (23/23 overall); profile scan complete.
- [x] Implement SQLite snapshot memory, import/export, exact-source version history.
- [x] 30/30 tests passed; 8278 active rows imported, 8 demo translations preserved.
- [x] Implement base-game EN/RU LocRes pairing and reference glossary extraction.
- [ ] Validate glossary against real game PAK; integrate contextual glossary suggestions and translation provider.
- [ ] Automatic Steam libraries/modlist discovery and update detection.
- [ ] Improve coverage and filter false positives using real samples.

## Later
SQLite translation memory, glossary, review and XLIFF; optional LLM translation; robust compilation and regression checks; reversible installer; Workshop feasibility study; GUI. Keep source identity, original text and translation separate.
