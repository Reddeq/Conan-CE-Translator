# Target languages

The source culture remains English. Each database stores exactly one target culture. Legacy schema v1 memories are Russian, unchanged; schema v2 adds a metadata table for non-Russian targets. Older builds reject v2 rather than treating it as Russian. Select the culture before creating a new database; opening an existing memory uses its stored language. Reuse an existing complete batch scan for any language.

The desktop selector offers common Unreal culture codes and accepts custom codes. Exact language availability and spelling depend on the installed game's localization assets; a valid code alone does not guarantee in-game loading. The GUI itself remains English.

Example CLI for German (existing scan directory):

```powershell
python -m ce_translator tm-sync work/de.sqlite work/scan --target-language de
python -m ce_translator glossary "path/to/pakchunk0-Windows.pak" work/glossary-de --target-language de
python -m ce_translator tm-reuse work/de.sqlite work/glossary-de/pairs.csv --apply
python -m ce_translator export-translation work/de.sqlite work/glossary-de/glossary.csv work/de.jsonl --group-repeats
python -m ce_translator import-translation work/de.sqlite work/de-translated.jsonl --check
python -m ce_translator import-translation work/de.sqlite work/de-translated.jsonl
python -m ce_translator tm-export work/de.sqlite work/de.csv
python -m ce_translator compile work/de.csv work/de/Game
python -m ce_translator check-hashes work/de/Game/de/Game.locres
```

If no official glossary is available, pass "-" instead of a glossary filename (clear the glossary field in GUI). Exact official reuse is unavailable in that case, but translation and compilation are still possible. Non-Russian CSVs must carry a target_language column with the same culture on every row; old untagged CSVs are Russian. JSONL headers and non-Russian item IDs carry the target; never edit these. The native output has en/Game.locres, <culture>/Game.locres and Game.locmeta. Build a separate player package per language. Never merge packages by copying their Game folders together, because metadata would be overwritten. Test on a client configured for that exact language. No new in-game languages are installed by this utility.

Tests use synthetic German resources; no non-Russian runtime compatibility is claimed yet.
