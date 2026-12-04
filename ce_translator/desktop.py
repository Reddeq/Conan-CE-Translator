"""Non-UI helpers for the Windows desktop workflow."""
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sqlite3
import zipfile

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
    return folder / f"{stem}-{stamp}{suffix}"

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
        if conn.execute("PRAGMA user_version").fetchone()[0]!=1:
            raise ValueError("Unsupported translation memory schema")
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

def package_release(game_folder, output):
    game_folder=Path(game_folder)
    output=Path(output)
    names=("Game.locmeta","en/Game.locres","ru/Game.locres")
    for name in names:
        if not (game_folder/name).is_file():
            raise ValueError(f"Missing resource: {name}")
    # Do not silently overwrite an existing archive.
    with output.open("xb") as stream:
        try:
            with zipfile.ZipFile(stream,"w",compression=zipfile.ZIP_DEFLATED) as z:
                for name in names:
                    z.write(game_folder/name,"Game/"+name)
                z.writestr("README.txt",README)
        except Exception:
            stream.close()
            output.unlink(missing_ok=True)
            raise
    return output


def prepare_local_oodle(pak, tools):
    """Use a locally installed Oodle 9 DLL, never download one ourselves.
    The upstream loaders look for this exact filename beside their executables.
    Only called by the frozen GUI before archive operations.
    """
    import shutil
    name="oo2core_9_win64.dll"
    missing=[Path(tool).resolve().parent/name for tool in tools
             if not (Path(tool).resolve().parent/name).is_file()]
    if not missing:
        return
    if pak is None or not Path(pak).is_file():
        raise ValueError("Select the base game PAK to locate the installed Oodle 9 DLL.")
    pak=Path(pak).resolve()
    # Restrict searching to the selected game's installation, not an entire drive.
    game=next((p for p in pak.parents if p.name.lower()=="conansandbox"),None)
    if game is None:
        raise ValueError("Base PAK must be inside the installed ConanSandbox folder.")
    candidates=sorted(game.parent.rglob(name),key=lambda p:(len(p.parts),str(p)))
    if not candidates:
        raise ValueError(f"{name} not found in the selected game. Use a compatible local Oodle 9 library beside repak.exe and retoc.exe; do not download DLLs from unknown sources.")
    for target in dict.fromkeys(missing):
        # Never replace an already configured library or modify the game.
        if not target.exists():
            shutil.copyfile(candidates[0],target)

def create_memory(path):
    """Create an empty, valid translation memory without overwriting any file."""
    from .memory import database
    path=Path(path).expanduser().resolve()
    # Reserve the filename exclusively before letting SQLite initialize it.
    with path.open("xb"):
        pass
    try:
        with database(path,create=True):
            pass
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path
