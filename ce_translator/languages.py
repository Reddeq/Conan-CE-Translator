"""Target cultures and language tags for translation files.

English remains the native source culture. Culture names are safe directory
names; actual in-game availability depends on the installed game.
"""
import csv
import re
from pathlib import Path

LANGUAGES = {
    "ru": "Russian", "de": "German", "fr": "French", "es": "Spanish",
    "it": "Italian", "pt-BR": "Brazilian Portuguese", "pt": "Portuguese",
    "pl": "Polish", "cs": "Czech", "tr": "Turkish", "ja": "Japanese",
    "ko": "Korean", "zh-Hans": "Simplified Chinese", "zh-Hant": "Traditional Chinese",
    "zh-CN": "Simplified Chinese (China)", "zh-TW": "Traditional Chinese (Taiwan)",
    "es-419": "Latin American Spanish", "uk": "Ukrainian", "ar": "Arabic",
}

def culture(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8}){0,3}",value):
        raise ValueError(f"Invalid target culture: {value!r}")
    parts=value.split("-")
    result="-".join([parts[0].lower()]+[
        p.title() if len(p)==4 and p.isalpha() else p.upper() if len(p)==2 and p.isalpha() else p.lower()
        for p in parts[1:]])
    if parts[0].lower()=="en":
        raise ValueError("English is the native source, not a target culture")
    return result

def language_name(value):
    return LANGUAGES.get(culture(value),culture(value))

def csv_language(path):
    """Untagged legacy CSVs are Russian; tagged files must be homogeneous."""
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if "target_language" not in (reader.fieldnames or []):
            return "ru"
        values={culture(r.get("target_language")) for r in reader}
    if len(values)!=1:
        raise ValueError(f"CSV has mixed or missing target languages: {path}")
    return values.pop()

def require_csv_language(path,target):
    if csv_language(path)!=culture(target):
        raise ValueError(f"Target language mismatch: {path}; expected {target}")

def check_glossary(path,target):
    if str(path)!="-":
        require_csv_language(path,target)
