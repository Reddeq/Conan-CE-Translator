# Research and attribution

Prior art: Mikalai Kryvusha's [Krinik mod pack localization notes](https://github.com/MikalaiKryvusha/Kriniks_Conan_Exiles_Enhanced_ModPack/blob/main/_config/localization/README.md) and [FText extraction research](https://github.com/MikalaiKryvusha/kumm/blob/main/researches/conan-devkit/ftext_extract.py).

The published research reports successful loose Game.locres loading from the default Game localization target without UE4SS. It also reports rejection of PAK overrides of original game files. These are third-party findings, not our own test results.

The prototype implements its own conservative scanner based on the described serialized FString and Blueprint literal formats. It does not vendor the third-party scripts or translations. If code is imported later, preserve the applicable license and copyright notices; check rights for third-party game assets/translations separately.

External tools: repak (https://github.com/trumank/repak) and retoc (https://github.com/trumank/retoc) are included as separate upstream executables in the Windows portable build. Enhanced DevKit UnrealPak and UnrealEditor-Cmd are optional external tools and are not distributed. Use matching versions; do not republish proprietary binaries.

See the [project credits and third-party notices](../NOTICE.md) for full acknowledgements and license references.

Limitations: heuristic byte scanning can miss records or produce false positives. String tables, FString, dynamic strings, nonempty namespace compilation, other bytecode encodings, legacy/non-IoStore archives, and full coverage require further research. A matching source hash is critical; preserve CRLF exactly. No confirmed Workshop or protected multiplayer support.
