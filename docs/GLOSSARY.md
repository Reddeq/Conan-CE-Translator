# Base-game glossary / reference translation memory

This command reads localization resources from a local game PAK without modifying it or extracting other assets. No DevKit or cityhash is required for reading.

```powershell
$pak = "D:\Program Files\Steam\steamapps\common\Conan Exiles\ConanSandbox\Content\Paks\pakchunk0-Windows.pak"
.\.venv\Scripts\python.exe -m ce_translator glossary $pak work/game-glossary
```

Repak list/get syntax verified against repak_cli v0.2.3 source. The command finds EN/RU resource pairs under ConanSandbox/Content/Localization, matches namespace/key within each target, requires identical source CRC on both sides and requires the English text to reproduce the source CRC. It reads v1 and v3 only; unsupported resource versions or unreadable pairs are reported rather than silently guessed.

Outputs: pairs.csv preserves target, namespace, key, exact English/Russian text and CRC; glossary.csv contains distinct exact text pairs and an ambiguity flag; report.json records counts, skipped CRCs, missing cultures and per-target errors. Nonzero exit means incomplete extraction; review the report. One PAK per run; other game archives may contain additional resources. Use new output directory. Never commit or distribute the extracted official text catalog; use locally as reference.

This is a parallel corpus rather than a curated terminology list. A repeated English expression may have several valid translations. Use only as contextual hints; no automatic changes to SQLite or game files yet. A later translation module will retrieve relevant terminology and preserve approved translations.

The reader and extraction workflow are not yet tested on the installed game PAK; unit tests use synthetic fixtures. 
