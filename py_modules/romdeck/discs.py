"""Multi-disc games: group the discs of one edition and write the `.m3u` playlist.

GameSourceHub 0.1.324 publishes each disc as its own release (`disc.number`, a
`discSetKey` that ignores the per-disc serial; `discCount` is not known). ROMDeck
installs each disc through the normal verified acquisition, then lists the discs
present side by side in `<Title>.m3u`, which DuckStation and the RetroArch disc cores
use to change discs (test machine, 17/11/2026).
"""
from __future__ import annotations
import hashlib
import os
import re
import tempfile
from pathlib import Path

# « (Disc 1) », « (Disc 2 of 3) », « (Disc #2) », and the bare forms some sources publish at the end of a title (24/12/2026:
# « Resident Evil 4 - Disc #1 » and « … Disc #2 » were two games): « - Disc #1 », « Disc 2 », « CD1 », « Disk 2/3 ».
DISC_TAG = re.compile(r"\s*\((?:Disc|Disk|CD)\s*#?\s*(\d{1,2})(?:\s*(?:of|/)\s*\d{1,2})?\)"
                      r"|\s*[-–—:,]?\s*\b(?:Disc|Disk|CD)\s*#?\s*(\d{1,2})(?:\s*(?:of|/)\s*\d{1,2})?(?=\s*(?:[\[(]|$))", re.I)
SERIAL_TAG = re.compile(r"\s*\[[^\]]*\]")
# Consoles whose emulators read an .m3u disc playlist. Not 3DO: Opera 1.0.0 quits at
# once on an .m3u while it boots each disc (test machine, 17/11/2026, Brain Dead 13).
M3U_SYSTEMS = frozenset({"psx", "segacd", "saturn", "pcenginecd", "pcfx"})
DISC_IMAGE_EXTENSIONS = (".chd", ".cue", ".pbp", ".ccd", ".iso", ".toc")
# A CD holds at most 99 tracks (Red Book); a dump with music has one BIN per track. One limit for the download, the
# import, the scan and the removal: a disc accepted by one is never refused by the next.
MAX_CUE_FILES = 99


def disc_number(title: str) -> int:
    match = DISC_TAG.search(str(title or ""))
    return int(match.group(1) or match.group(2)) if match else 0


def disc_base(title: str) -> str:
    """Title without its disc tag and serial brackets (« Night Trap (France) »)."""
    text = DISC_TAG.sub("", str(title or ""))
    text = SERIAL_TAG.sub("", text)
    return " ".join(text.split())


def disc_set_key(title: str) -> str:
    if not disc_number(title):
        return ""
    return hashlib.sha256(disc_base(title).casefold().encode()).hexdigest()[:16]


def disc_sets(releases: list) -> list[dict]:
    """Group a game's releases into editions with several discs."""
    groups: dict[str, dict] = {}
    for release in releases or []:
        if not isinstance(release, dict):
            continue
        title = str(release.get("raw_title") or release.get("display_title") or "")
        number = release.get("disc_number") or disc_number(title)
        key = release.get("disc_set_key") or disc_set_key(title)
        if not number or not key:
            continue
        group = groups.setdefault(key, {"key": key, "title": disc_base(title), "discs": []})
        if all(item["number"] != number for item in group["discs"]):
            group["discs"].append({"number": int(number), "release_id": str(release.get("id") or "")})
    result = []
    for group in groups.values():
        group["discs"].sort(key=lambda item: item["number"])
        numbers = [item["number"] for item in group["discs"]]
        group["count"] = len(numbers)
        # The provider does not know the disc count: a set is only called complete
        # when its numbers run from 1 without a gap; the last disc may still be missing.
        group["contiguous"] = numbers == list(range(1, len(numbers) + 1))
        if len(numbers) >= 2:
            result.append(group)
    return sorted(result, key=lambda item: item["title"].casefold())


def _set_folder(disc: Path) -> Path:
    """Folder that holds the set's playlist. A CUE/BIN bundle is imported into its own
    folder named after the disc (« Game (Disc 1)/Game (Disc 1).cue », test machine 17/11/2026):
    the playlist then sits one level up, next to the disc folders."""
    parent = disc.parent
    if disc_number(parent.name) and disc_base(parent.name) == disc_base(disc.stem):
        return parent.parent
    return parent


def playlist_for(path: str) -> str:
    """Path of the `.m3u` that would list this disc image, or '' when it is not a disc."""
    disc = Path(str(path or ""))
    if disc.suffix.lower() not in DISC_IMAGE_EXTENSIONS or not disc_number(disc.stem):
        return ""
    base = disc_base(disc.stem)
    return str(_set_folder(disc) / (base + ".m3u")) if base else ""


def _disc_images(folder: Path, base: str) -> list[Path]:
    """Disc images of one title in a folder and in its per-disc bundle folders."""
    found = []
    for entry in folder.iterdir():
        if entry.is_symlink():
            continue
        if (entry.is_file() and entry.suffix.lower() in DISC_IMAGE_EXTENSIONS
                and disc_number(entry.stem) and disc_base(entry.stem) == base):
            found.append(entry)
        elif entry.is_dir() and disc_number(entry.name) and disc_base(entry.name) == base:
            for inner in entry.iterdir():
                if (inner.is_file() and not inner.is_symlink()
                        and inner.suffix.lower() in DISC_IMAGE_EXTENSIONS
                        and disc_number(inner.stem) == disc_number(entry.name)):
                    found.append(inner)
    return found


def refresh_playlist(disc_path: Path, system: str, keep_existing: bool = False,
                     create: bool = True) -> Path | None:
    """Write `<Title>.m3u` next to the discs of the same title (two or more).

    ``keep_existing``: after a disc was removed, an existing playlist is rewritten with
    the discs that remain, even a single one, rather than keep listing a missing file.
    ``create=False``: only an existing playlist is rewritten; a removal never makes one
    (the set's playlist may have been uninstalled first)."""
    disc_path = Path(disc_path)
    if system not in M3U_SYSTEMS or not disc_number(disc_path.stem):
        return None
    base = disc_base(disc_path.stem)
    if not base:
        return None
    folder = _set_folder(disc_path)
    discs = _disc_images(folder, base)
    target_existing = (folder / (base + ".m3u")).is_file()
    if not create and not target_existing:
        return None
    if len(discs) < 2 and not (keep_existing and target_existing and discs):
        return None
    # One image per disc number; a .cue wins over its loose tracks and over an .iso.
    preference = {ext: index for index, ext in enumerate(DISC_IMAGE_EXTENSIONS)}
    chosen: dict[int, Path] = {}
    for entry in sorted(discs, key=lambda item: preference.get(item.suffix.lower(), 99)):
        chosen.setdefault(disc_number(entry.stem), entry)
    lines = [chosen[number].relative_to(folder).as_posix() for number in sorted(chosen)]
    target = folder / (base + ".m3u")
    if target.is_symlink():
        return None
    content = "\n".join(lines) + "\n"
    if target.exists():
        try:
            if target.read_text(encoding="utf-8") == content:
                return target
        except (OSError, UnicodeError):
            return None
    descriptor, temporary = tempfile.mkstemp(dir=folder, prefix=".m3u-")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(content)
        os.chmod(temporary, 0o644)
        os.replace(temporary, target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return target


# Floppy games shipped as one archive of disks (« Alien Breed 3D (Europe) (AGA) (Disk 1).ipf »,
# « … (Disk 2).ipf », GameSourceHub 0.1.347, 18/11/2026). The whole set is installed in one
# folder with a `.m3u` that lists the disks; PUAE reads it and Amiberry gets a disk swapper.
FLOPPY_SET_SYSTEMS = frozenset({"amiga", "amiga600", "amiga1200"})
FLOPPY_EXTENSIONS = (".adf", ".adz", ".ipf", ".dms", ".fdi")
SAFE_DISK_NAME = re.compile(r"[^/\\\x00-\x1f]{1,200}")
# Floppy sets are numbered (« (Disk 1) ») or lettered (« 1869 … (AGA) (Disk A) » to
# « (Disk D) », test machine, 19/11/2026). Letters are read for floppies only, never for discs.
FLOPPY_TAG = re.compile(r"\s*\(Disk\s*(\d{1,2}|[A-H])(?:\s*of\s*\d{1,2})?\)", re.I)


def floppy_number(stem: str) -> int:
    match = FLOPPY_TAG.search(str(stem or ""))
    if not match: return 0
    value = match.group(1)
    return int(value) if value.isdigit() else ord(value.upper()) - ord("A") + 1


def floppy_base(stem: str) -> str:
    return " ".join(SERIAL_TAG.sub("", FLOPPY_TAG.sub("", str(stem or ""))).split())


def floppy_set(names: list[str]) -> list[str]:
    """The disks of one complete set (1..N, same title), in order; [] otherwise."""
    disks = [name for name in names if Path(name).suffix.lower() in FLOPPY_EXTENSIONS]
    if not 2 <= len(disks) <= 8 or len(disks) != len(names):
        return []
    bases = {floppy_base(Path(name).stem) for name in disks}
    numbers = sorted(floppy_number(Path(name).stem) for name in disks)
    if len(bases) != 1 or "" in bases or numbers != list(range(1, len(disks) + 1)):
        return []
    return sorted(disks, key=lambda name: floppy_number(Path(name).stem))


def floppy_playlist_name(disks: list[str]) -> str:
    return floppy_base(Path(disks[0]).stem) + ".m3u" if disks else ""


def read_playlist(path: Path, limit: int = 16) -> list[str]:
    """Plain names listed by a small `.m3u` next to it; [] for anything else."""
    try:
        path = Path(path)
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 8192:
            return []
        lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
    except (OSError, UnicodeError):
        return []
    names = [line for line in lines if line and not line.startswith("#")]
    if not names or len(names) > limit:
        return []
    if any(not SAFE_DISK_NAME.fullmatch(name) or name in (".", "..") for name in names):
        return []
    return names


def playlist_paths(path: Path, limit: int = 16) -> list[Path]:
    """Files a `.m3u` lists, next to it or in a sub-folder of its folder, in order (25/12/2026).

    EmuDeck and ES-DE keep the discs of a set out of sight in a sub-folder (« Game.m3u » listing
    « .hidden/Game (Disc 2).chd »): those discs were listed as games of their own. Entries are relative,
    at most three levels deep, never absolute nor going up; a listed file that does not exist is left out.
    [] for anything that is not a small playlist."""
    path = Path(path)
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 8192:
            return []
        lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
    except (OSError, UnicodeError):
        return []
    names = [line.replace("\\", "/") for line in lines if line and not line.startswith("#")]
    if not names or len(names) > limit:
        return []
    found = []
    for name in names:
        relative = Path(name)
        if (relative.is_absolute() or not 1 <= len(relative.parts) <= 3
                or any(part in (".", "..") or not SAFE_DISK_NAME.fullmatch(part) for part in relative.parts)):
            return []
        entry = path.parent / relative
        try:
            if entry.is_symlink() or not entry.is_file():
                continue
        except OSError:
            continue
        found.append(entry)
    return found
