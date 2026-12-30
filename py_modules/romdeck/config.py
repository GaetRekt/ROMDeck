from __future__ import annotations
import json
import os
import threading
from pathlib import Path
from typing import Any
from .path_policy import require_safe_content_root

DEFAULTS = {
    "rom_roots": [],
    "install_root": "",
    "bios_roots": [],
    "save_roots": [],
    "catalog_url": "",
    "catalog_refresh_seconds": 3600,
    "preferred_emulators": {},
    "safe_remote_domains": [],
    "artwork_cache_max_mb": 512,
    "scan_hash_limit_mb": 16,
    # Temporary downloads (archives, extraction, resumes); empty = ROMDeck's data folder.
    "download_root": "",
    # 17/11/2026: once installed, keep only what the game needs.
    "keep_downloads_after_install": False,
    # Where games launched by ROMDeck save with RetroArch; empty = RetroArch's own setting.
    "retroarch_save_root": "",
    # Audit R-14/R-15 (18/11/2026): Steam integrations, off until the player turns them on.
    "steam_collections": False,
    # 29/11/2026: console games in Steam could carry a capsule in their console's box (600 × 900). Console debate on the
    # test console, 12/12/2026 (DIR-02): off by default, the console's home shows the games' own art; the box stays a choice.
    "steam_box_art": False,
    "steam_box_art_default_applied": True,
    # 21/11/2026 (evening): « ROMDeck Store » in Steam's menu like « GameDeck Store », so on by default.
    "steam_menu_entry": True,
    "steam_menu_entry_default_applied": True,
    # (21/11/2026): look for a new release every 6 h and tell once per version.
    "plugin_update_auto_check": True,
    # 21/11/2026 (test console pass): an acquired game had no Steam shortcut; the consent now includes it.
    "steam_shortcut_after_acquisition": True,
    # Audit G-04: box art from thumbnails.libretro.com for games without a catalogue entry.
    "fallback_covers": False,
    # Audit F-11: hide Discover; ROMDeck then manages local games only.
    "library_only": False,
    # 30/11/2026: prerequisites installed automatically whatever the system. Official portable
    # builds are used when Flatpak is missing; on, they come first even when Flatpak works.
    "portable_emulators": False,
    # 30/11/2026: emulators always up to date. ROMDeck's portable builds and the
    # user's Flathub emulators are updated by themselves (checked every 6 h, never during a game).
    "emulators_auto_update": True,
    # Audit (08/12/2026: kept automatic): when ROMDeck looks for new emulator versions by itself.
    # « startup »: at ROMDeck's start, then every 6 h (the behaviour before this setting); « daily »: at most once a
    # day; « never »: only when the player asks. A setting file from before it keeps what it did (Settings.__init__).
    "emulators_update_frequency": "startup",
    # Audit F-10: RetroArch rendering per console (sharp, smooth, crt); absent = untouched.
    "render_profiles": {},
    # 23/11/2026: the name shown to the others in every emulator's room (RetroArch, Dolphin, Eden, Azahar,
    # PPSSPP); empty = the Steam name.
    "netplay_nickname": "",
    # test console, 23/11/2026: with an Xbox-labelled pad, Switch, 3DS and DS games read their A where the pad says B
    # (« A » went back to the title screen in Mario Kart 8 Deluxe). « label »: the pad's A is the console's A;
    # « position »: the console's layout, A on the east button. Applied to Eden, Azahar and melonDS when the player
    # has not swapped the buttons for the game.
    "nintendo_buttons": "label",
    # 23/11/2026: RetroArch's menu with « Select + Start » in ROMDeck's games (when the player has no combination).
    "retroarch_menu_combo": True,
    # 24/11/2026: the same picture on every console in ROMDeck's RetroArch games (the game's shape,
    # no decorative frame, per-core overrides skipped); off = RetroArch and its overrides decide.
    "retroarch_uniform_image": True,
    # test console measure, 24/11/2026: with the image made uniform, the consoles of a 4:3 television all in 4:3.
    "retroarch_tv_4x3": True,
    # Console review, 12/12/2026, point 2: the saves of ROMDeck's games declared to Ludusavi (custom games, « extend »).
    "ludusavi_saves": True,
}

EMULATOR_UPDATE_FREQUENCIES = ("startup", "daily", "never")
PATH_KEYS = ("rom_roots", "bios_roots", "save_roots", "install_root", "download_root", "retroarch_save_root")


def require_usable_path(path: str) -> None:
    """Linux limits: 255 bytes per name, 4095 per path; and a name the interface can show.
    A longer name made mkdir fail with a raw OSError (lot 3, 19/11/2026)."""
    try: raw = path.encode("utf-8")
    except UnicodeEncodeError: raise ValueError("Chemin trop long ou nom illisible") from None
    if len(raw) > 4095 or any(len(part) > 255 for part in raw.split(b"/")):
        raise ValueError("Chemin trop long ou nom illisible")


class Settings:
    def __init__(self, path: Path, home: Path | None = None):
        self.path = Path(path)
        self.home = Path(home or Path.home())
        self.lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = dict(DEFAULTS)
        if self.path.exists():
            try:
                obj = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(obj, dict):
                    self.data.update({k: v for k, v in obj.items() if k in DEFAULTS and type(v) == type(DEFAULTS[k])})
                    # Installs from before 21/11 saved « off » (the old default): turned on once; a later
                    # « off » chosen in Settings is kept.
                    if "steam_menu_entry_default_applied" not in obj:
                        self.data["steam_menu_entry"] = True
                        self.data["steam_menu_entry_default_applied"] = True
                    # DIR-02 (13/12/2026): the box was on by default until then, so a saved « on » is the old default: turned
                    # off once; an « on » chosen in Settings afterwards is kept.
                    if "steam_box_art_default_applied" not in obj:
                        self.data["steam_box_art"] = False
                        self.data["steam_box_art_default_applied"] = True
                    # before the frequency existed, « off » meant no look at all: it becomes « never », so
                    # the player who turned the updates off sees no new check; « on » keeps « startup » (same cadence).
                    if "emulators_update_frequency" not in obj and obj.get("emulators_auto_update") is False:
                        self.data["emulators_update_frequency"] = "never"
                    if self.data.get("emulators_update_frequency") not in EMULATOR_UPDATE_FREQUENCIES:
                        self.data["emulators_update_frequency"] = "startup"
            except (json.JSONDecodeError, OSError):
                pass

    def _validate(self, key: str, value: Any):
        if key not in DEFAULTS or type(value) != type(DEFAULTS[key]):
            raise ValueError("Invalid setting")
        if key == "catalog_url" and value and not value.startswith("https://"):
            raise ValueError("The catalog URL must use HTTPS")
        if key in PATH_KEYS:
            for path in (value if isinstance(value, list) else [value]):
                if isinstance(path, str) and path: require_usable_path(path)
        if key in ("rom_roots", "bios_roots", "save_roots"):
            if len(value) > 32 or any(not isinstance(p, str) or not p.startswith("/") for p in value):
                raise ValueError("Absolute path list required")
            for path in value:
                require_safe_content_root(path, self.home)
        if key == "render_profiles":
            if len(value) > 256 or any(not isinstance(k, str) or len(k) > 40 or v not in ("sharp", "smooth", "crt")
                                       for k, v in value.items()):
                raise ValueError("Invalid rendering")
        if key == "install_root" and value and not value.startswith("/"):
            raise ValueError("Absolute install root required")
        if key == "install_root" and value:
            require_safe_content_root(value, self.home)
        if key == "download_root" and value:
            if not value.startswith("/") or any(char in value for char in "\n\r\x00"):
                raise ValueError("Absolute download folder required")
            require_safe_content_root(value, self.home)
            if not Path(value).is_dir() or not os.access(value, os.W_OK):
                raise ValueError("Le dossier de téléchargement doit exister et être accessible en écriture")
        if key == "retroarch_save_root" and value:
            # Also passed as a Flatpak --filesystem grant: no ';' (list) nor ':' (mode).
            if not value.startswith("/") or any(char in value for char in '"\n\r\x00;:='):
                raise ValueError("Absolute save folder required")
            require_safe_content_root(value, self.home)
        if key == "catalog_refresh_seconds" and not 60 <= value <= 86400:
            raise ValueError("Refresh must be between 60 seconds and 1 day")
        # Bounds shown by the sliders of Settings › Advanced (audit O-01).
        if key == "artwork_cache_max_mb" and not 64 <= value <= 4096:
            raise ValueError("Le cache des images doit être entre 64 Mo et 4 Go")
        if key == "scan_hash_limit_mb" and not 1 <= value <= 1024:
            raise ValueError("La limite d’empreinte doit être entre 1 Mo et 1 Go")
        if key == "emulators_update_frequency" and value not in EMULATOR_UPDATE_FREQUENCIES:
            raise ValueError("Fréquence de mise à jour des émulateurs inconnue")
        if key == "nintendo_buttons" and value not in ("label", "position"):
            raise ValueError("Disposition des boutons Nintendo inconnue")
        if key == "netplay_nickname":
            if len(value) > 24 or any(ord(char) < 32 or char in '"\\=' for char in value):
                raise ValueError("Pseudo de 24 caractères au plus, sans guillemet ni caractère de contrôle")
        if key == "safe_remote_domains":
            if any(not isinstance(d, str) or not d or "/" in d for d in value):
                raise ValueError("Use host names only")

    def update(self, values: dict[str, Any]):
        if not isinstance(values, dict) or not values or len(values) > len(DEFAULTS):
            raise ValueError("Invalid settings update")
        with self.lock:
            for key,value in values.items():
                self._validate(key,value)
            previous=dict(self.data)
            self.data.update(values)
            try:
                self.save()
            except BaseException:
                self.data=previous
                raise
        return {key:self.data[key] for key in values}

    def set(self, key: str, value: Any):
        self.update({key:value})

    def save(self):
        with self.lock:
            temp = self.path.with_suffix(".tmp")
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(self.data, f, indent=2, ensure_ascii=False)
                    f.flush(); os.fsync(f.fileno())
                os.replace(temp, self.path)
            except BaseException:
                try: os.unlink(temp)
                except OSError: pass
                raise
