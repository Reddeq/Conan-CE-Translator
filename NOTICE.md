# Credits and third-party notices

## Conan CE Translator

Copyright (c) 2026 [Reddeq](https://github.com/Reddeq).

The original code and documentation of Conan CE Translator are provided under
the [MIT License](LICENSE). Keep the copyright and permission notice when
redistributing the software or substantial portions of it, including modified
or compiled versions. Third-party components retain their own licenses.

## Research and technical references

Special thanks to **Mikalai Kryvusha (Krinik)** for publicly documenting the
client-side localization approach for Conan Exiles Enhanced, the loose
Game localization target, and research into serialized FText and Blueprint
text extraction:

- [Krinik's Conan Exiles Enhanced Mod Pack — localization notes](https://github.com/MikalaiKryvusha/Kriniks_Conan_Exiles_Enhanced_ModPack/blob/main/_config/localization/README.md)
- [KUMM — FText extraction research](https://github.com/MikalaiKryvusha/kumm/blob/main/researches/conan-devkit/ftext_extract.py)

Thanks to **akintos and the UnrealLocres contributors** for documenting and
implementing Unreal localization resource handling:
[UnrealLocres](https://github.com/akintos/UnrealLocres), including
[LocresFile.cs](https://github.com/akintos/UnrealLocres/blob/master/LocresLib/LocresFile.cs)
and [Crc.cs](https://github.com/akintos/UnrealLocres/blob/master/LocresLib/Crc.cs).

Thanks to **Epic Games** for the Unreal Engine localization documentation
and APIs, including the
[LocMeta version reference](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FTextLocalizationResourceVersion/ELocMetaVersion).

These projects and documents are technical references and prior art for our
independent Python scanner and LocRes writer. According to the project's
research notes, their source code and translations are not vendored here.
This acknowledgement does not change any upstream license, claim authorship
of their research, or imply endorsement.

## Runtime components and build tooling

The Windows portable distribution uses the following separately licensed
components. Upstream copyright and license texts remain authoritative.

| Component | Credits | License / upstream |
| --- | --- | --- |
| repak 0.2.3 | Truman Kilen, spuds and contributors | [MIT](https://github.com/trumank/repak/blob/v0.2.3/LICENSE-MIT) / [Apache-2.0](https://github.com/trumank/repak/blob/v0.2.3/LICENSE-APACHE) |
| retoc 0.1.5 | Truman Kilen, Archengius and contributors | [MIT](https://github.com/trumank/retoc/blob/v0.1.5/LICENSE) |
| python-cityhash 0.4.10 | Eugene Scherba and contributors; Google for the underlying hash algorithms and C++ implementations | [MIT](https://pypi.org/project/cityhash/0.4.10/) · [upstream notices](https://github.com/escherba/python-cityhash/blob/master/LICENSE) |
| CPython 3.12 | Python Software Foundation and contributors | [Python license and historical notices](https://docs.python.org/3.12/license.html) |
| Tcl/Tk, via tkinter | Tcl/Tk authors and contributors | [Tcl/Tk licenses](https://www.tcl-lang.org/software/tcltk/license.html) |
| SQLite | SQLite authors and contributors | [Public domain dedication](https://www.sqlite.org/copyright.html) |
| PyInstaller 6.11.1 | PyInstaller developers and contributors | [GPL with distribution exception; Apache-2.0 for certain files](https://pyinstaller.org/en/v6.11.1/license.html) |

repak and retoc are shipped as separate upstream executables. Their Rust
dependencies and other bundled libraries may carry additional terms.
The release build includes available license files from upstream binary
archives, tagged upstream licenses, the Python runtime, and installed wheels.
See the distribution's `licenses/` directory and `BUILD-INFO.txt`.
These notices are not an exhaustive audit of all transitive binary
dependencies; that audit remains a release prerequisite.

## Game, mods and generated localization

Conan Exiles and Conan Exiles Enhanced are products of Funcom. Conan-related
intellectual property, game content, mod assets, and translations remain
subject to the rights of their respective owners. This is an independent,
unofficial community tool, not affiliated with or endorsed by Funcom, Epic
Games, Valve, or the authors of the mods it processes.

The MIT license for this tool does not grant rights to the game, Workshop
mods, extracted source texts, official translations, third-party translations,
or other generated localization content. Users are responsible for ensuring
they have appropriate permissions when distributing generated patches.
Proprietary Oodle libraries, game files, and DevKit binaries are not included
in the portable release.
