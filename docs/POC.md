# First in-game test

Status: not performed. Use an isolated test client and trusted local Workshop archives; do not disable or circumvent anti-cheat.

1. Locate the Enhanced game, its matching DevKit, repak, and the three selected Workshop IDs. Verify the actual Workshop library path (440900 is the Conan Exiles Steam app ID).
2. Run discover, unpack and scan as shown in README. Inspect the CSV for plausible user-facing FText and record the game/mod versions. Select 3–10 entries with empty namespaces, unique keys, and visible in-game context. Fill only translation; preserve original line breaks, whitespace and placeholders. Do not open untrusted CSV as a spreadsheet with formulas enabled.
3. Run prepare with one or more CSV files. Compile on the matching DevKit, using PowerShell:

   ```powershell
   & "D:\DevKit\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "D:\DevKit\UE4\ConanSandbox.uproject" -run=GatherText "-config=D:\Conan-CE-Translator\work\loc\Compile.ini" -unattended -nopause -NullRHI -nosplash
   ```

   Paths are examples: locate the real .uproject. Check exit status, logs, output Game.locmeta and ru/Game.locres. If metadata is absent, use a matching kit-generated Game target metadata file; do not install until both outputs are validated.
4. Close the game. Back up any existing Content/Localization/Game directory before testing. If it already contains a localization, avoid overwriting it; use an isolated installation or a test profile with a separately verified backup. Copy only Game.locmeta and ru/Game.locres into ConanSandbox/Content/Localization/Game of the test client.
5. Launch in Russian, confirm exact translated strings in single-player, then connect to the test server normally with its existing security settings. Record whether the connection succeeds, text appears, and vanilla strings remain correct. If anti-cheat rejects the files, stop; restore backups. Do not attempt to bypass it.
6. Close game and restore the original state. Record actual results in a separate report.

The generated GatherText config and archive shape are experimental until validated with Enhanced DevKit. If it rejects them, retain the log and adjust to the kit's supported localization target format. This PoC intentionally does not auto-install files.
