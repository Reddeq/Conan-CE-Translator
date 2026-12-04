"""Translation language pairs, separate from the native UE culture."""
import csv
import re
from pathlib import Path

LANGUAGES = {
    "en": "English",
    "ru": "Russian", "de": "German", "fr": "French", "es": "Spanish",
    "it": "Italian", "pt-BR": "Brazilian Portuguese", "pt": "Portuguese",
    "pl": "Polish", "cs": "Czech", "tr": "Turkish", "ja": "Japanese",
    "ko": "Korean", "zh-Hans": "Simplified Chinese", "zh-Hant": "Traditional Chinese",
    "zh-CN": "Simplified Chinese (China)", "zh-TW": "Traditional Chinese (Taiwan)",
    "es-419": "Latin American Spanish", "uk": "Ukrainian", "ar": "Arabic",
}

def culture(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8}){0,3}",value):
        raise ValueError(f"Invalid language culture: {value!r}")
    parts=value.split("-")
    result="-".join([parts[0].lower()]+[
        p.title() if len(p)==4 and p.isalpha() else p.upper() if len(p)==2 and p.isalpha() else p.lower()
        for p in parts[1:]])
    return result

def language_name(value):
    return LANGUAGES.get(culture(value),culture(value))

def language_pair(source="en",target="ru"):
    source,target=culture(source),culture(target)
    if source==target:
        raise ValueError("Source and target languages must differ")
    return source,target

def csv_pair(path):
    """Untagged legacy CSVs are English -> Russian."""
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        fields=reader.fieldnames or []
        if not any(k in fields for k in ("source_language","target_language")):
            return "en","ru"
        values={language_pair(r.get("source_language","en"),r.get("target_language","ru")) for r in reader}
    if len(values)!=1:
        raise ValueError(f"CSV has mixed or missing language pairs: {path}")
    return values.pop()

def csv_language(path):
    return csv_pair(path)[1]

def require_csv_language(path,target,source="en"):
    expected=language_pair(source,target)
    if csv_pair(path)!=expected:
        raise ValueError(f"Language pair mismatch: {path}; expected {source} -> {target}")

def check_glossary(path,target,source="en"):
    if str(path)!="-":
        require_csv_language(path,target,source)

def csv_tags(source,target):
    # Retain exact old CSV layout for legacy English -> Russian.
    tags={}
    if source!="en":
        tags["source_language"]=source
    if target!="ru" or source!="en":
        tags["target_language"]=target
    return tags
