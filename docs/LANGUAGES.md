# Target languages

Each database stores one expected source and target language pair. The original source strings and their CRCs are never altered by the selection. Legacy schema v1 is English -> Russian, schema v2 is English -> another language, and schema v3 stores a non-English source. Older builds reject newer schema versions. Select both codes before creating a new database; opening an existing memory uses its stored pair. Reuse a complete scan for any language pair. The native culture in generated LocMeta remains en, independently of the source-language setting.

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

If no official glossary is available, pass "-" instead of a glossary filename (clear the glossary field in GUI). Exact official reuse is unavailable in that case, but translation and compilation are still possible. CSV files with non-default pairs must carry the appropriate source_language and/or target_language columns on each row; old untagged CSVs are English -> Russian. JSONL headers and item IDs encode non-default pairs; never edit these. Official non-English source resources can be paired by identity and original source CRC for glossary hints, but exact reuse also requires the localized source text to match the original CRC. English-centric phrase tokenization is limited; exact glossary matches still work. The native output has en/Game.locres, <culture>/Game.locres and Game.locmeta. For an English target, only en/Game.locres is written (with translated text and original source CRC). This case requires real-game validation. Build a separate player package per language. Never merge packages by copying their Game folders together, because metadata would be overwritten. Test on a client configured for that exact language. No new in-game languages are installed by this utility.

Tests use synthetic German, French, and Chinese sources; non-default pairs and English target still need real-game verification.
