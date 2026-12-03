# Conan CE Translator

Experimental CLI for creating a shared Russian localization for Conan Exiles Enhanced mods. Original mod archives remain untouched. No UE4SS or runtime injection.

## Stage 0–1 prototype

Requires Python 3.11+ (standard library). For archive extraction, supply your own repak and Enhanced DevKit UnrealPak executables. No bundled game assets or binaries.

```powershell
python -m ce_translator discover "D:\SteamLibrary\steamapps\workshop\content\440900" --profile profiles/isekai-exiles.json
python -m ce_translator unpack "D:\mods\Example.pak" work/example --repak "D:\tools\repak.exe" --unrealpak "D:\DevKit\Engine\Binaries\Win64\UnrealPak.exe"
python -m ce_translator scan work/example work/example.csv --mod-id 3723450478
python -m unittest discover -s tests -v
```

The scanner exports candidate FText records (including Blueprint literals), not a guaranteed complete list. Edit the translation column, preserve source/namespace/key exactly, then:

```powershell
python -m ce_translator prepare work/example.csv work/loc
```

The prepare command generates an English and Russian archive, manifest, and GatherText config for a small proof of concept. It deliberately rejects translated entries with nonempty namespaces until the namespace structure is validated against the kit. Use a fresh output directory. See [PoC instructions](docs/POC.md).

The tool does not yet compile or install a LocRes automatically. The extracted candidates and generated files require validation against real game assets and a local DevKit. Multiplayer, BattlEye and Workshop delivery are unverified.

[Roadmap](docs/ROADMAP.md) · [Research and attribution](docs/RESEARCH.md)
