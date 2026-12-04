# Desktop preview

Windows-oriented Tkinter desktop frontend, English UI, multiple target cultures. It uses the same tested CLI operations, with background jobs and a live log. No network translation is initiated by the GUI; the translator receives JSONL separately.

## Run

For the portable Windows x64 package, extract the entire ZIP into a writable folder and launch `ConanCETranslator.exe`. Python and the extraction tools are bundled. See the [download instructions](../README.md#download). For source development, install Python 3.12 with Tcl/Tk, cityhash, repak and retoc as described in README, then run `python -m ce_translator gui` in the configured environment (or double-click Launch Translator.bat).

The frozen GUI checks for Oodle 9 before archive operations. If the DLL is not present beside the extraction tools or in the game installation, select an existing compatible local oo2core_9_win64.dll using the optional Oodle 9 DLL field. A working library beside one selected tool can also be reused by the other. The program does not download or bundle this proprietary DLL. Existing copies are not overwritten.

## Workflow

1. **Project & scan**: choose a writable project folder, source and target languages for a new translation database (Open… selects an existing SQLite file; New… opens a save dialog in the project folder and creates an empty database without overwriting files), server modlist TXT or JSON profile, Workshop root and tools. Detect Steam attempts to read Steam library configuration on Windows; check manually if needed. Scan & update uses only the listed IDs and syncs only after the scan succeeds. Import existing scan reuses a complete report. A change to profile that removes active mods requires confirmation.
2. **Translate**: choose an existing glossary folder or extract one from the base game PAK. Preview/apply exact matches, export pending JSONL (optionally grouped), copy translator instructions, then validate and explicitly confirm import. Existing translations are protected.
3. **Build & share**: create a fresh release folder with ready.csv, Game resources, and player ZIP. The generated LocRes key hash tables are checked before ZIP creation. ZIP contains only the required localization resources plus README.txt, never SQLite or source CSV. An English target uses one LocRes rather than two. Partial builds require confirmation. Test in game and review licensing before publication.

For an existing Isekai Exiles project, point the database field at work/isekai.sqlite and the glossary folder at work/game-glossary; no new extraction is necessary just to build. Existing CLI commands remain available.

SQLite backups use the SQLite backup API before GUI sync, reuse and import. New scans, exports and builds use timestamped paths. Settings are saved locally in LOCALAPPDATA/ConanCETranslator/desktop.json (or ~/.config fallback), not in the repository. No game installation or automatic tool download. A separate memory is required for each source and target language pair; see [language workflow](LANGUAGES.md). Do not close during a running job.

## Validation

Run the unit tests and manually exercise the UI on Windows. The desktop helper tests cover modlist/profile parsing, database stats, backup and ZIP contents. GUI layout, tool detection and actual Windows subprocess behavior need real-machine testing before release.
