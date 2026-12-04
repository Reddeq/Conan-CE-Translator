# Windows portable builds

The workflow **Windows portable release** supports manual runs and changes to code, tests, packaging or the workflow on main (download the artifact, no release), plus pushes of version tags v*. A tagged successful build creates a draft GitHub Release with a ZIP and SHA-256 file. Existing releases are never overwritten by the workflow. Version tags containing a hyphen (for example v0.1.0-beta.1) are marked as prereleases. If docs/releases/<tag>.md exists at the tagged commit, it is used as the release description; otherwise GitHub generates notes. Review the draft, validate the extracted archive on a clean Windows machine with Conan Exiles installed, check notices and licensing, then publish manually.

The build runs the full unit suite, packages two entry points (windowed GUI and console CLI) sharing one PyInstaller runtime, downloads exact upstream x64 repak/retoc releases with pinned SHA-256, collects available license notices, and smoke-tests Tcl, SQLite, CityHash, tool version commands, v3 compilation and hashes. The game and Oodle are excluded. This does not exercise actual Oodle decompression or game compatibility on CI. No code signing or installer yet.

Local build in a Python 3.12 x64 environment:

```powershell
python -m pip install -r packaging/requirements-build.txt
python -m unittest discover -s tests -v
python packaging/build_windows.py --version v0.1.0-beta.1
```

Output: release-out/ (must not already exist). Use a clean checkout. The GUI preflights a local Oodle 9 DLL from the selected game install, but matching and runtime compatibility must be tested. The bundled upstream CLIs themselves retain their upstream download fallback when invoked directly. The package is unsigned. The project's own code is licensed under [MIT](../LICENSE). The ZIP must contain LICENSE and NOTICE.md as well as available third-party license files. Complete the third-party transitive license audit before public distribution; the supplied notices are a starting point, not a legal clearance.

After a successful manual build and review, tag the desired commit:

```powershell
git tag -a v0.1.0-beta.1 -m "Desktop beta"
git push origin v0.1.0-beta.1
```
