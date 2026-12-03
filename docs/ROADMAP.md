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
- [x] Glossary extraction validated on installed game PAK; 18/18 targets, 81,713 matched entries, 36/36 tests.
- [x] Implement contextual glossary hints, local request planning, configurable chat provider, review CSV.
- [ ] Run new translation tests and test first provider batch; review linguistic quality.
- [x] Implement offline JSONL exchange for external translators, stable IDs and transactional import/check.
- [x] External JSONL round trip succeeded on the original three mods: 8,270 new rows, 8,276 compiled identities; user confirmed partial in-game translations for all three.
- [x] 51-mod profile scan completed: 60,957 review rows, 476 conflict rows, 19 technical rows.
- [x] Implement preview-first exact translation reuse and opt-in same-context compact exchange.
- [x] 57/57 tests passed; all 60,957 catalog rows filled, 60,234 compiled identities. User confirmed connection to Isekai Exiles with client-side translation.
- [x] Implement desktop preview with explicit modlist scope, background CLI jobs, backups and ZIP export.
- [ ] Validate desktop layout and workflows on Windows; improve localization coverage, add bilingual UI and release packaging.
- [ ] Automatic Steam libraries/modlist discovery and update detection.
- [ ] Improve coverage and filter false positives using real samples.

## Later
SQLite translation memory, glossary, review and XLIFF; optional LLM translation; robust compilation and regression checks; reversible installer; Workshop feasibility study; GUI. Keep source identity, original text and translation separate.

- [x] Add tag-driven Windows portable draft release workflow and manual artifact builds.
- [ ] Verify first Actions run, frozen GUI and local Oodle extraction on Windows; complete license review and publish.
