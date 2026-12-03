# Roadmap

## Stage 0 — proof of concept
- [x] Record prior art and technical constraints.
- [ ] Compile a small Game.locres using matching Enhanced DevKit.
- [ ] Verify single-player and a normal multiplayer connection with BattlEye.
- [ ] Verify rollback and no vanilla localization regression.

## Stage 1 — extraction
- [x] Explicit Workshop root and profile discovery.
- [x] Experimental archive extraction wrapper and candidate FText scanner.
- [x] CSV export and synthetic unit-test suite.
- [ ] Run tests and validate on real server mods.
- [ ] Automatic Steam libraries/modlist discovery and update detection.
- [ ] Improve coverage and filter false positives using real samples.

## Later
SQLite translation memory, glossary, review and XLIFF; optional LLM translation; robust compilation and regression checks; reversible installer; Workshop feasibility study; GUI. Keep source identity, original text and translation separate.
