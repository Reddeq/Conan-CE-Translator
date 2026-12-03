# Native compilation experiment

No DevKit needed for file generation. No in-game result yet.

```powershell
python -m pip install cityhash
python -m ce_translator compile work/magic-test/texts.csv work/poc-v3/Game --demo
```

The demo only selects exact source text from empty-namespace Crawling Chaos rows (Workshop 3723450478). It ignores any existing translations. Normal compilation omits --demo and reads the translation column. The modern v3 writer relies on cityhash (binary wheel availability depends on Python version). If installation fails, use a supported Python version in a virtual environment, or test the older compact v1 layout separately:

```powershell
python -m ce_translator compile work/magic-test/texts.csv work/poc-v1/Game --demo --version 1
```

Output is a new directory containing Game.locmeta, en/Game.locres and ru/Game.locres. The metadata points to en/Game.locres. Do not copy over an existing Game target; stop if one exists. On an isolated test client, close the game and copy the entire generated Game folder to ConanSandbox/Content/Localization/. Launch in Russian and check the demo strings in single-player. Restore the original installation state by removing only the newly added Game folder after closing the game. Do not test protected multiplayer until single-player works; never bypass anti-cheat.

Independent v3 key-hash validation (recommended): obtain a trusted game/DevKit v3 resource and run python -m ce_translator check-hashes path/to/reference.locres . Zero mismatches confirms the hash algorithm for that file, not the source extraction or runtime behavior. Checking our own output is only a self-consistency test. Compare source CRC and keys with actual native English reference entries where available.

Format references: [UnrealLocres LocresFile.cs](https://github.com/akintos/UnrealLocres/blob/master/LocresLib/LocresFile.cs), [Crc.cs](https://github.com/akintos/UnrealLocres/blob/master/LocresLib/Crc.cs), [Epic UE 5.8 LocMeta version](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FTextLocalizationResourceVersion/ELocMetaVersion), [Krinik localization notes](https://github.com/MikalaiKryvusha/Kriniks_Conan_Exiles_Enhanced_ModPack/blob/main/_config/localization/README.md). Layout of LocMeta v2 compared with the published Krinik metadata file (native path adjusted to en/Game.locres). New Python implementation, not vendored source. CityHash dependency: https://pypi.org/project/cityhash/.

Limitations: candidate extraction can produce invalid identities, no exhaustive string-table support, v3 key hashes not yet compared against an independent Conan resource, v1 runtime acceptance unknown, no automatic deployment. Preserve exact original source, including CRLF. Only use trusted local files.
