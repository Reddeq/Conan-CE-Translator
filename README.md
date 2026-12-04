# Conan CE Translator

**Translate Conan Exiles Enhanced mods without their source code or the DevKit.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Windows build](https://github.com/Reddeq/Conan-CE-Translator/actions/workflows/release.yml/badge.svg?branch=main)](https://github.com/Reddeq/Conan-CE-Translator/actions/workflows/release.yml)
[![Platform](https://img.shields.io/badge/platform-Windows%20x64-0078D4)](#download)
[![Support on Boosty](https://img.shields.io/badge/Support-Boosty-F15F2C)](https://boosty.to/reddeq)

Conan CE Translator is a free, open-source desktop and command-line toolkit for localizing installed Conan Exiles Enhanced mods. It is designed for server administrators, community translators and players who want to create and maintain translations of their mod collections.

The application extracts localizable text from cooked Unreal Engine assets, maintains a translation memory and compiles native localization resources. Original mod archives remain untouched. No runtime injection, UE4SS or DevKit is required for the native compilation workflow.

**Players only need the resulting localization package, not the translator application.** Installing it on a server or publishing an additional Workshop mod is not required for the client-side method tested on Isekai Exiles.

[Download](#download) · [Quick start](#quick-start) · [How it works](#how-it-works) · [Documentation](#documentation) · [Support](#support-the-project)

> **Development preview.** The core workflow has been tested on a real mod collection. The portable desktop application and additional language pairs are still undergoing practical testing.

## Features

| Feature | Description |
| --- | --- |
| Batch extraction | Scan selected installed Workshop mods from a server modlist or JSON profile. |
| Translation memory | Keep translations in a local SQLite database. Preserve unchanged texts when mods are updated; archive obsolete records. |
| Language pairs | Select source and target languages independently, including translation into English. |
| Official terminology | Extract a bilingual reference glossary from the installed game and reuse verified exact matches. |
| External translation | Export editable JSONL with source text, context, glossary and memory hints for human translators or AI tools such as Codex. |
| Automatic proposals | Optional OpenAI-compatible API workflow through the CLI; review proposals before importing. |
| Reduced repetition | Optionally group repeated longer texts within a mod and namespace. |
| Validation | Check text identities, language pairs, placeholders and formatting; prevent unintended overwrites during JSONL import. |
| Native compilation | Generate Unreal Engine LocRes v3 and LocMeta resources and verify namespace/key hashes. |
| Distribution | Build a player-ready ZIP with installation instructions. |
| Desktop workflow | Three tabs, progress indicators, activity log, saved settings and automatic database backups before updates. |

## Download

- [GitHub Releases](https://github.com/Reddeq/Conan-CE-Translator/releases) — published versions when available.
- [GitHub Actions](https://github.com/Reddeq/Conan-CE-Translator/actions/workflows/release.yml) — development builds. Open a successful run and download the **ConanCETranslator-win64** artifact (GitHub sign-in may be required).

The portable package includes the GUI, CLI, Python runtime, CityHash, repak and retoc. You do not need to install Python or pip.

Extract the entire archive into a writable folder and run **ConanCETranslator.exe**. If downloading an Actions artifact, extract the inner portable ZIP as well. Keep the executable beside its bundled files.

### Requirements

- Windows x64.
- An installed copy of Conan Exiles Enhanced and the locally downloaded mods to translate.
- A compatible local Oodle 9 library for compressed resources. The proprietary DLL is not included in the distribution.
- A human translator or an external AI translation tool. The desktop application does not include an AI model or automatically send texts to a translation service.

The GUI searches for `oo2core_9_win64.dll` beside the extraction tools and in the selected game installation. If it is not found, select a compatible local library using **Oodle 9 DLL (optional)**, or point the application at previously working repak/retoc executables. Use a trusted, legitimately obtained library. Do not rename a different Oodle version to bypass the check.

The portable executables are currently unsigned.

## Quick start

### 1. Project & scan

Choose a writable project folder, select the expected source and target language codes, and click **New…** to create a translation database. Use **Open…** if you already have one. Each database stores a single language pair.

Click **Detect Steam** to discover local paths, and verify:

| Setting | What to select |
| --- | --- |
| Server modlist / profile | A server modlist TXT file or a JSON profile with Workshop IDs. |
| Workshop 440900 folder | `SteamLibrary/steamapps/workshop/content/440900` |
| Base game PAK | `Conan Exiles/ConanSandbox/Content/Paks/pakchunk0-Windows.pak` |
| repak / retoc | Bundled executables, or compatible local copies. |
| Oodle 9 DLL | Optional path to an existing compatible local library. |

A simple TXT modlist can contain one Workshop ID per line, for example:

```text
3723450478
```

Click **Check modlist**, then **Scan & update database**. The application extracts the selected mods and imports their text catalog into the database after a successful scan.

If you already have a complete scan, use **Import existing scan** instead. The same catalog can be used for multiple language pairs without unpacking the mods again.

### 2. Translate

Open the **Translate** tab.

1. Click **Extract official glossary** to extract terminology for your language pair from the selected game PAK. Alternatively, select an existing matching glossary folder. If the game has no matching resource pair, clear the glossary field to translate without official hints.
2. Use **Preview exact reuse**, then **Apply exact reuse** to fill eligible entries from official terminology and existing matching translations.
3. Click **Export for translation**. Optionally enable grouping to reduce repeated text.
4. Use **Copy translator instructions** and give the exported JSONL to your preferred translator. Save a separate complete translated JSONL; edit only its `translation` fields.
5. Click **Validate & import JSONL**, select the returned file and confirm the import.

The application displays the number of filled and pending records. These figures describe the extracted catalog, not the percentage of all text visible in the game.

### 3. Build & share

Open **Build & share** and click **Build & create ZIP**.

The application compiles the database into native localization resources, checks the resource hashes and creates a timestamped release folder. Click **Open last build** to find the player ZIP.

For example, an English-to-German project produces:

```text
Conan-CE-DE.zip
├── README.txt
└── Game/
    ├── Game.locmeta
    ├── en/
    │   └── Game.locres
    └── de/
        └── Game.locres
```

Only the localization resources and instructions are included. Your translation database and intermediate source files stay with the project. An English-target package contains just the English resource and metadata.

### 4. Install the player translation

1. Close Conan Exiles Enhanced.
2. Open the game's local files through Steam.
3. Navigate to `ConanSandbox/Content/Localization/`, creating the Localization folder if necessary.
4. Back up any existing `Game` localization folder **outside the game directory**.
5. Extract the player ZIP and place its `Game` folder into `Localization`.
6. Start the game using the target language and test the translated content.

To uninstall, remove only the installed translation's Game folder and restore the backup, if one exists. Do not merge unrelated localization packages or overwrite another translation without a backup.

## How it works

The tool creates an additional localization resource instead of modifying the mod itself.

```mermaid
flowchart TD
    A["Installed Workshop PAKs"] --> B["repak / retoc: extract assets"]
    B --> C["FText candidate scanner"]
    C --> D["SQLite translation memory"]
    G["Official game glossary"] --> D
    D --> E["External translator / AI"]
    E --> F["Validate and import"]
    F --> D
    D --> H["Native LocRes compiler"]
    H --> I["Player ZIP"]
    I --> J["Game client localization"]
```

Unreal Engine localizable text is identified by its namespace, key and source-text checksum. The scanner preserves those identifiers and the exact original text. The compiler writes translations into the native resource format so the engine can resolve matching texts at runtime.

The source-language selector describes the expected language of the mod text; it does not rewrite the original strings or change their checksums. The generated localization target retains English as its native Unreal culture.

When a mod changes, rescan the collection and export only pending records. Existing exact-source translations are preserved. A changed original text needs review and a new translation.

## Languages

Choose from common culture codes such as `en`, `ru`, `de`, `fr`, `es`, `it`, `pt-BR`, `pl`, `ja`, `ko`, `zh-Hans` and `zh-Hant`, or enter a custom code.

The selected pair is stored with the database and exchange files. Existing English-to-Russian databases remain compatible. Official glossary availability and actual in-game language support depend on the installed game. The interface itself is currently English.

See [language pairs and culture codes](docs/LANGUAGES.md) for details.

## Tested in practice

The initial real-world test was performed on the **Isekai Exiles** community server:

| Metric | Result |
| --- | ---: |
| Workshop mods scanned | 51 |
| Catalog records with translations | 60,957 |
| Compiled localization identities | 60,234 |

The Russian localization was loaded successfully on the client, and connection to the server was confirmed without installing an additional server mod.

These figures describe one tested collection and are not a guarantee of complete translation coverage. Windows CI also builds the portable package, runs the unit suite and smoke-tests the bundled runtime and native compiler. [View build history](https://github.com/Reddeq/Conan-CE-Translator/actions/workflows/release.yml).

## Current limitations

- The scanner is heuristic, not a complete Unreal asset deserializer. String Tables, dynamically generated text, ordinary FString values and some serialization formats may be missed.
- Conflicting runtime identifiers are excluded from the review catalog and require investigation.
- Translations must be reviewed for quality, context and UI layout, even if all validation checks pass.
- Additional language pairs, English-target loading and full GUI extraction on clean Windows installations need further real-game testing.
- Compatibility with every mod, game version, server configuration or anti-cheat setup is not guaranteed. Never bypass anti-cheat.
- The portable package does not include game assets, mod translations, DevKit binaries or proprietary Oodle libraries.

## Documentation

| Guide | Contents |
| --- | --- |
| [Desktop workflow](docs/DESKTOP.md) | GUI usage and project settings |
| [Language pairs](docs/LANGUAGES.md) | Cultures, compatibility and CLI examples |
| [Translation memory](docs/TRANSLATION_MEMORY.md) | SQLite snapshots and CSV exchange |
| [Official glossary](docs/GLOSSARY.md) | Reference terminology extraction |
| [External translation](docs/EXTERNAL_TRANSLATION.md) | JSONL export and import |
| [Compact translation](docs/COMPACT_TRANSLATION.md) | Repetition reduction and exact reuse |
| [Automatic translation](docs/AUTO_TRANSLATION.md) | Configurable API and offline request planning |
| [Native compiler](docs/NATIVE_POC.md) | Format research and hash verification |
| [Release builds](docs/RELEASE.md) | Windows packaging and CI |
| [Research notes](docs/RESEARCH.md) · [Experiments](docs/EXPERIMENTS.md) · [Roadmap](docs/ROADMAP.md) | Development history and technical details |

## Run from source

For developers, use Python 3.12 x64 with Tcl/Tk. Clone the repository and install CityHash:

```powershell
git clone https://github.com/Reddeq/Conan-CE-Translator.git
cd Conan-CE-Translator
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install cityhash==0.4.10
.\.venv\Scripts\python.exe -m ce_translator gui
```

Install [repak 0.2.3](https://github.com/trumank/repak/releases/tag/v0.2.3) and [retoc 0.1.5](https://github.com/trumank/retoc/releases/tag/v0.1.5) into the local tools folders or specify their paths in the GUI. A compatible local Oodle library may also be necessary. Keep extracted assets and local tools out of version control.

Use `python -m ce_translator --help` for CLI commands, and `python -m unittest discover -s tests -v` for tests in the configured environment. The portable CLI offers the same commands through `ConanCETranslator-cli.exe`.

## Feedback and contributions

Bug reports, suggestions and pull requests are welcome.

If you encounter missing translations or extraction errors, open a [GitHub issue](https://github.com/Reddeq/Conan-CE-Translator/issues) with your game version, tool version or commit, language pair, relevant Workshop ID and activity log. Do not upload proprietary assets, full extracted text catalogs or API keys.

## Support the project

Conan CE Translator is free and open source. If it saves you time or helps your community, you can support its continued development on Boosty:

[![Support Reddeq on Boosty](https://img.shields.io/badge/Support%20Reddeq%20on%20Boosty-F15F2C?style=for-the-badge)](https://boosty.to/reddeq)

[boosty.to/reddeq](https://boosty.to/reddeq)

Support is completely optional. All core functionality remains available without a subscription.

## Credits and license

Developed by [Reddeq](https://github.com/Reddeq).

Special thanks to **Mikalai Kryvusha (Krinik)** for his pioneering Conan Exiles Enhanced localization and FText research, **akintos** and the UnrealLocres contributors for localization format references, and the authors of [repak](https://github.com/trumank/repak), [retoc](https://github.com/trumank/retoc) and other dependencies.

The original program and documentation are licensed under the [MIT License](LICENSE), permitting use, modification and redistribution, including commercial use, provided the copyright and permission notice are preserved. See [NOTICE.md](NOTICE.md) for full acknowledgements, upstream licenses and third-party rights.

This is an unofficial community project, not affiliated with or endorsed by Funcom or Epic Games. The software license does not grant rights to game assets, mods or third-party translations. Respect the applicable rights when distributing localization packages.
