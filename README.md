# Conan CE Translator

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Desktop and CLI toolkit for creating client-side localizations for Conan Exiles Enhanced mods. Original mod archives remain untouched. No UE4SS or runtime injection.

## Stage 0–1 prototype

Requires Python 3.11+ (standard library). For archive extraction, install repak 0.2.3 and retoc 0.1.5 under tools/repak and tools/retoc (or pass explicit executable paths). Enhanced DevKit UnrealPak is an optional alternative. Keep tools/ out of Git (local ignore). No bundled game assets or binaries.

```powershell
python -m ce_translator discover "D:\SteamLibrary\steamapps\workshop\content\440900" --profile profiles/isekai-exiles.json
python -m ce_translator unpack "D:\mods\Example.pak" work/example
python -m ce_translator scan work/example work/example.csv --mod-id 3723450478 --skip-technical
python -m unittest discover -s tests -v
```

Manual test on 2026-12-03: repak and retoc successfully unpacked Crawling Chaos (Workshop 3723450478), yielding 726 files; the original scanner found 484 distinct source candidates and 773 empty-namespace records. These counts are not verified translation coverage. The integrated wrapper and updated scanner require local regression testing.

The scanner exports candidate FText records (including Blueprint literals), not a guaranteed complete list. Edit the translation column, preserve source/namespace/key exactly, then:

```powershell
python -m ce_translator prepare work/example.csv work/loc
```

The prepare command generates an English and Russian archive, manifest, and GatherText config for a small proof of concept. It deliberately rejects translated entries with nonempty namespaces until the namespace structure is validated against the kit. Use a fresh output directory. See [PoC instructions](docs/POC.md).

The original prepare command does not compile or install LocRes; an experimental native writer is now available (see below). The extracted candidates and generated files require validation against real game assets and a local DevKit. Multiplayer, BattlEye and Workshop delivery are unverified.

[Roadmap](docs/ROADMAP.md) · [Research and attribution](docs/RESEARCH.md)

## Experimental native compilation

`python -m pip install cityhash` enables v3. See [native proof of concept](docs/NATIVE_POC.md) for the `compile` and `check-hashes` commands and isolated client testing. The DevKit prepare path remains available.

## Batch catalog (experimental)

```powershell
.\.venv\Scripts\python.exe -m ce_translator batch "D:\Program Files\Steam\steamapps\workshop\content\440900" work/isekai-scan --profile profiles/isekai-exiles.json
```

Use a new output directory. Without a profile, scan every numeric Workshop folder under the supplied root (including mods not active on the server). By default extracted assets are deleted after each archive is scanned; pass --keep-assets to retain them. Raw per-mod CSVs remain in mods/. catalog.csv contains deduplicated review candidates, preserving exact source/namespace/key; technical.csv contains obvious internal object paths; conflicts.csv contains same-identity/different-source candidates requiring review. Missing/failed mods are recorded in report.json; partial mods are excluded from catalog.csv and the command returns a nonzero exit code if any mod is missing or fails. Inspect the report before translating. The batch code and new tests still need local validation.

Native demo in-game success confirmed 2026-12-03; broader runtime and multiplayer testing pending. See [experiments](docs/EXPERIMENTS.md).

## SQLite translation memory

See [translation memory](docs/TRANSLATION_MEMORY.md) for tm-sync, tm-status, tm-export and tm-import. This preserves exact-source translations across complete batch snapshots. The 2026-12-03 batch test passed for all three Isekai Exiles mods (23/23 existing tests); new memory tests still need local validation.

## Base-game reference glossary

See [glossary extraction](docs/GLOSSARY.md). The new glossary command reads paired EN/RU resources from a local game PAK, preserving identity and filtering source CRC mismatches. Output stays local. Memory tests passed 30/30 on Windows; new glossary tests require validation.

## Automatic translation proposals

See [translation proposals](docs/AUTO_TRANSLATION.md) for offline request planning and configurable OpenAI-compatible API translation. Glossary extraction passed on the installed game (18 targets, 81,713 matched entries, 33,952 distinct sources; 36/36 tests). New provider tests require local validation; review output before importing.

## External translation (Codex)

Use [offline JSONL exchange](docs/EXTERNAL_TRANSLATION.md) to export pending strings with glossary/context, edit only translation in an external tool, validate and import without overwriting existing translations. No API required.

## Large profile optimization

See [compact translation](docs/COMPACT_TRANSLATION.md) for tm-reuse and optional --group-repeats JSONL export. Exact official/shared identity reuse is preview-first; ordinary exchange remains available for context-sensitive strings.

## Desktop preview

Launch `python -m ce_translator gui` or `Launch Translator.bat` from the repository. See [desktop workflow](docs/DESKTOP.md) for the visual scan, translation and build workflow. Windows preview; existing CLI and database format remain unchanged. Requires Python/Tkinter, cityhash and the external extraction tools. Portable Windows x64 build pipeline available; see [release workflow](docs/RELEASE.md).

## License and credits

Copyright (c) 2026 [Reddeq](https://github.com/Reddeq). The original program is licensed under the [MIT License](LICENSE): use, modify and redistribute it freely, including commercially, provided the copyright and permission notice are retained. See [credits and third-party notices](NOTICE.md) for the research that made this project possible, dependency licenses and the distinction between the software and generated game translations.

## Multiple target languages

Choose the expected source and target language for each new SQLite memory using the source and target selectors and **New…**. English remains the native UE culture in the output metadata, not necessarily the language of the mod's original text. Existing Russian databases and exports are compatible without migration. Import an existing scan to reuse the same extracted catalog for another language. The language pair is carried through the glossary, JSONL exchange, CSV exports, LocRes metadata and player ZIP. Wrong-language-pair imports and official glossaries are rejected. Select or type the exact Unreal culture code used by the game (e.g. de, fr, ja, zh-Hans). Clear the glossary path to translate without official terminology if the installed game has no matching resource. See [language workflow](docs/LANGUAGES.md). Actual support depends on game culture availability and must be tested in game.
