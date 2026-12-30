"""Side-effect-free availability checks for removable/external content roots."""
from __future__ import annotations

import os
import re
from pathlib import Path


EXTERNAL_PREFIXES = ("/run/media/", "/media/", "/mnt/", "/var/mnt/")
_SKIP_FS = {"proc", "sysfs", "tmpfs", "devtmpfs", "devpts", "cgroup", "cgroup2",
            "overlay", "squashfs", "tracefs", "debugfs", "securityfs", "pstore",
            "mqueue", "hugetlbfs", "configfs", "fusectl", "efivarfs"}


def _decode(value: str) -> str:
    return re.sub(r"\\([0-7]{3})", lambda match: chr(int(match.group(1), 8)), str(value))


def mount_table() -> list[tuple[Path,str,str]]:
    rows=[]
    try:
        for line in Path("/proc/mounts").read_text(errors="ignore").splitlines():
            parts=line.split()
            if len(parts) < 3 or parts[2] in _SKIP_FS:
                continue
            rows.append((Path(_decode(parts[1])),parts[2],_decode(parts[0])))
    except OSError:
        pass
    return rows


def external_mount_root(raw: str | Path) -> Path | None:
    parts=Path(str(raw or "")).expanduser().parts
    if len(parts) >= 4 and parts[:3] == ("/", "run", "media"):
        # SteamOS commonly mounts the SD card directly as /run/media/mmcblk0p1,
        # while udisks layouts use /run/media/<user>/<label>.
        owner_names={"deck","steam","gamer","user",Path.home().name}
        length=5 if len(parts) >= 5 and parts[3] in owner_names else 4
        return Path(*parts[:length])
    if len(parts) >= 3 and parts[:2] == ("/", "media"):
        length=4 if len(parts) >= 4 else 3
        return Path(*parts[:length])
    if len(parts) >= 3 and parts[:2] == ("/", "mnt"):
        return Path(*parts[:3])
    if len(parts) >= 4 and parts[:3] == ("/", "var", "mnt"):
        return Path(*parts[:4])
    return None


def _inside(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def external_path_available(raw: str | Path, home: str | Path | None = None,
                            table: list[tuple[Path,str,str]] | None = None) -> bool:
    """False when an external-looking path is only a stale directory on `/`."""
    if not raw:
        return True
    path=Path(raw).expanduser()
    if external_mount_root(path) is None:
        return True
    try:
        resolved=path.resolve(strict=False)
    except OSError:
        resolved=path
    if home is not None:
        try:
            player_home=Path(home).expanduser().resolve(strict=False)
            if resolved == player_home or _inside(resolved,player_home):
                return True
        except OSError:
            pass
    best=None
    for row in (mount_table() if table is None else table):
        try:
            mount=Path(row[0]).resolve(strict=False)
        except OSError:
            mount=Path(row[0])
        if _inside(resolved,mount) and (best is None or len(str(mount)) > len(str(best))):
            best=mount
    return bool(best and str(best).startswith(EXTERNAL_PREFIXES))


def require_available_content_root(raw: str | Path, home: str | Path | None = None) -> None:
    if not external_path_available(raw,home):
        raise FileNotFoundError("Stockage externe ROMDeck hors ligne ou non monté")


def _read(path: Path) -> str:
    try:
        return path.read_text(errors="ignore").strip()
    except OSError:
        return ""


def disk_kind(device: str, sys_root: str | Path = "/sys", resolve=os.path.realpath, depth: int = 0) -> str:
    """« ssd », « hdd » or « sd » for a block device of /proc/mounts, read in sysfs; '' when unknown (19/12/2026).

    A partition is measured on its disk, a device-mapper volume (LUKS, LVM) on the disk under it. The SD card slot is an
    mmcblk device whose controller says « SD »; an eMMC (« MMC ») is flash storage like an SSD. A loop, zram or network
    filesystem gives ''. Btrfs subvolumes name their real device in /proc/mounts, like any other filesystem."""
    if depth > 4 or not isinstance(device, str) or not device.startswith("/dev/"):
        return ""
    try:
        name = Path(resolve(device)).name
    except (OSError, ValueError):
        name = Path(device).name
    root = Path(sys_root)
    block = root / "class" / "block" / name
    if not name or name.startswith(("loop", "zram", "ram", "nbd")) or not block.exists():
        return ""
    if name.startswith("dm-"):
        try:
            slaves = sorted(os.listdir(block / "slaves"))
        except OSError:
            return ""
        return disk_kind("/dev/" + slaves[0], root, lambda value: value, depth + 1) if slaves else ""
    disk = name
    if (block / "partition").exists():
        try:
            disk = Path(os.path.realpath(block)).parent.name
        except OSError:
            return ""
    if disk.startswith("mmcblk"):
        kind = _read(root / "block" / disk / "device" / "type").upper()
        return "ssd" if kind == "MMC" else "sd"
    rotational = _read(root / "block" / disk / "queue" / "rotational")
    return "hdd" if rotational == "1" else "ssd" if rotational == "0" else ""


def path_device(path: str | Path, table: list[tuple[Path,str,str]]) -> str:
    """The device of the deepest mount holding `path` ('' when none)."""
    try:
        resolved = Path(path).expanduser().resolve(strict=False)
    except OSError:
        resolved = Path(path)
    best = None
    for mount, _filesystem, device in table:
        mount = Path(mount)
        if _inside(resolved, mount) and (best is None or len(str(mount)) > len(str(best[0]))):
            best = (mount, device)
    return best[1] if best else ""


def disk_labels(by_label: str | Path = "/dev/disk/by-label", resolve=os.path.realpath) -> dict[str, str]:
    """Device (resolved) → filesystem label, from /dev/disk/by-label ({} when unreadable)."""
    labels = {}
    try:
        names = os.listdir(by_label)[:256]
    except OSError:
        return labels
    for name in names:
        label = re.sub(r"\\x([0-9a-fA-F]{2})", lambda match: chr(int(match.group(1), 16)), name)
        try:
            labels[resolve(str(Path(by_label) / name))] = label
        except (OSError, ValueError):
            continue
    return labels


def remount_target(old: str | Path, table: list[tuple[Path,str,str]], labels: dict[str, str],
                   exists=os.path.exists, is_dir=os.path.isdir, resolve=os.path.realpath) -> str:
    """Where a recorded folder of an external disk is now, when that disk came back under another mount point (19/12/2026; at boot Steam's automount can take the disk before the system's, under another path). Only when: the
    recorded folder is missing; its old mount point is no longer mounted; exactly one disk of the same label is mounted
    elsewhere; and it holds exactly the same folder. Otherwise '' and nothing changes."""
    old = Path(str(old or ""))
    if not str(old).startswith("/") or exists(str(old)):
        return ""
    root = external_mount_root(old)
    if root is None:
        return ""
    mounts = [(Path(mount), device) for mount, _filesystem, device in table]
    if any(mount == root for mount, _device in mounts):
        return ""  # the disk is still there: the folder really went away
    label = root.name
    found = set()
    for mount, device in mounts:
        if mount == root or not str(mount).startswith(EXTERNAL_PREFIXES):
            continue
        try:
            device_label = labels.get(resolve(device), "") if device.startswith("/dev/") else ""
        except (OSError, ValueError):
            device_label = ""
        if device_label == label or (not device_label and mount.name == label):
            found.add(mount)
    if len(found) != 1:
        return ""
    target = next(iter(found)) / old.relative_to(root)
    return str(target) if is_dir(str(target)) else ""


def storage_candidates(home: str | Path,
                       table: list[tuple[Path,str,str]] | None = None, sys_root: str | Path = "/sys") -> list[dict]:
    """Return existing conventional Emulation layouts suitable for gamepad selection.

    Discovery is deliberately read-only: ROMDeck never creates a directory merely
    because a volume was mounted. EmuDeck's richer settings-based detection remains
    separate and takes precedence in the UI.
    """
    player_home=Path(home).expanduser()
    mounts=mount_table() if table is None else table
    # Audit F-05: RetroDECK (retrodeck/roms, bios, saves) and ES-DE (ROMs) use the same
    # ES-DE folder names as EmuDeck; ES-DE keeps no BIOS or saves folder of its own.
    layouts=(("Emulation","roms","bios","saves",""),
             ("retrodeck","roms","bios","saves","RetroDECK"),
             ("","ROMs","","","ES-DE"))
    roots=[player_home]
    for mount, _filesystem, _device in mounts[:128]:
        mount=Path(mount)
        if str(mount).startswith(EXTERNAL_PREFIXES):
            roots.append(mount)
    result=[];seen=set()
    for layout_base,roms_name,bios_name,saves_name,layout in layouts:
        for root in roots:
            base=root/layout_base if layout_base else root
            roms=base/roms_name
            if not roms.is_dir() or not external_path_available(roms,player_home,mounts):
                continue
            identity=str(roms)
            if identity in seen:
                continue
            seen.add(identity)
            bios=base/bios_name if bios_name else None
            saves=base/saves_name if saves_name else None
            external=external_mount_root(roms) is not None
            label="Stockage externe détecté" if external else "Stockage interne détecté"
            result.append({
                "label":f"{label} · {layout}" if layout else label,
                "base":str(base),"roms":identity,
                "bios":str(bios) if bios is not None and bios.is_dir() else "",
                "saves":str(saves) if saves is not None and saves.is_dir() else "",
                "external":external,"layout":layout or "EmuDeck",
                "disk":disk_kind(path_device(roms,mounts),sys_root),
            })
            if len(result) >= 16:
                return result
    return result
