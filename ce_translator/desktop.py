"""Non-UI helpers for the Windows desktop workflow."""
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sqlite3
import zipfile
from uuid import uuid4
from .languages import culture, language_name

MOD_PATH = re.compile(r"(?:^|[\\/])440900[\\/](\d+)[\\/].+\.pak$", re.I)

def load_modlist(path):
    raw = Path(path).read_bytes()
    text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig")
    if Path(path).suffix.lower() == ".json":
        values = json.loads(text)["workshop_ids"]
        if not isinstance(values,list):
            raise ValueError("workshop_ids must be an array")
    else:
        values=[]
        for number,line in enumerate(text.splitlines(),1):
            line=line.strip()
            if not line or line.startswith(("#",";","//")):
                continue
            line=line.removeprefix("*").strip().strip('"')
            match=MOD_PATH.search(line)
            if match:
                values.append(match.group(1))
            elif line.isascii() and line.isdigit():
                values.append(line)
            else:
                raise ValueError(f"Unsupported modlist entry at line {number}: {line}")
    if not values or not all(isinstance(v,str) and v.isascii() and v.isdigit() for v in values):
        raise ValueError("No valid Workshop mod IDs")
    return list(dict.fromkeys(values))

def unique_path(folder, stem, suffix=""):
    folder=Path(folder)
    stamp=datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    # Windows wall-clock resolution may repeat even microsecond timestamps.
    # Retain human-readable dates and add a random identifier for uniqueness.
    return folder / f"{stem}-{stamp}-{uuid4().hex[:12]}{suffix}"

def write_profile(path, ids):
    with Path(path).open("x", encoding="utf-8") as f:
        json.dump({"workshop_ids":ids},f,indent=2)

def readonly_db(path):
    path=Path(path).resolve(strict=True)
    return sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)

def database_stats(path):
    if not Path(path).is_file():
        return [],0
    conn=readonly_db(path)
    try:
        from .memory import connection_language
        connection_language(conn)
        rows=conn.execute("""SELECT mod_id,COUNT(*),SUM(CASE WHEN translation!='' THEN 1 ELSE 0 END)
            FROM strings WHERE active=1 GROUP BY mod_id ORDER BY mod_id""").fetchall()
        archived=conn.execute("SELECT COUNT(*) FROM strings WHERE active=0").fetchone()[0]
        return rows,archived
    finally:
        conn.close()

def backup_db(db, folder):
    db=Path(db)
    if not db.is_file():
        return None
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    dst=unique_path(folder,"translation-backup",".sqlite")
    # SQLite's backup API includes committed WAL data, unlike a raw file copy.
    src=readonly_db(db)
    target=None
    try:
        target=sqlite3.connect(dst)
        src.backup(target)
    except Exception:
        if target is not None:
            target.close()
            target=None
        dst.unlink(missing_ok=True)
        raise
    finally:
        if target is not None:
            target.close()
        src.close()
    return dst

def steam_paths():
    roots=[]
    if os.name=="nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Valve\Steam") as key:
                roots.append(Path(winreg.QueryValueEx(key,"SteamPath")[0]))
        except OSError:
            pass
    roots.append(Path(os.environ.get("ProgramFiles(x86)","C:/Program Files (x86)"))/"Steam")
    libraries=list(roots)
    for root in roots:
        try:
            vdf=(root/"steamapps/libraryfolders.vdf").read_text(encoding="utf-8-sig")
        except OSError:
            continue
        libraries.extend(Path(p.replace("\\\\","\\")) for p in re.findall(r'"path"\s+"([^"]+)"',vdf))
    for root in dict.fromkeys(libraries):
        apps=root/"steamapps"
        workshop=apps/"workshop/content/440900"
        pak=apps/"common/Conan Exiles/ConanSandbox/Content/Paks/pakchunk0-Windows.pak"
        yield workshop,pak

README = """Conan Exiles Enhanced - Russian mod localization
Close the game. In Steam, open Conan Exiles > Manage > Browse local files.
Open ConanSandbox/Content/Localization (create Localization if missing).
Back up any existing Game folder outside the game. Copy the Game folder
from this archive into Localization. Start the game in Russian.
To uninstall, remove only the Game folder installed from this archive and
restore your backup. Never delete unrelated localization files.
This is a client-side community translation, not a server mod.
Coverage and compatibility depend on the exact versions of the mods.
Use only on compatible installations and respect the original mod licenses.
"""

def package_release(game_folder, output, target_language="ru"):
    target=culture(target_language)
    game_folder=Path(game_folder)
    output=Path(output)
    names=tuple(dict.fromkeys(("Game.locmeta","en/Game.locres",f"{target}/Game.locres")))
    for name in names:
        if not (game_folder/name).is_file():
            raise ValueError(f"Missing resource: {name}")
    # Do not silently overwrite an existing archive.
    with output.open("xb") as stream:
        try:
            with zipfile.ZipFile(stream,"w",compression=zipfile.ZIP_DEFLATED) as z:
                for name in names:
                    z.write(game_folder/name,"Game/"+name)
                z.writestr("README.txt",README.replace("Russian",language_name(target)))
        except Exception:
            stream.close()
            output.unlink(missing_ok=True)
            raise
    return output


def prepare_local_oodle(pak, tools, source=None):
    """Reuse an existing local Oodle 9 DLL without overwriting or downloading.
    The upstream loaders look for this exact filename beside their executables.
    Only called by the frozen GUI before archive operations.
    """
    import shutil
    name="oo2core_9_win64.dll"
    targets=list(dict.fromkeys(Path(tool).resolve().parent/name for tool in tools))
    missing=[target for target in targets if not target.is_file()]
    if not missing:
        return None
    if source is not None:
        candidate=Path(source).expanduser().resolve()
        if candidate.name.lower()!=name or not candidate.is_file():
            raise ValueError(f"Select an existing compatible {name} file.")
    else:
        candidate=next((target for target in targets if target.is_file()),None)
        if candidate is None and pak is not None and Path(pak).is_file():
            pak=Path(pak).resolve()
            game=next((p for p in pak.parents if p.name.lower()=="conansandbox"),None)
            if game is not None:
                candidates=sorted((p for p in game.parent.rglob(name) if p.is_file()),
                                  key=lambda p:(len(p.parts),str(p)))
                candidate=next(iter(candidates),None)
    if candidate is None:
        raise ValueError(f"{name} not found. In Project & scan, set Oodle 9 DLL to a compatible local library from your licensed installation or previously working extraction tools. The application does not download this proprietary library.")
    for target in missing:
        # Never replace an already configured library or modify game files.
        try:
            stream=target.open("xb")
        except FileExistsError:
            if not target.is_file():
                raise
            continue
        try:
            with stream, candidate.open("rb") as src:
                shutil.copyfileobj(src,stream)
        except Exception:
            target.unlink(missing_ok=True)
            raise
    return candidate


def create_memory(path, target_language="ru", source_language="en"):
    """Create an empty, valid translation memory without overwriting any file."""
    from .memory import database
    path=Path(path).expanduser().resolve()
    # Reserve the filename exclusively before letting SQLite initialize it.
    with path.open("xb"):
        pass
    try:
        with database(path,create=True,target_language=target_language,source_language=source_language):
            pass
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path
