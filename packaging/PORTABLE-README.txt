Conan CE Translator - Windows x64 desktop preview

1. Extract the entire ZIP into a writable folder.
2. Run ConanCETranslator.exe. Do not move the EXE outside its folder.
3. Select the Conan Exiles Enhanced installation, Workshop folder and modlist.
   repak and retoc are included; do not install Python.
4. Scan, extract glossary, export/import translation, build player ZIP.

Game files and downloaded Workshop mods are required. No game assets,
translations, user databases or proprietary Oodle DLLs are distributed.
Before extraction, the GUI looks for oo2core_9_win64.dll in the selected
installed game and copies it locally beside the extraction tools if needed.
Compatibility of the installed DLL must be verified on a real game install.
If missing, select an existing compatible local oo2core_9_win64.dll in
Project & scan > Oodle 9 DLL (optional), or choose previously working
repak/retoc executables. Existing DLLs are not overwritten.
The upstream CLI tools may independently download Oodle if invoked manually
without a local DLL; the GUI checks for the DLL before running them.

The console executable ConanCETranslator-cli.exe supports the same CLI.
External translation requires your chosen translation tool or API.
Choose a separate database for each source and target language pair.
Available game languages depend on the installed game. Preview software,
not a coverage guarantee.
Conan CE Translator: Copyright (c) 2026 Reddeq, MIT License.
Keep LICENSE and its copyright and permission notice when redistributing.
See NOTICE.md, licenses/ and BUILD-INFO.txt for research credits,
third-party notices and versions. Third-party components retain their own licenses.
The unsigned EXEs may trigger Windows reputation warnings.
