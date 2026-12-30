"""Allowlisted Flatpak emulator installation with explicit preview and verification."""
from __future__ import annotations
import json

import os, re, shlex
import pwd
import hashlib
import shutil
import subprocess
import tarfile
import tempfile
import time
from pathlib import Path

from .switch_firmware import firmware_ncas as switch_firmware_ncas, firmware_present as switch_firmware_present
from .emulators import AUTO_ARGS, FLATPAK_APPS, installed_emulators
from .download import download_file
from .publish import publish
from .installer import within
from . import owned_processes
from .systems import SYSTEMS
from .bios import valid_prod_keys
from .kyty import ps5_apu
from .lichii import ensure_config as ensure_lichii_config

FLATHUB_REPOSITORY = "https://flathub.org/repo/flathub.flatpakrepo"

# Reviewed official portable builds for emulators that do not publish a
# maintained Flathub application.  Every update is a new immutable manifest;
# ROMDeck never follows a moving "latest" binary at install time.
PORTABLE_APPS = {
    "eden": {
        "version": "nightly-1848b23121",
        "app_id": "Eden.AppImage",
        "filename": "Eden.AppImage",
        "url": "https://nightly.eden-emu.dev/v1794611026.1848b23121/Eden-Linux-1848b23121-amd64-gcc-standard.AppImage",
        # stable.eden-emu.dev: Eden's stable releases, taken by the update check once published after this build
        # (emulator_updates.upstream_release, 02/12/2026).
        "allowed_hosts": ["nightly.eden-emu.dev", "stable.eden-emu.dev"],
        "built_at": 1794611026,
        "size": 70724839,
        "sha256": "8b468daf720c42951646bab5736343779cd28e283b7d724b02993b85c6037f16",
        "previous_sha256": (
            "2003a408753b9663a3cb72080085df7fe5f09b7825f542c1a01ad123bdb7c8e2",
        ),
        "source": "Eden officiel",
        # This immutable nightly contains the upstream Mario Strikers/VP9 fix
        # merged after 0.2.1. The generic amd64 GCC build runs on the test machine while
        # the Steam Deck PGO image is AMD/Zen-specific and SIGILLs on its Intel CPU.
        "variant": "amd64 GCC standard (correctif vidéo Mario Strikers)",
        "label": "Eden", "appdir": "Eden.AppDir", "frontend": "shared/bin/eden",
    },
    # Vita3K is not on Flathub. Vita3K-builds publishes one immutable release per build
    # (the main repository only has the moving « continuous » tag). Same sharun layout
    # as Eden; once extracted, its self-updater hook is inactive (no $APPIMAGE).
    "vita3k": {
        "version": "build-4377",
        "app_id": "Vita3K.AppImage",
        "filename": "Vita3K.AppImage",
        "url": "https://github.com/Vita3K/Vita3K-builds/releases/download/4377/Vita3K-x86_64.AppImage",
        "allowed_hosts": ["github.com"],
        "size": 89794395,
        "sha256": "de1ddd4b5ae61a0f4f92f153dc4fa9752239a7a48c7ffcee663c84e932a09db2",
        "previous_sha256": (),
        "source": "Vita3K officiel",
        "variant": "x86_64, build 4377 (17/11/2026)",
        "label": "Vita3K", "appdir": "Vita3K.AppDir", "frontend": "shared/bin/Vita3K",
    },
    # Xenia Canary (Xbox 360) is not on Flathub. xenia-canary-releases publishes one tag per
    # build with a Linux tarball whose SHA-256 GitHub records (test machine, 20/11/2026: every
    # library found, Vulkan on the RTX 2070). Only the one executable is taken from it.
    "xenia": {
        "version": "02d2cb5",
        "app_id": "Xenia.tar.xz",
        "filename": "xenia_canary_linux.tar.xz",
        "url": "https://github.com/xenia-canary/xenia-canary-releases/releases/download/02d2cb5/xenia_canary_linux.tar_.xz",
        "allowed_hosts": ["github.com"],
        "size": 3462192,
        "sha256": "5ac3bcd35430dc406cc79cb403dc326341514a5e3c19e118a37386dc46f4e6c1",
        "previous_sha256": (),
        "source": "Xenia Canary officiel",
        "variant": "Linux x86_64, build 02d2cb5 (24/03/2026)",
        "label": "Xenia", "appdir": "Xenia.AppDir", "frontend": "xenia_canary",
        "archive": "tar.xz", "member": "build/bin/Linux/Release/xenia_canary",
    },
    # Lichii BC-250 (29/11/2026: offered and installed when the BC-250 chip is detected): lethevimlet's
    # fork of Lichii (itself an Eden fork) tuned for the BC-250's GPU. GPL-3.0. Release v21 is a self-contained tree
    # (usr/bin/lichii, its libraries in usr/lib through $ORIGIN/../lib); the upstream installer's container, Steam
    # shortcuts and system settings (CMOS, swap, zram, kernel) are not used. Keys and firmware stay where Eden keeps them,
    # ~/.local/share/eden (its tools/bc250-install.sh). Offered only on the BC-250 chip.
    "lichii": {
        "version": "v21",
        "app_id": "LichiiBC250.tar.gz",
        "filename": "lichii-bc250-v21-linux-x86_64.tar.gz",
        "url": "https://github.com/lethevimlet/lichii-bc250/releases/download/v21/lichii-bc250-v21-linux-x86_64.tar.gz",
        "allowed_hosts": ["github.com"],
        "size": 155898497,
        "sha256": "364eb973d1f0e11a773d87abdef52c59bfd07c6423d1f72cea935b4f9c0ba2ff",
        "previous_sha256": (),
        "source": "Lichii BC-250 (lethevimlet, GPL-3.0)",
        "variant": "pour la carte BC-250, v21 (21/11/2026, commit 11e61b6471) ; partage les réglages, clés et firmware d’Eden",
        "label": "Lichii BC-250", "appdir": "LichiiBC250.AppDir", "frontend": "usr/bin/lichii",
        "archive": "tar.gz-tree", "prefix": "lichii-bc250/", "keep": ("usr/", "LICENSE.txt", "VERSION"),
        "bc250_only": True,
    },
}

# Official portable builds of emulators that ROMDeck otherwise installs from Flathub (30/11/2026:
# the prerequisites installed automatically whatever the system). They make
# ROMDeck independent of the host: no Flatpak, no package manager, no root, like GameDeck's pinned tools.
# Each entry is one immutable release asset; size and SHA-256 were computed from the download on
# 30/11/2026 and match the digest GitHub publishes for the asset (mGBA 0.10.5 has no published digest;
# its size matches). They are used when Flatpak is missing, or when the player prefers portable builds.
# The executable inside is found at install time (« frontend »: None) when the image is DwarFS and could
# not be listed beforehand (PPSSPP). The downloaded image is named « romdeck-… » so it never meets a file
# EmuDeck downloads into ~/Applications (Cemu.AppImage, xemu.AppImage…).
_GITHUB=["github.com","objects.githubusercontent.com","release-assets.githubusercontent.com"]
FLATPAK_ALTERNATIVES = {
    "ppsspp": {
        "version": "1.20.4", "app_id": "PPSSPP.AppImage", "filename": "romdeck-PPSSPP.AppImage",
        "url": "https://github.com/hrydgard/ppsspp/releases/download/v1.20.4/PPSSPP-v1.20.4-anylinux-x86_64.AppImage",
        "allowed_hosts": _GITHUB, "size": 50689748,
        "sha256": "661c098e6b7f7610171a57b7c533ce8bba6f2312b71e76d61e850461973eba21",
        "previous_sha256": (), "source": "PPSSPP officiel", "variant": "x86_64, v1.20.4 (16/05/2026)",
        "label": "PPSSPP", "appdir": "PPSSPP.AppDir", "frontend": None,
    },
    "pcsx2": {
        "version": "2.8.2", "app_id": "PCSX2.AppImage", "filename": "romdeck-PCSX2.AppImage",
        "url": "https://github.com/PCSX2/pcsx2/releases/download/v2.8.2/pcsx2-v2.8.2-linux-appimage-x64-Qt.AppImage",
        "allowed_hosts": _GITHUB, "size": 60119544,
        "sha256": "0c46bb6a88aa2782b10853a7b07cf3387ba99cbef2b966372cd2315b8571abea",
        "previous_sha256": (), "source": "PCSX2 officiel", "variant": "x86_64, v2.8.2 stable (04/09/2026)",
        "label": "PCSX2", "appdir": "PCSX2.AppDir", "frontend": "usr/bin/pcsx2-qt",
    },
    "azahar": {
        "version": "2127.1", "app_id": "Azahar.AppImage", "filename": "romdeck-Azahar.AppImage",
        "url": "https://github.com/azahar-emu/azahar/releases/download/2127.1/azahar.AppImage",
        "allowed_hosts": _GITHUB, "size": 135604728,
        "sha256": "da8c528b4af8a992a32e9dc1f388ba9a796b2d7fc481c53bd39533e049e099d1",
        "previous_sha256": (), "source": "Azahar officiel", "variant": "x86_64, 2127.1 (29/11/2026)",
        "label": "Azahar", "appdir": "Azahar.AppDir", "frontend": "usr/bin/azahar",
    },
    "mgba": {
        "version": "0.10.5", "app_id": "mGBA.AppImage", "filename": "romdeck-mGBA.AppImage",
        "url": "https://github.com/mgba-emu/mgba/releases/download/0.10.5/mGBA-0.10.5-appimage-x64.appimage",
        "allowed_hosts": _GITHUB, "size": 25208000,
        "sha256": "fdf0a5c1588e1606c38315735cf48a9f9dca3573f32a3947ebc956f8297e85cd",
        "previous_sha256": (), "source": "mGBA officiel", "variant": "x86_64, 0.10.5 (09/03/2025)",
        "label": "mGBA", "appdir": "mGBA.AppDir", "frontend": "usr/bin/mgba-qt",
    },
    "cemu": {
        "version": "2.6", "app_id": "Cemu.AppImage", "filename": "romdeck-Cemu.AppImage",
        "url": "https://github.com/cemu-project/Cemu/releases/download/v2.6/Cemu-2.6-x86_64.AppImage",
        "allowed_hosts": _GITHUB, "size": 61423960,
        "sha256": "0c20c4aeb800bb13d9bab9474ef45a6f8fcde6402cad9b32ac2a1bbd03186313",
        "previous_sha256": (), "source": "Cemu officiel", "variant": "x86_64, v2.6 (06/02/2025)",
        "label": "Cemu", "appdir": "Cemu.AppDir", "frontend": "usr/bin/Cemu",
    },
    "xemu": {
        "version": "0.8.139", "app_id": "xemu.AppImage", "filename": "romdeck-xemu.AppImage",
        "url": "https://github.com/xemu-project/xemu/releases/download/v0.8.139/xemu-0.8.139-x86_64.AppImage",
        "allowed_hosts": _GITHUB, "size": 17971704,
        "sha256": "220282aacf09b30b35c55ba900a774fb6940c70deca1408bc70a4c9cc67c322f",
        "previous_sha256": (), "source": "xemu officiel", "variant": "x86_64, v0.8.139 (21/10/2026)",
        "label": "xemu", "appdir": "xemu.AppDir", "frontend": "usr/bin/xemu",
    },
    "flycast": {
        "version": "2.7", "app_id": "Flycast.AppImage", "filename": "romdeck-Flycast.AppImage",
        "url": "https://github.com/flyinghead/flycast/releases/download/v2.7/flycast-x86_64-2.7.AppImage",
        "allowed_hosts": _GITHUB, "size": 20396536,
        "sha256": "5b9f8a636a6acb8446bc78fe96650d8cb8233ac9f8ce69665dab3f39a1cbaae1",
        "previous_sha256": (), "source": "Flycast officiel", "variant": "x86_64, v2.7 (19/08/2026)",
        "label": "Flycast", "appdir": "Flycast.AppDir", "frontend": "usr/bin/flycast",
    },
    # RetroArch (30/11/2026): the libretro buildbot's stable archive, which holds the AppImage and RetroArch's own
    # configuration folders (retroarch_portable.py). The archive is pinned by the SHA-256 measured on 30/11/2026
    # (buildbot publishes none; file dated 20/11/2025); « size »/« sha256 » are the AppImage's inside it.
    "retroarch": {
        "version": "1.22.2", "app_id": "RetroArch.AppImage", "filename": "romdeck-RetroArch.AppImage",
        "url": "https://buildbot.libretro.com/stable/1.22.2/linux/x86_64/RetroArch.7z",
        "allowed_hosts": ["buildbot.libretro.com"],
        "archive": "7z-appimage", "archive_size": 179361448,
        "archive_sha256": "7d62da9a21397d6e1b9490785cedbeafd262781b50115076736fbe8a77ef30e9",
        "member": "RetroArch-Linux-x86_64/RetroArch-Linux-x86_64.AppImage",
        "size": 10390008, "sha256": "794b0f65d4efa918e2ad05cac34b444a4f3207ed6c74834b7c14eb5fb15e1cc4",
        "previous_sha256": (), "source": "RetroArch officiel (buildbot libretro)",
        "variant": "x86_64, 1.22.2 stable ; menus et profils de manettes de RetroArch compris",
        "label": "RetroArch", "appdir": "RetroArch.AppDir", "frontend": "usr/bin/retroarch",
    },
    # melonDS (30/11/2026): its Linux AppImage is published inside a ZIP; the ZIP's digest is GitHub's, the
    # AppImage's was measured from it. Squashfs, usr/bin/melonDS.
    "melonDS": {
        "version": "1.1", "app_id": "melonDS.AppImage", "filename": "romdeck-melonDS.AppImage",
        "url": "https://github.com/melonDS-emu/melonDS/releases/download/1.1/melonDS-1.1-appimage-x86_64.zip",
        "allowed_hosts": _GITHUB,
        "archive": "zip-appimage", "archive_size": 34289284,
        "archive_sha256": "bf377420a2e95f2cd2cdda17d5372b51c2534f858b038db9ec6d129554875124",
        "member_pattern": r"melonDS[^/]*x86_64\.AppImage",
        "size": 34871800, "sha256": "4a4537da65d4251309b4a2b92bff05994b2d54bbdf6104841875a518beb3449b",
        "previous_sha256": (), "source": "melonDS officiel", "variant": "x86_64, 1.1 (18/11/2025)",
        "label": "melonDS", "appdir": "melonDS.AppDir", "frontend": "usr/bin/melonDS",
    },
    # Gopher64 (30/11/2026): one Linux executable per release (Rust; needs only libstdc++, libgcc, fontconfig and
    # libc from the system, read in its ELF header). ROMDeck puts it in an AppDir with its own AppRun, like Xenia.
    "gopher64": {
        "version": "1.2.4", "app_id": "Gopher64", "filename": "romdeck-gopher64",
        "url": "https://github.com/gopher64/gopher64/releases/download/v1.2.4/gopher64-linux-x86_64",
        "allowed_hosts": _GITHUB, "archive": "binary", "size": 60960792,
        "sha256": "d8d342936d5178ec9eccf7e9d793ae11b8fae57c9b98481d65cc3542901d9ab3",
        "previous_sha256": (), "source": "Gopher64 officiel", "variant": "x86_64, v1.2.4 (28/11/2026)",
        "label": "Gopher64", "appdir": "Gopher64.AppDir", "frontend": "usr/bin/gopher64",
    },
    # 01/12/2026: as many emulators as possible installed by ROMDeck. « latest »: no pinned version; the
    # preview reads the newest stable GitHub release (emulator_updates.GITHUB_SOURCES) and the image is taken only with
    # the SHA-256 GitHub publishes for it. Read on 01/12/2026: DuckStation's « latest » release is replaced at each
    # build (the author's Linux format, CC BY-NC-ND: unmodified copies may be redistributed; ROMDeck only downloads the
    # official file), RPCS3 publishes one release per build, RMG, Amiberry and Mesen one per version.
    "duckstation": {"latest": True, "run_appimage": True, "app_id": "DuckStation.AppImage", "filename": "romdeck-DuckStation.AppImage",
        "allowed_hosts": _GITHUB, "previous_sha256": (), "source": "DuckStation officiel",
        "label": "DuckStation", "appdir": "DuckStation.AppDir", "frontend": None},
    "rpcs3": {"latest": True, "app_id": "RPCS3.AppImage", "filename": "romdeck-RPCS3.AppImage",
        "allowed_hosts": _GITHUB, "previous_sha256": (), "source": "RPCS3 officiel",
        "label": "RPCS3", "appdir": "RPCS3.AppDir", "frontend": None},
    # 02/12/2026: Atari800 publishes an x86_64 AppImage with its
    # SHA-256 on GitHub; it carries the Altirra OS and BASIC replacements, so no Atari ROM is needed to start a game.
    "atari800": {"latest": True, "app_id": "Atari800.AppImage", "filename": "romdeck-Atari800.AppImage",
        "allowed_hosts": _GITHUB, "previous_sha256": (), "source": "Atari800 officiel",
        "label": "Atari800", "appdir": "Atari800.AppDir", "frontend": None},
    "rmg": {"latest": True, "app_id": "RMG.AppImage", "filename": "romdeck-RMG.AppImage",
        "allowed_hosts": _GITHUB, "previous_sha256": (), "source": "Rosalie's Mupen GUI officiel",
        "label": "RMG", "appdir": "RMG.AppDir", "frontend": None},
    "amiberry": {"latest": True, "app_id": "Amiberry.AppImage", "filename": "romdeck-Amiberry.AppImage",
        "allowed_hosts": _GITHUB, "previous_sha256": (), "source": "Amiberry officiel",
        "label": "Amiberry", "appdir": "Amiberry.AppDir", "frontend": None},
    # Mesen 2: one Linux executable inside the release ZIP (ELF, 83 MB, read on 01/12/2026).
    "mesen": {"latest": True, "app_id": "Mesen", "filename": "romdeck-mesen", "archive": "zip-binary",
        "member_pattern": r"Mesen", "allowed_hosts": _GITHUB, "previous_sha256": (), "source": "MesenCE officiel (nesdev-org)",
        "label": "Mesen", "appdir": "Mesen.AppDir", "frontend": "usr/bin/Mesen"},
    # Release trees (01/12/2026): only the kept part is unpacked under the AppDir (_extract_tree), the top folder (it
    # carries the version) read from the archive. DOSBox Staging finds its libraries in lib/ ($ORIGIN/lib) and needs only
    # libstdc++ and libc from the system; openMSX keeps bin/ and share/ (machines, C-BIOS) and needs OpenGL and ALSA.
    "dosbox-staging": {"latest": True, "app_id": "DOSBoxStaging", "filename": "romdeck-dosbox-staging.tar.xz",
        "archive": "tar.xz-tree", "prefix_pattern": r"dosbox-staging-linux-x86_64-[0-9A-Za-z._-]+/",
        "keep": ("dosbox", "lib/", "resources/", "plugins/"), "allowed_hosts": _GITHUB, "previous_sha256": (),
        "source": "DOSBox Staging officiel", "label": "DOSBox Staging", "appdir": "DOSBoxStaging.AppDir",
        "frontend": "dosbox"},
    "openmsx": {"latest": True, "app_id": "openMSX", "filename": "romdeck-openmsx.zip",
        "archive": "zip-tree", "prefix_pattern": r"openmsx-[0-9.]+-linux-x86_64-bin/",
        "keep": ("bin/", "share/"), "allowed_hosts": _GITHUB, "previous_sha256": (),
        # openMSX looked for its data in « /share » (test machine, 01/12/2026, launch log: « Couldn't find
        # machines/C-BIOS_MSX2+.xml in any of: ~/.openMSX/share, /share »): told by ROMDeck's AppRun.
        # Its own home, like the Flatpak's (emulators.OPENMSX_IMGUI: no mouse-only « Quick Setup Editor »); the
        # player's ~/.openMSX is never read or changed. Outside the AppDir, so an update keeps cartridge saves.
        "apprun_env": {"OPENMSX_SYSTEM_DATA": "share", "OPENMSX_HOME": "$HOME/.local/share/romdeck-openmsx"},
        "source": "openMSX officiel", "label": "openMSX", "appdir": "openMSX.AppDir", "frontend": "bin/openmsx"},
    # No digest published: pinned on the SHA-256 ROMDeck measured (01/12/2026), like RetroArch; updated with ROMDeck.
    "dolphin-emu": {"version": "2609b", "app_id": "Dolphin.AppImage", "filename": "romdeck-Dolphin.AppImage",
        "url": "https://dl.dolphin-emu.org/releases/2609b/dolphin-2609b-x64.AppImage",
        "allowed_hosts": ["dl.dolphin-emu.org"], "size": 100022776,
        "sha256": "0552108226dd2cdb912973cafc6d94bb68b1a7495756e2d3024fce69ff376c4d",
        "previous_sha256": (), "source": "Dolphin officiel (dolphin-emu.org)", "variant": "x64, 2609b stable (08/11/2026)",
        "label": "Dolphin", "appdir": "Dolphin.AppDir", "frontend": None},
    # Ryubing (01/12/2026: any version must work): its forge publishes no digest,
    # ROMDeck pins the one it measured for 1.4.0 (30/11/2026, squashfs). Its controller profile is the same for 1.3.3
    # and 1.4.0 (controllers._ryujinx_payload); a newer release is announced by the update check.
    "ryujinx": {"version": "1.4.0", "app_id": "Ryubing.AppImage", "filename": "romdeck-Ryubing.AppImage",
        "url": "https://git.ryujinx.app/projects/Ryubing/releases/download/1.4.0/ryujinx-1.4.0-x64.AppImage",
        "allowed_hosts": ["git.ryujinx.app"], "size": 34019832,
        "sha256": "2f7ec35dc40308b16f5356264544ea1a763090ec19d707d951c1f9df30cd9218",
        "previous_sha256": (), "source": "Ryubing officiel (git.ryujinx.app)", "variant": "x64, 1.4.0 (30/11/2026)",
        # AppRun → usr/lib/Ryujinx.sh, usr/bin/Ryujinx is a link: the executable is usr/lib/Ryujinx (read 01/12/2026).
        "label": "Ryubing", "appdir": "Ryujinx.AppDir", "frontend": "usr/lib/Ryujinx"},
    "punes": {"version": "0.111", "app_id": "puNES.AppImage", "filename": "romdeck-puNES.AppImage",
        "url": "https://github.com/punesemu/puNES/releases/download/v0.111/puNES-0.111-x86_64.AppImage",
        "allowed_hosts": _GITHUB, "size": 73745600,
        "sha256": "e98c77bacbdde261d8556f12a5d936ac9b9dfe02a35641dfe5a16e5bfa6d169d",
        "previous_sha256": (), "source": "puNES officiel", "variant": "x86_64, 0.111",
        "label": "puNES", "appdir": "puNES.AppDir", "frontend": None},
}
# Kept for a release that installs but is not offered yet (none at the moment).
UNVERIFIED_PORTABLE_APPS: dict = {}
for _adapter, _manifest in FLATPAK_ALTERNATIVES.items():
    _manifest["flatpak_alternative"] = True
    PORTABLE_APPS[_adapter] = _manifest

# Player preference (setting « portable_emulators »): official portable builds before Flathub even
# when Flatpak works. Set by the service at start and when the setting changes.
_PREFER_PORTABLE = {"value": False}


def set_portable_preference(value: bool) -> None:
    _PREFER_PORTABLE["value"] = bool(value)

# Same data folder as Eden (keys, firmware, NAND): the prerequisite checks are shared.
EDEN_FAMILY = ("eden", "lichii")


def _flatpak_binary() -> str:
    candidate = shutil.which("flatpak")
    if candidate:
        return candidate
    path = Path("/usr/bin/flatpak")
    return str(path) if path.is_file() and os.access(path, os.X_OK) else ""


def _owner(home: Path) -> tuple[int, int, str]:
    stat = Path(home).stat()
    try:
        name = pwd.getpwuid(stat.st_uid).pw_name
    except KeyError:
        name = str(stat.st_uid)
    return stat.st_uid, stat.st_gid, name


def _run(command: list[str], home: Path, timeout=15, *, cwd: Path | None = None,
         extra_env: dict[str,str] | None = None) -> subprocess.CompletedProcess:
    uid, gid, name = _owner(home)
    environment = {
        "HOME": str(Path(home).resolve()),
        "USER": name,
        "LOGNAME": name,
        "PATH": "/usr/local/bin:/usr/bin:/bin",
    }
    environment.update(extra_env or {})
    options = dict(stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=environment,
                   cwd=str(cwd) if cwd else None)
    if os.geteuid() == 0:
        options.update(user=uid, group=gid)
    # Registered like the other helpers: an AppImage still unpacking itself ends with ROMDeck instead of writing on.
    with subprocess.Popen(command, **options) as process, owned_processes.owned(process):
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except BaseException:
            process.kill()
            raise
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def _flathub_exists(flatpak: str, home: Path) -> bool:
    result = _run([flatpak, "--user", "remotes", "--columns=name"], home)
    return result.returncode == 0 and "flathub" in {
        line.strip() for line in result.stdout.splitlines() if line.strip()
    }


def _app_installed(flatpak: str, app_id: str, home: Path) -> bool:
    return _run([flatpak, "--user", "info", app_id], home).returncode == 0


def _value(command: list[str], home: Path) -> str:
    result=_run(command,home)
    return result.stdout.strip()[:160] if result.returncode==0 else ""


def _flatpak_version(flatpak: str, app_id: str, home: Path) -> str:
    """`flatpak info` prints « Version: 2609a »; there is no --show-version option."""
    result=_run([flatpak,'--user','info',app_id],home)
    if result.returncode: return ""
    for line in result.stdout.splitlines():
        key,_,value=line.strip().partition(':')
        if key.strip().lower()=='version': return value.strip()[:80]
    return ""


def update_plan(system: str, home: Path, configured: dict | None = None) -> dict:
    """Compare only the exact installed allowlisted Flatpak with Flathub.

    The console's configured emulator decides which Flatpak is checked: PS1 set up
    with the DuckStation AppImage used to answer « RetroArch is up to date »
    (test machine, 16/11/2026)."""
    if system not in SYSTEMS: raise ValueError("Unknown system")
    home=Path(home).resolve();flatpak=_flatpak_binary()
    if not flatpak:
        return {'allowed':False,'system':system,'update_available':False,
                'blockers':["Flatpak n'est pas installé sur ce système."]}
    selected=None
    if configured and configured.get('executable'):
        from .emulators import _adapter_id
        from .runtime_process import flatpak_app_id
        try: args=json.loads(configured.get('args_json') or '[]')
        except (TypeError,ValueError): args=[]
        adapter=_adapter_id(configured['executable'],args)
        app_id=flatpak_app_id(configured['executable'],args)
        if not app_id:
            from .emulators import emudeck_managed
            if emudeck_managed(configured['executable'],home):
                return {'allowed':False,'system':system,'adapter':adapter,'update_available':False,'managed_by':'emudeck',
                        'blockers':["Cet émulateur a été installé par EmuDeck : mettez-le à jour depuis EmuDeck (Gérer les émulateurs), ROMDeck le garde tel quel."]}
            return {'allowed':False,'system':system,'adapter':adapter,'update_available':False,
                    'blockers':[f"L'émulateur configuré ({adapter}) n'est pas un Flatpak : "
                                "ROMDeck ne le met pas à jour, utilisez son propre canal."]}
        if app_id in FLATPAK_APPS.get(adapter,()) and _app_installed(flatpak,app_id,home):
            selected=(adapter,app_id)
    for adapter in (() if selected else SYSTEMS[system].emulator_candidates):
        for app_id in FLATPAK_APPS.get(adapter,()):
            if _app_installed(flatpak,app_id,home):
                selected=(adapter,app_id);break
        if selected: break
    if not selected:
        return {'allowed':False,'system':system,'update_available':False,
                'blockers':["Aucun émulateur Flatpak allowlisté n'est installé pour cette console."]}
    adapter,app_id=selected
    if not _flathub_exists(flatpak,home):
        return {'allowed':False,'system':system,'adapter':adapter,'app_id':app_id,
                'update_available':False,'blockers':["La source Flathub configurée est absente."]}
    installed_commit=_value([flatpak,'--user','info','--show-commit',app_id],home)
    installed_version=_flatpak_version(flatpak,app_id,home)
    latest_commit=_value([flatpak,'--user','remote-info','--show-commit','flathub',app_id],home)
    if not installed_commit or not latest_commit:
        return {'allowed':False,'system':system,'adapter':adapter,'app_id':app_id,
                'installed_version':installed_version,'installed_commit':installed_commit,
                'latest_commit':latest_commit,'update_available':False,
                'blockers':["Impossible de vérifier les commits installés et publiés sur Flathub."]}
    available=installed_commit!=latest_commit
    return {'allowed':available,'system':system,'adapter':adapter,'app_id':app_id,
            'source':'Flathub','installed_version':installed_version,
            'installed_commit':installed_commit,'latest_commit':latest_commit,
            'update_available':available,'blockers':[] if available else ["L'émulateur Flatpak est déjà à jour."],
            '_flatpak':flatpak}


def _portable_target(home: Path, manifest: dict) -> Path:
    return Path(home).resolve()/"Applications"/manifest["filename"]


def _sha256(path: Path) -> str:
    digest=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):digest.update(chunk)
    return digest.hexdigest()


def _is_elf(path: Path) -> bool:
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size<1024*1024: return False
        with path.open("rb") as stream: return stream.read(4)==b"\x7fELF"
    except OSError:
        return False


def _find_frontend(appdir: Path, frontend_path) -> Path | None:
    """The emulator's executable: the manifest's path, or the largest ELF of the usual bin folders."""
    if frontend_path:
        candidate=appdir/frontend_path
        return candidate if _is_elf(candidate) else None
    found=[]
    for folder in ("usr/bin","bin","shared/bin"):
        root=appdir/folder
        try:
            if root.is_symlink() or not root.is_dir(): continue
            entries=list(root.iterdir())[:200]
        except OSError:
            continue
        found.extend(item for item in entries if _is_elf(item))
    if not found: return None
    return max(found,key=lambda item:(item.stat().st_size,item.name))


def _structure_valid(appdir: Path, frontend_path) -> bool:
    """AppRun runnable (a file, or a link that stays inside the AppDir) and a real Linux executable."""
    try:
        root=appdir.resolve(strict=True)
        runner=appdir/"AppRun"
        if runner.is_symlink():
            resolved=runner.resolve(strict=True)
            if not within(resolved,root) or resolved==root: return False
        if not runner.is_file() or not os.access(runner,os.X_OK): return False
        return _find_frontend(appdir,frontend_path) is not None
    except (OSError,RuntimeError):
        return False


def romdeck_appdir_sha(target: Path, frontend_path) -> str:
    """The image digest of an AppDir ROMDeck extracted (its marker), whatever version it now holds; '' otherwise."""
    try:
        marker=target/".romdeck-source.sha256"
        if target.is_symlink() or not target.is_dir() or marker.is_symlink() or not marker.is_file():
            return ""
        value=marker.read_text(encoding="ascii").strip()
        if len(value)!=64 or any(char not in "0123456789abcdef" for char in value): return ""
        return value if _structure_valid(target,frontend_path) else ""
    except (OSError,UnicodeError):
        return ""


def romdeck_appdir_marker(target: Path) -> str:
    """The image digest ROMDeck wrote into an AppDir it extracted, whatever state the AppDir is in now ('' when the
    folder is not ROMDeck's). Only ROMDeck writes « .romdeck-source.sha256 »."""
    try:
        marker=target/".romdeck-source.sha256"
        if target.is_symlink() or not target.is_dir() or marker.is_symlink() or not marker.is_file(): return ""
        value=marker.read_text(encoding="ascii").strip()
    except (OSError,UnicodeError):
        return ""
    return value if len(value)==64 and all(char in "0123456789abcdef" for char in value) else ""


def broken_romdeck_appdir(target: Path, frontend_path) -> str:
    """25/12/2026: an AppDir ROMDeck extracted whose AppRun or executable is now missing or damaged (an interrupted
    copy, a file removed by hand). Its marker digest, '' when the AppDir is sound or not ROMDeck's. Such a copy used to
    be taken for « another tool's » and kept as is, with no way back but a manual cleanup: ROMDeck now repairs it."""
    marker=romdeck_appdir_marker(target)
    return marker if marker and not _structure_valid(target,frontend_path) else ""


def damaged_portable(path) -> bool:
    """True when this detected executable lies in a damaged ROMDeck AppDir (broken_romdeck_appdir): the store then
    plans its repair instead of launching a copy that cannot start."""
    try: current=Path(str(path or ""))
    except (TypeError,ValueError): return False
    for folder in (current,*current.parents):
        if folder.name.endswith(".AppDir"):
            manifest=next((item for item in PORTABLE_APPS.values() if item["appdir"]==folder.name),None)
            return bool(manifest and broken_romdeck_appdir(folder,manifest["frontend"]))
    return False


def _set_aside_broken(home: Path, path: Path, label: str, digest: str, kind: str) -> Path:
    """Move a damaged ROMDeck copy into ROMDeck's backups instead of deleting it. Named « <time>-<label>-broken-… »,
    outside the pattern of the previous versions kept for rollback, and only the newest damaged copy is kept."""
    root=Path(home).resolve()/"homebrew/data/ROMDeck/backups/emulators"
    destination=_eden_backup_path(home,f"{label}-broken-{digest[:12]}.{kind}")
    os.replace(path,destination)
    pattern=re.compile(r"([0-9]+)-"+re.escape(label)+r"-broken-[0-9a-f]{0,12}\."+kind)
    older=sorted((entry for entry in root.iterdir() if pattern.fullmatch(entry.name) and not entry.is_symlink()
                  and entry!=destination),key=lambda entry:entry.name)
    for entry in older:
        try:
            if entry.is_dir(): shutil.rmtree(entry)
            else: entry.unlink()
        except OSError:
            pass
    return destination


def _appdir_valid(target: Path, expected_sha: str, frontend_path) -> bool:
    """Recognize only the AppDir atomically extracted from our pinned image."""
    try:
        marker=target/".romdeck-source.sha256"
        if (target.is_symlink() or not target.is_dir() or marker.is_symlink()
                or marker.read_text(encoding="ascii").strip()!=expected_sha):
            return False
        return _structure_valid(target,frontend_path)
    except (OSError,UnicodeError):
        return False


def _eden_appdir_valid(target: Path, expected_sha: str) -> bool:
    return _appdir_valid(target,expected_sha,PORTABLE_APPS["eden"]["frontend"])


def _managed_sha(target: Path, allowed_hashes, frontend_path: str) -> str:
    """Return the marker of a structurally valid ROMDeck-owned AppDir."""
    for expected in allowed_hashes:
        if _appdir_valid(target,str(expected),frontend_path):
            return str(expected)
    return ""


def _eden_managed_sha(target: Path, allowed_hashes) -> str:
    return _managed_sha(target,allowed_hashes,PORTABLE_APPS["eden"]["frontend"])


def _eden_backup_path(home: Path, name: str) -> Path:
    root=Path(home).resolve()/"homebrew/data/ROMDeck/backups/emulators"
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    if root.is_symlink():
        raise ValueError("Le dossier de sauvegarde des émulateurs ne peut pas être un lien symbolique")
    return root/(f"{time.time_ns()}-{name}")


def prune_emulator_backups(home: Path, label: str, keep: int = 1) -> list[str]:
    """Keep only the newest previous image and AppDir of one emulator in ROMDeck's backups (03/12/2026: test machine had eight
    copies of Vita3K, 3.2 GB, one per daily update, none ever removed). Only « <time>-<label>-<digest> » entries ROMDeck
    made; a backup named otherwise (kept by hand) is never touched."""
    root=Path(home).resolve()/"homebrew/data/ROMDeck/backups/emulators"
    if root.is_symlink() or not root.is_dir(): return []
    pattern=re.compile(r"([0-9]+)-"+re.escape(label)+r"-[0-9a-f]{12}\.(AppDir|AppImage)")
    groups={}
    for entry in root.iterdir():
        found=pattern.fullmatch(entry.name)
        if found and not entry.is_symlink(): groups.setdefault(found.group(2),[]).append((int(found.group(1)),entry))
    removed=[]
    for entries in groups.values():
        for _stamp,entry in sorted(entries,reverse=True)[max(0,int(keep)):]:
            if entry.is_dir(): shutil.rmtree(entry)
            else: entry.unlink()
            removed.append(entry.name)
    return removed


def _drop_leftover(path: Path, keep_sha256: str = "") -> None:
    """Remove what a stopped installation left under one of ROMDeck's own temporary names (« .romdeck-… »): the plugin
    leaves its process without running any cleanup, and every later attempt then refused to start. ``keep_sha256``: a
    complete download with this digest is kept, download_file takes it as it is."""
    if path.is_symlink():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)
    elif path.exists() and not (keep_sha256 and path.is_file() and _sha256(path)==keep_sha256):
        path.unlink()


def _newest_backup(home: Path, label: str, kind: str, digest: str = "") -> Path | None:
    """The newest previous version ROMDeck moved to its backups for this emulator, of this image digest when given."""
    root=Path(home).resolve()/"homebrew/data/ROMDeck/backups/emulators"
    if root.is_symlink() or not root.is_dir(): return None
    pattern=re.compile(r"([0-9]+)-"+re.escape(label)+"-"+(re.escape(digest[:12]) if digest else "[0-9a-f]{12}")+r"\."+kind)
    found=[(int(match.group(1)),entry) for entry in root.iterdir()
           if (match:=pattern.fullmatch(entry.name)) and not entry.is_symlink()]
    return max(found)[1] if found else None


def recover_interrupted_installs(home: Path) -> list[str]:
    """At start, before any job: undo a portable installation that a stop cut while it was unpacking, as its own failure
    path would have. The only sign trusted is ROMDeck's leftover « .romdeck-<emulator>-extract-<digest> » folder.

    The AppDir missing (versions before alpha.485 moved it away before unpacking the new one) comes back from ROMDeck's
    backups, and so does the image it was made from. Returns the emulators concerned."""
    home=Path(home).resolve();applications=home/"Applications";recovered=[]
    try: names=[entry.name for entry in applications.iterdir()]
    except OSError: return []
    for adapter,manifest in PORTABLE_APPS.items():
        pattern=re.compile(r"\.romdeck-"+re.escape(adapter)+r"-extract-([0-9a-f]{16})")
        leftovers={match.group(1):applications/name for name in names if (match:=pattern.fullmatch(name))}
        if not leftovers: continue
        label=manifest["label"];destination=applications/manifest["appdir"]
        try:
            if not (destination.exists() or destination.is_symlink()):
                backup=_newest_backup(home,label,"AppDir")
                if backup is not None and romdeck_appdir_sha(backup,manifest["frontend"]): os.replace(backup,destination)
            current=romdeck_appdir_marker(destination)
            target=_portable_target(home,manifest)
            digest=_sha256(target) if target.is_file() and not target.is_symlink() else ""
            if digest and digest[:16] in leftovers and digest!=current:
                # The new image had already taken its place: put back the one the AppDir comes from.
                image=_newest_backup(home,label,"AppImage",current) if current else None
                if image is not None and image.is_file(): os.replace(image,target)
                elif not current and not destination.exists() and target.name.startswith("romdeck-"): target.unlink()
            for leftover in leftovers.values(): _drop_leftover(leftover)
            recovered.append(adapter)
        except OSError:
            continue   # tried again at the next start
    return recovered


def prepare_portable_runtime(home: Path, adapter: str, manifest: dict | None = None) -> dict:
    """Extract a pinned AppImage (Eden, Vita3K) into a tracked, non-daemonizing AppDir.

    ``manifest`` replaces the pinned one for an update found by emulator_updates.py (same AppDir, newer image)."""
    home=Path(home).resolve();manifest=manifest or PORTABLE_APPS[adapter];label=manifest["label"]
    frontend_path=manifest["frontend"]
    source=_portable_target(home,manifest)
    destination=home/"Applications"/manifest["appdir"]
    if _appdir_valid(destination,manifest["sha256"],frontend_path):
        return {"state":"already-present","target":str(destination/"AppRun")}
    backup=None;repaired="";published=False
    if destination.exists() or destination.is_symlink():
        previous=_managed_sha(destination,manifest.get("previous_sha256",()),frontend_path)
        broken="" if previous else broken_romdeck_appdir(destination,frontend_path)
        if not previous and not broken:
            raise FileExistsError(f"Un {manifest['appdir']} différent existe déjà ; aucun écrasement automatique")
    if (source.is_symlink() or not source.is_file()
            or source.stat().st_size!=manifest["size"] or _sha256(source)!=manifest["sha256"]):
        raise ValueError(f"L’AppImage {label} installée ne correspond pas au manifeste ROMDeck")
    staging=home/"Applications"/(f".romdeck-{adapter}-extract-"+manifest["sha256"][:16])
    _drop_leftover(staging)
    staging.mkdir(mode=0o700)
    try:
        if manifest.get("archive")=="tar.xz":
            _extract_tar_runtime(source,staging/"AppDir",manifest)
        elif manifest.get("archive") in ("tar.gz-tree","tar.xz-tree"):
            _extract_tar_tree(source,staging/"AppDir",manifest)
        elif manifest.get("archive")=="zip-tree":
            _extract_zip_tree(source,staging/"AppDir",manifest)
        elif manifest.get("archive") in ("binary","zip-binary"):
            _binary_runtime(source,staging/"AppDir",manifest)
        else:
            result=_run([str(source),"--appimage-extract"],home,120,
                        cwd=staging,extra_env={"DISABLE_AUTO_UPDATES":"1"})
            if result.returncode:
                raise RuntimeError(f"Extraction locale de l’AppImage {label} impossible")
        extracted=staging/"AppDir"
        if not extracted.is_dir() or extracted.is_symlink():
            # --appimage-extract writes squashfs-root; the tar runtimes write AppDir directly.
            raw=staging/"squashfs-root"
            if raw.is_dir() and not raw.is_symlink(): os.replace(raw,extracted)
        if extracted.is_symlink() or not extracted.is_dir() or not _structure_valid(extracted,frontend_path):
            raise ValueError(f"Structure AppDir {label} extraite invalide")
        for path in extracted.rglob("*"):
            if path.is_symlink() and not within(path.resolve(),extracted.resolve()):
                raise ValueError(f"Lien AppDir {label} hors destination")
        if manifest.get("run_appimage"):
            # test machine, 01/12/2026: DuckStation's official builds stop at start (« Process Startup Failed », no text) unless
            # they run from their own AppImage, mounted by FUSE (its Core::ProcessStartup checks APPIMAGE and the file
            # system). The AppDir keeps ROMDeck's tracking and marker; its AppRun runs the verified image itself.
            runner=extracted/"AppRun"
            if runner.exists() or runner.is_symlink(): runner.unlink()
            runner.write_text('#!/bin/sh\nexec '+shlex.quote(str(source.resolve()))+' "$@"\n',encoding="utf-8")
            runner.chmod(0o700)
        marker=extracted/".romdeck-source.sha256"
        marker.write_text(manifest["sha256"]+"\n",encoding="ascii")
        uid,gid,_=_owner(home)
        for path in [extracted,*extracted.rglob("*")]:
            os.chown(path,uid,gid,follow_symlinks=False)
        # The installed copy only leaves its place now that the new one is complete: a stop during the extraction
        # leaves the emulator as it was.
        if destination.exists() or destination.is_symlink():
            if previous:
                backup=_eden_backup_path(home,f"{label}-{previous[:12]}.AppDir")
                os.replace(destination,backup)
            else:
                # The damaged copy is set aside, never deleted: if the new one cannot take its place it comes back as it was.
                backup=_set_aside_broken(home,destination,label,broken,"AppDir");repaired=str(backup)
        os.replace(extracted,destination);published=True
        if not _appdir_valid(destination,manifest["sha256"],frontend_path):
            raise RuntimeError(f"L’AppDir {label} installé n’a pas passé la vérification finale")
    except Exception:
        if published and destination.exists() and not destination.is_symlink():
            shutil.rmtree(destination)
        if backup and backup.exists() and not destination.exists():
            os.replace(backup,destination)
        raise
    finally:
        if staging.exists(): shutil.rmtree(staging)
    if adapter=="lichii":
        # Its own settings folder, seeded once from Eden's (lichii.py); Eden's file is never written.
        ensure_lichii_config(home)
    if adapter=="openmsx":
        # ROMDeck's own openMSX home for the portable build, as for the Flatpak (emulators.ensure_openmsx_home).
        from .emulators import OPENMSX_IMGUI
        share=home/".local/share/romdeck-openmsx/share";ini=share/"imgui.ini"
        if not ini.exists() and not ini.is_symlink():
            share.mkdir(parents=True,exist_ok=True,mode=0o755)
            ini.write_bytes(OPENMSX_IMGUI)
            uid,gid,_=_owner(home)
            for path in (share.parent,share,ini): os.chown(path,uid,gid)
    if adapter=="punes":
        ensure_punes_profile(home)
    if adapter=="mesen":
        from .controllers import ensure_mesen_settings
        ensure_mesen_settings(home)
    if adapter=="xenia":
        # Its log goes there (--log_file); Xenia does not create the folder before opening it.
        data=home/".local/share/Xenia"
        if not data.exists():
            data.mkdir(parents=True,mode=0o755)
            uid,gid,_=_owner(home);os.chown(data,uid,gid)
    result={"state":"extracted-from-pinned-appimage","target":str(destination/"AppRun")}
    if repaired: result.update(state="repaired",broken_backup=repaired)
    elif backup: result["previous_runtime_backup"]=str(backup)
    return result


def ensure_punes_profile(home: Path) -> bool:
    """test machine, 01/12/2026: puNES 0.111 opens « puNES Initial Setup » (data folder: next to the executable or the user
    profile), a window only a mouse or keyboard closes, before any game. An empty ~/.config/puNES/puNES.cfg is enough
    for it to use the user profile and start the game; puNES fills the file itself. An existing file is never touched,
    and the data never goes into the AppDir, which an update replaces. True when ROMDeck created the file."""
    folder=Path(home)/".config/puNES";config=folder/"puNES.cfg"
    if config.exists() or config.is_symlink() or folder.is_symlink(): return False
    folder.mkdir(parents=True,exist_ok=True,mode=0o755);config.touch(mode=0o644)
    try:
        uid,gid,_=_owner(Path(home))
        for path in (folder,config): os.chown(path,uid,gid)
    except (OSError,KeyError): pass
    return True


MAX_RUNTIME_MEMBER = 256*1024*1024


def _extract_tar_runtime(source: Path, appdir: Path, manifest: dict) -> None:
    """Take the one pinned executable (and LICENSE) out of a release tarball, by name.

    Nothing else of the archive is written: no link, device, absolute or `..` path can
    reach the disk. AppRun is ROMDeck's own two-line script, so the AppDir is found and
    validated like an extracted AppImage."""
    wanted={manifest["member"]:manifest["frontend"],"LICENSE":"LICENSE"}
    appdir.mkdir(mode=0o700)
    found=set()
    with tarfile.open(source,"r:xz") as archive:
        for member in archive:
            name=member.name[2:] if member.name.startswith("./") else member.name
            if name not in wanted: continue
            if not member.isreg() or member.size>MAX_RUNTIME_MEMBER or name in found:
                raise ValueError(f"Archive {manifest['label']} inattendue : {name}")
            stream=archive.extractfile(member)
            if stream is None: raise ValueError(f"Archive {manifest['label']} illisible : {name}")
            target=appdir/wanted[name]
            with stream, open(target,"xb") as out:
                shutil.copyfileobj(stream,out,1024*1024)
            found.add(name)
    if manifest["member"] not in found:
        raise ValueError(f"Exécutable {manifest['label']} absent de l’archive épinglée")
    (appdir/manifest["frontend"]).chmod(0o700)
    runner=appdir/"AppRun"
    runner.write_text('#!/bin/sh\nexec "${0%/*}/'+manifest["frontend"]+'" "$@"\n',encoding="ascii")
    runner.chmod(0o700)


def _binary_runtime(source: Path, appdir: Path, manifest: dict) -> None:
    """A release that is one Linux executable (Gopher64): copied into the AppDir with ROMDeck's own AppRun."""
    appdir.mkdir(mode=0o700)
    target=appdir/manifest["frontend"]
    target.parent.mkdir(parents=True,mode=0o755)
    with source.open("rb") as stream, open(target,"xb") as out:
        shutil.copyfileobj(stream,out,1024*1024)
    target.chmod(0o755)
    runner=appdir/"AppRun"
    runner.write_text('#!/bin/sh\nexec "${0%/*}/'+manifest["frontend"]+'" "$@"\n',encoding="ascii")
    runner.chmod(0o755)


def _zip_image(archive: Path, output: Path, manifest: dict, cancel) -> None:
    """The one AppImage of a release ZIP (melonDS), by name pattern; nothing else of the archive is written."""
    import re as _re
    import zipfile
    with zipfile.ZipFile(archive) as bundle:
        infos=[info for info in bundle.infolist() if not info.is_dir()]
        chosen=[info for info in infos if _re.fullmatch(manifest["member_pattern"],info.filename)]
        if len(infos)>16 or len(chosen)!=1:
            raise ValueError(f"Archive {manifest['label']} inattendue")
        info=chosen[0]
        if ((info.external_attr>>16)&0o170000) not in (0,0o100000) or info.flag_bits&0x1 or info.file_size>MAX_RUNTIME_MEMBER:
            raise ValueError(f"Archive {manifest['label']} inattendue : {info.filename}")
        copied=0
        with bundle.open(info) as reader, output.open("xb") as writer:
            while chunk:=reader.read(1024*1024):
                if cancel is not None and cancel.is_set(): raise InterruptedError()
                copied+=len(chunk)
                if copied>info.file_size: raise ValueError(f"Taille extraite incohérente ({manifest['label']})")
                writer.write(chunk)


MAX_TREE_BYTES = 1024*1024*1024
MAX_TREE_ENTRIES = 4000


def _tree_prefix(names, manifest: dict) -> str:
    """The archive's one top folder: pinned (Lichii) or read from the archive and checked by pattern (01/12/2026)."""
    import re as _re
    if manifest.get("prefix"): return manifest["prefix"]
    tops={name.split("/",1)[0]+"/" for name in names if name}
    if len(tops)!=1: raise ValueError(f"Archive {manifest['label']} inattendue : plusieurs dossiers racine")
    prefix=tops.pop()
    if not _re.fullmatch(manifest["prefix_pattern"],prefix):
        raise ValueError(f"Archive {manifest['label']} inattendue : {prefix[:80]}")
    return prefix


def _kept(relative: str, keep) -> bool:
    return any(relative==item.rstrip("/") or relative.startswith(item if item.endswith("/") else item+"/") for item in keep)


def _extract_zip_tree(source: Path, appdir: Path, manifest: dict) -> None:
    """The kept part of a release ZIP (openMSX): regular files and folders only, nothing outside the tree."""
    import zipfile
    keep=tuple(manifest["keep"])
    appdir.mkdir(mode=0o700)
    total=0
    with zipfile.ZipFile(source) as bundle:
        infos=bundle.infolist()
        if len(infos)>MAX_TREE_ENTRIES: raise ValueError(f"Archive {manifest['label']} trop grande")
        prefix=_tree_prefix([info.filename for info in infos],manifest)
        for info in infos:
            name=info.filename
            if name.rstrip("/")==prefix.rstrip("/"): continue
            relative=name[len(prefix):].rstrip("/")
            if not relative or not _kept(relative,keep): continue
            parts=Path(relative).parts
            if name.startswith("/") or ".." in parts or any(part in ("",".") for part in parts) or "\\" in name:
                raise ValueError(f"Chemin refusé dans l’archive {manifest['label']} : {relative[:80]}")
            mode=(info.external_attr>>16)&0o170000
            if mode not in (0,0o100000,0o040000) or info.flag_bits&0x1:
                raise ValueError(f"Entrée refusée dans l’archive {manifest['label']} : {relative[:80]}")
            target=appdir/relative
            if info.is_dir():
                target.mkdir(parents=True,exist_ok=True,mode=0o700); continue
            if info.file_size>MAX_RUNTIME_MEMBER: raise ValueError(f"Entrée trop grande dans l’archive {manifest['label']}")
            total+=info.file_size
            if total>MAX_TREE_BYTES: raise ValueError(f"Archive {manifest['label']} trop grande une fois dépliée")
            target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            copied=0
            with bundle.open(info) as reader, open(target,"xb") as out:
                while chunk:=reader.read(1024*1024):
                    copied+=len(chunk)
                    if copied>info.file_size: raise ValueError(f"Taille extraite incohérente ({manifest['label']})")
                    out.write(chunk)
            target.chmod(0o700 if (info.external_attr>>16)&0o111 else 0o600)
    frontend=appdir/manifest["frontend"]
    if not frontend.is_file() or frontend.is_symlink():
        raise ValueError(f"Exécutable {manifest['label']} absent de l’archive")
    frontend.chmod(0o700)
    _write_apprun(appdir,manifest)


def _write_apprun(appdir: Path, manifest: dict) -> None:
    """ROMDeck's own AppRun: the release's executable, with the variables a release needs relative to its folder."""
    import re as _re
    exports=""
    for name,relative in sorted((manifest.get("apprun_env") or {}).items()):
        base='$HOME/' if relative.startswith('$HOME/') else '${0%/*}/'
        rest=relative[6:] if relative.startswith('$HOME/') else relative
        if not _re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}",name) or not _re.fullmatch(r"[A-Za-z0-9._/-]{1,120}",rest) or ".." in rest:
            raise ValueError(f"Variable de lancement {manifest['label']} refusée")
        exports+='export '+name+'="'+base+rest+'"\n'
    runner=appdir/"AppRun"
    runner.write_text('#!/bin/sh\n'+exports+'exec "${0%/*}/'+manifest["frontend"]+'" "$@"\n',encoding="ascii")
    runner.chmod(0o700)


def _extract_tar_tree(source: Path, appdir: Path, manifest: dict) -> None:
    """Unpack the kept part of a self-contained release tree (Lichii BC-250) under ``appdir``.

    Only regular files, folders and relative links that stay inside the tree are written, under the pinned prefix and
    the kept paths; anything absolute, ``..``, device, hard link or oversized refuses the whole archive. AppRun is
    ROMDeck's own two-line script."""
    keep=tuple(manifest["keep"])
    appdir.mkdir(mode=0o700)
    total=0;count=0;links=[]
    with tarfile.open(source,"r:xz" if manifest.get("archive")=="tar.xz-tree" else "r:gz") as archive:
        members=archive.getmembers()
        if len(members)>MAX_TREE_ENTRIES: raise ValueError(f"Archive {manifest['label']} trop grande")
        prefix=_tree_prefix([member.name[2:] if member.name.startswith("./") else member.name for member in members],manifest)
        for member in members:
            name=member.name[2:] if member.name.startswith("./") else member.name
            count+=1
            if count>MAX_TREE_ENTRIES: raise ValueError(f"Archive {manifest['label']} trop grande")
            if name.rstrip("/")==prefix.rstrip("/"): continue
            if not name.startswith(prefix):
                raise ValueError(f"Archive {manifest['label']} inattendue : {name[:80]}")
            relative=name[len(prefix):].rstrip("/")
            if not relative or not _kept(relative,keep):
                continue
            parts=Path(relative).parts
            if relative.startswith("/") or ".." in parts or any(part in ("",".") for part in parts):
                raise ValueError(f"Chemin refusé dans l’archive {manifest['label']} : {relative[:80]}")
            target=appdir/relative
            if member.isdir():
                target.mkdir(parents=True,exist_ok=True,mode=0o700); continue
            if member.issym():
                link=member.linkname
                if link.startswith("/") or not within((target.parent/link).resolve(strict=False),appdir.resolve()):
                    raise ValueError(f"Lien hors de l’archive {manifest['label']} : {relative[:80]}")
                links.append((target,link)); continue
            if not member.isreg() or member.size>MAX_RUNTIME_MEMBER:
                raise ValueError(f"Entrée refusée dans l’archive {manifest['label']} : {relative[:80]}")
            total+=member.size
            if total>MAX_TREE_BYTES: raise ValueError(f"Archive {manifest['label']} trop grande une fois dépliée")
            target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            stream=archive.extractfile(member)
            if stream is None: raise ValueError(f"Archive {manifest['label']} illisible : {relative[:80]}")
            with stream, open(target,"xb") as out:
                shutil.copyfileobj(stream,out,1024*1024)
            target.chmod(0o700 if member.mode & 0o111 else 0o600)
    for target,link in links:
        target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        os.symlink(link,target)
    frontend=appdir/manifest["frontend"]
    if not frontend.is_file() or frontend.is_symlink():
        raise ValueError(f"Exécutable {manifest['label']} absent de l’archive épinglée")
    frontend.chmod(0o700)
    runner=appdir/"AppRun"
    runner.write_text('#!/bin/sh\nexec "${0%/*}/'+manifest["frontend"]+'" "$@"\n',encoding="ascii")
    runner.chmod(0o700)


def prepare_eden_runtime(home: Path) -> dict:
    return prepare_portable_runtime(home,"eden")


def prepare_eden_switch_assets(home: Path) -> dict:
    """Seed Eden from already imported Ryubing user assets, without overwrite."""
    home=Path(home).resolve();result={"keys":"unavailable","firmware":"unavailable","files":0}
    eden=home/".local/share/eden"
    if not eden.is_dir() or eden.is_symlink(): return result
    key_sources=(
      home/".var/app/io.github.ryubing.Ryujinx/config/Ryujinx/system/prod.keys",
      home/".var/app/org.ryujinx.Ryujinx/config/Ryujinx/system/prod.keys",
      home/".config/Ryujinx/system/prod.keys",
    )
    source_key=next((path for path in key_sources if valid_prod_keys(path)),None)
    target_key=eden/"keys/prod.keys"
    if valid_prod_keys(target_key):
        result["keys"]="already-present"
    elif target_key.exists() or target_key.is_symlink():
        result["keys"]="preserved-existing"
    elif source_key:
        target_key.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        staging=target_key.with_name(".prod.keys.romdeck-importing")
        _drop_leftover(staging)
        try:
            shutil.copyfile(source_key,staging)
            if not valid_prod_keys(staging) or _sha256(staging)!=_sha256(source_key):
                raise ValueError("Copie locale prod.keys Eden invalide")
            uid,gid,_=_owner(home);os.chown(staging,uid,gid);staging.chmod(0o600)
            publish(staging,target_key)
            result["keys"]="copied-from-validated-runtime"
        finally:
            staging.unlink(missing_ok=True)
    firmware_sources=(
      home/".var/app/io.github.ryubing.Ryujinx/config/Ryujinx/bis/system/Contents/registered",
      home/".var/app/org.ryujinx.Ryujinx/config/Ryujinx/bis/system/Contents/registered",
      home/".config/Ryujinx/bis/system/Contents/registered",
    )
    source_firmware=next((root for root in firmware_sources if switch_firmware_present(root)),None)
    target_firmware=eden/"nand/system/Contents/registered"
    existing=[]
    if target_firmware.is_dir() and not target_firmware.is_symlink():
        existing=list(target_firmware.iterdir())
    if existing:
        result["firmware"]="preserved-existing"
    elif source_firmware:
        staging=target_firmware.with_name(".registered.romdeck-importing")
        _drop_leftover(staging)
        staging.mkdir(parents=True,mode=0o700)
        count=0;total=0
        try:
            # Ryujinx <id>.nca/00 or flat <id>.nca: Eden gets flat <id>.nca files.
            for name,source in switch_firmware_ncas(source_firmware):
                if source.is_symlink() or not source.is_file():
                    raise ValueError("Firmware Switch source non régulier")
                count+=1;total+=source.stat().st_size
                if count>8192 or total>32*1024**3:
                    raise ValueError("Firmware Switch hors limites")
                destination=staging/name
                shutil.copyfile(source,destination)
                if destination.stat().st_size!=source.stat().st_size:
                    raise IOError("Copie firmware Eden incomplète")
            if not count: raise ValueError("Firmware Switch sans NCA")
            if target_firmware.exists(): target_firmware.rmdir()
            target_firmware.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            os.replace(staging,target_firmware)
            uid,gid,_=_owner(home)
            for path in [target_firmware,*target_firmware.rglob("*")]:
                os.chown(path,uid,gid)
                path.chmod(0o700 if path.is_dir() else 0o600)
            result.update({"firmware":"copied-from-runtime","files":count})
        finally:
            if staging.exists(): shutil.rmtree(staging)
    elif target_firmware.is_dir():
        result["firmware"]="empty"
    return result


# What ROMDeck installs first when nothing is there, where the detection order (installed emulators, the player's own
# setup) would pick an emulator ROMDeck cannot make playable alone. test machine, 01/12/2026: RMG started GoldenEye with « No
# controller in controller socket 1 » and ROMDeck has no RMG profile; Gopher64 has one (GoldenEye checked on the test console).
# An RMG already installed is still detected and used as before.
INSTALL_FIRST = {"n64": "gopher64"}


def _install_order(system: str) -> list:
    candidates=list(SYSTEMS[system].emulator_candidates)
    first=INSTALL_FIRST.get(system)
    if first in candidates: candidates.remove(first);candidates.insert(0,first)
    return candidates


def plan(system: str, home: Path, requested_adapter: str = "") -> dict:
    """Return one bounded install choice; never execute source-provided commands."""
    if system not in SYSTEMS:
        raise ValueError("Unknown system")
    home = Path(home).resolve()
    # A damaged ROMDeck copy is not « already detected »: it is repaired (broken_romdeck_appdir).
    installed = {item["id"] for item in installed_emulators(home) if not damaged_portable(item.get("path"))}
    choices = []
    flatpak_usable=bool(_flatpak_binary())
    # Official portable builds first when Flatpak is missing (any distribution) or when the
    # player prefers them; otherwise the established Flathub path stays the default.
    portable_first=_PREFER_PORTABLE["value"] or not flatpak_usable
    for adapter in _install_order(system):
        portable=PORTABLE_APPS.get(adapter)
        # Lichii BC-250 is built for the BC-250's GPU: offered there only.
        if portable and portable.get("bc250_only") and not ps5_apu(): continue
        entries=[]
        if ((adapter in AUTO_ARGS or adapter=="retroarch") and portable):
            alternative=portable.get("flatpak_alternative") is True
            # For an alternative to a Flathub package, « present » means our own AppDir, not any
            # installation of this emulator (a Flatpak or EmuDeck copy is not ours to migrate).
            present=(bool(romdeck_appdir_sha(home/"Applications"/portable["appdir"],portable["frontend"]))
                     if alternative else adapter in installed)
            broken=bool(broken_romdeck_appdir(home/"Applications"/portable["appdir"],portable["frontend"]))
            entries.append({"adapter":adapter,"app_id":portable["app_id"],
                            "already_detected":present and not broken,"repair":broken,
                            "source":portable["source"],"backend":"appimage",
                            "version":portable.get("version","dernière"),"variant":portable.get("variant","dernière version stable publiée"),
                            "flatpak_alternative":alternative,
                            "requires_core_selection":adapter=="retroarch"})
        app_ids = FLATPAK_APPS.get(adapter, ())
        # RetroArch needs an explicit installed-core selection per game, so it
        # intentionally has no generic AUTO_ARGS entry.  The application itself
        # is still safe to install from the exact Flathub allowlist.
        if (adapter in AUTO_ARGS or adapter == "retroarch") and app_ids:
            entries.append({"adapter": adapter, "app_id": app_ids[0],
                            "already_detected": adapter in installed,
                            "requires_core_selection": adapter == "retroarch",
                            "source":"Flathub","backend":"flatpak"})
        if not portable_first and len(entries)==2 and entries[0].get("flatpak_alternative"):
            entries.reverse()
        choices.extend(entries)
    if not choices:
        return {"allowed": False, "system": system, "blockers": [
            "Aucun paquet Flatpak allowlisté avec profil de lancement vérifié pour cette console."
        ], "choices": []}
    requested=next((item for item in choices if item["adapter"]==requested_adapter),None)
    if requested_adapter and requested is None:
        return {"allowed":False,"system":system,"blockers":[
            "L’émulateur demandé n’est pas une option d’installation allowlistée pour cette console."],
            "choices":choices}
    detected = next((item for item in choices if item["already_detected"]), None)
    # A ROMDeck copy that broke is repaired in place rather than replaced by a second emulator.
    damaged = next((item for item in choices if item.get("repair")), None)
    # Preserve the established default path (maintained Flatpak) while still
    # exposing portable alternatives for an explicit second installation. Without
    # Flatpak (or by preference), an official portable build comes first.
    default_backend="appimage" if portable_first else "flatpak"
    preferred = requested or detected or damaged or next(
        (item for item in choices if item.get("backend")==default_backend),choices[0])
    if preferred.get("backend")=="appimage":
        manifest=PORTABLE_APPS[preferred["adapter"]]
        if manifest.get("latest"):
            from .emulator_updates import resolve_latest
            try:
                manifest=resolve_latest(preferred["adapter"])
            except (OSError,ValueError) as error:
                return {"allowed":False,"system":system,"adapter":preferred["adapter"],
                        "app_id":preferred["app_id"],"source":manifest["source"],"choices":choices,
                        "blockers":[f"Dernière version de {manifest['label']} illisible ({type(error).__name__}) : réessayez plus tard"]}
        target=_portable_target(home,manifest)
        destination=home/"Applications"/manifest["appdir"]
        repair=bool(broken_romdeck_appdir(destination,manifest["frontend"]))
        if (manifest.get("flatpak_alternative") and (destination.exists() or destination.is_symlink())
                and not repair and not romdeck_appdir_sha(destination,manifest["frontend"])):
            # test machine, 01/12/2026: a DuckStation.AppDir and a Mesen.AppDir from earlier installs; the download went
            # through and only the unpacking refused. Said here, before anything is downloaded.
            return {"allowed":False,"system":system,"adapter":preferred["adapter"],
                    "app_id":preferred["app_id"],"source":manifest["source"],"choices":choices,
                    "already_detected":True,
                    "blockers":[f"Un {manifest['appdir']} installé par un autre outil existe déjà : ROMDeck le garde tel quel et l’utilise."]}
        if preferred["already_detected"] and not repair:
            destination=home/"Applications"/manifest["appdir"]
            if manifest.get("flatpak_alternative") and romdeck_appdir_sha(destination,manifest["frontend"]):
                return {"allowed":False,"system":system,"adapter":preferred["adapter"],
                        "app_id":preferred["app_id"],"source":manifest["source"],
                        "blockers":["Cet émulateur portable est déjà installé par ROMDeck ; ses mises à jour se font dans Paramètres."],
                        "choices":choices,"already_installed":True}
            if _appdir_valid(destination,manifest["sha256"],manifest["frontend"]):
                return {"allowed":False,"system":system,"adapter":preferred["adapter"],
                        "app_id":preferred["app_id"],"source":manifest["source"],
                        "blockers":["Cet émulateur portable est déjà à jour ; utilisez la détection automatique."],
                        "choices":choices,"already_installed":True}
            if not _managed_sha(destination,manifest.get("previous_sha256",()),manifest["frontend"]):
                return {"allowed":False,"system":system,"adapter":preferred["adapter"],
                        "app_id":preferred["app_id"],"source":manifest["source"],
                        "blockers":[f"L’installation {manifest['label']} détectée n’est pas une version ROMDeck migrable : ROMDeck la garde telle quelle. Pour jouer avec, utilisez « Détecter et configurer automatiquement »."],
                        "choices":choices,"already_installed":True}
        if target.exists() or target.is_symlink():
            exact=False
            try:
                exact=(target.is_file() and not target.is_symlink()
                       and target.stat().st_size==manifest["size"]
                       and _sha256(target)==manifest["sha256"])
            except OSError:pass
            previous=False
            try:
                previous=(target.is_file() and not target.is_symlink()
                          and _sha256(target) in manifest.get("previous_sha256",()))
            except OSError:pass
            # Repairing: ROMDeck's own « romdeck-… » image may be the damaged part; it is set aside and downloaded again.
            if not exact and not previous and not (repair and _repairable_image(manifest)):
                return {"allowed":False,"system":system,"adapter":preferred["adapter"],
                        "app_id":preferred["app_id"],"source":manifest["source"],
                        "blockers":[f"Un fichier {manifest['label']} différent existe déjà ; aucun écrasement automatique."],
                        "choices":choices}
        # Said in the preview; the install itself refuses before downloading anything (_check_space).
        need=_portable_space_needed(manifest);free=_free_bytes(home)
        space={"space_needed":need,"space_free":free}
        if free<need: space["space_warning"]=_space_message(manifest,need,free)
        return {**space,"allowed":True,"system":system,"adapter":preferred["adapter"],
                "app_id":preferred["app_id"],"source":manifest["source"],
                "backend":"appimage","version":manifest["version"],"repair":repair,
                "variant":manifest["variant"],"remote_required":True,"blockers":[],
                "choices":choices,"target":str(target),"size":manifest["size"],
                "download_size":manifest.get("archive_size",manifest["size"]),
                "requires_core_selection":preferred["adapter"]=="retroarch",
                "sha256":manifest["sha256"],"url":manifest["url"],
                "upgrade":preferred["already_detected"],
                "_allowed_hosts":manifest["allowed_hosts"],"_manifest":manifest}
    flatpak = _flatpak_binary()
    if not flatpak:
        if preferred.get("already_detected"):
            return {"allowed": False, "system": system, "adapter": preferred["adapter"],
                    "app_id": preferred["app_id"], "blockers": [
                        "Un émulateur compatible est déjà détecté ; ROMDeck ne le remplace pas automatiquement."
                    ], "choices": choices, "already_detected": True}
        return {"allowed": False, "system": system, "adapter": preferred["adapter"],
                "app_id": preferred["app_id"], "blockers": [
                    "Flatpak n'est pas installé sur ce système et aucune version portable officielle "
                    "n'est encore proposée pour cet émulateur."
                ], "choices": choices, "runtime_missing": True}
    installed_exact = _app_installed(flatpak, preferred["app_id"], home)
    # Only the automatic choice keeps the detected engine; an emulator the player
    # picks explicitly in Systems is installed next to it (18/11/2026: VICE besides
    # RetroArch for the C16). Neither replaces the other's profile.
    if detected and not installed_exact and not requested:
        return {"allowed": False, "system": system, "adapter": preferred["adapter"],
                "app_id": preferred["app_id"], "blockers": [
                    "Un émulateur compatible est déjà détecté ; ROMDeck ne le remplace pas automatiquement."
                ], "choices": choices, "already_detected": True}
    if installed_exact:
        return {"allowed": False, "system": system, "adapter": preferred["adapter"],
                "app_id": preferred["app_id"], "blockers": [
                    "Ce paquet Flatpak est déjà installé ; utilisez la détection automatique."
                ], "choices": choices, "already_installed": True}
    return {"allowed": True, "system": system, "adapter": preferred["adapter"],
            "app_id": preferred["app_id"], "source": "Flathub",
            "remote_required": not _flathub_exists(flatpak, home),
            "blockers": [], "choices": choices, "_flatpak": flatpak}


# Room for the download, its extraction and the staging copy (the same rule as an update, emulator_updates.portable_plan).
SPACE_FACTOR = 4
SPACE_MARGIN = 256 * 1024 * 1024


def _free_bytes(home: Path) -> int:
    """Free bytes where ~/Applications lives (its nearest existing folder); 0 when unreadable."""
    folder=Path(home).resolve()/"Applications"
    while not folder.exists() and folder!=folder.parent: folder=folder.parent
    try: return shutil.disk_usage(folder).free
    except OSError: return 0


def _portable_space_needed(manifest: dict) -> int:
    size=max(int(manifest.get("archive_size") or 0),int(manifest.get("size") or 0))
    return SPACE_FACTOR*size+SPACE_MARGIN


def _megabytes(value: int) -> int:
    return max(1,int(value)//(1024*1024))


def _space_message(manifest: dict, need: int, free: int) -> str:
    return (f"Espace disque insuffisant pour installer {manifest['label']} : "
            f"{_megabytes(need)} Mo nécessaires, {_megabytes(free)} Mo libres")


def _check_space(home: Path, manifest: dict) -> None:
    """25/12/2026: before the first byte is downloaded, not as a « No space left on device » halfway through the
    extraction with a staging copy to clean up."""
    need=_portable_space_needed(manifest);free=_free_bytes(home)
    if free<need: raise OSError(_space_message(manifest,need,free))


def _repairable_image(manifest: dict) -> bool:
    """Only an image ROMDeck named itself (« romdeck-… ») may be replaced during a repair: Eden.AppImage or
    Vita3K.AppImage in ~/Applications can be another tool's download."""
    return str(manifest.get("filename") or "").startswith("romdeck-")


def _run_cancelable(command: list[str], home: Path, cancel, timeout=1800):
    uid, gid, name = _owner(home)
    environment = {"HOME": str(Path(home).resolve()), "USER": name, "LOGNAME": name,
                   "PATH": "/usr/local/bin:/usr/bin:/bin"}
    log = tempfile.TemporaryFile(mode="w+t", encoding="utf-8")
    options = dict(stdout=log, stderr=subprocess.STDOUT, text=True, env=environment)
    if os.geteuid() == 0:
        options.update(user=uid, group=gid)
    process = None
    try:
        process = subprocess.Popen(command, **options)
        # 22/12/2026: stopped by the plugin's unload (owned_processes) instead of outliving it.
        owned_processes.track(process)
        deadline = time.monotonic() + timeout
        while process.poll() is None:
            if cancel.is_set():
                process.terminate()
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait(timeout=3)
                raise InterruptedError("Installation Flatpak annulée")
            if time.monotonic() >= deadline:
                process.kill(); process.wait(timeout=3)
                raise TimeoutError("Installation Flatpak trop longue")
            time.sleep(.2)
        if process.returncode:
            log.seek(0)
            lines=log.read(128*1024).strip().splitlines()
            raise RuntimeError((lines[-1] if lines else "échec Flatpak")[:400])
    finally:
        if process is not None:
            owned_processes.untrack(process)
        log.close()


def _sevenzip_member_size(archive: Path, sevenzip: str, member: str) -> int:
    """The listed size of one member of a 7z archive (0 when absent). RetroArch.7z holds thousands of files (assets,
    menus): only the AppImage's own entry is read, nothing is extracted."""
    listed=subprocess.run([sevenzip,"l","-slt","--",str(archive),member],stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          text=True,timeout=120,check=False)
    if listed.returncode: return 0
    for block in listed.stdout.split("\n\n"):
        fields={line.split(" = ",1)[0]:line.split(" = ",1)[1] for line in block.splitlines() if " = " in line}
        if fields.get("Path")==member and fields.get("Folder")!="+":
            try: return int(fields.get("Size","0"))
            except ValueError: return 0
    return 0


def _fetch(manifest: dict, url: str, dest: Path, expected: str, cancel, progress, home: Path) -> dict:
    """The manifest's file at ``dest``: downloaded, or moved from the update ROMDeck just fetched and measured
    (emulator_updates.prefetch_unsigned, a source without published digests)."""
    prefetched=manifest.get("_prefetched")
    if prefetched:
        source=Path(prefetched)
        folder=Path(home).resolve()/"Applications"
        if source.is_symlink() or not source.is_file() or source.parent.resolve()!=folder:
            raise ValueError(f"Mise à jour {manifest['label']} téléchargée introuvable")
        os.replace(source,dest)
        return {"bytes":dest.stat().st_size}
    return download_file(url,dest,manifest["allowed_hosts"],expected,cancel,progress)


def install(plan_data: dict, home: Path, cancel, progress, manifest_override: dict | None = None) -> dict:
    """Install exactly the previewed application, then verify its user installation.

    ``manifest_override``: a newer release of a ROMDeck portable emulator (emulator_updates.py), checked the same way."""
    system = plan_data.get("system")
    adapter = plan_data.get("adapter")
    app_id = plan_data.get("app_id")
    if plan_data.get("backend")=="appimage":
        manifest=manifest_override or plan_data.get("_manifest") or PORTABLE_APPS.get(str(adapter),{})
        if manifest_override is None and plan_data.get("_manifest") is not None:
            manifest_override=manifest
        target=_portable_target(Path(home),manifest) if manifest else None
        if (system not in SYSTEMS or not manifest or app_id!=manifest.get("app_id")
                or plan_data.get("url")!=manifest.get("url")
                or plan_data.get("sha256")!=manifest.get("sha256")
                or plan_data.get("size")!=manifest.get("size")
                or target is None or plan_data.get("target")!=str(target)
                or not within(target,Path(home).resolve()/"Applications")):
            raise ValueError("Aperçu d'installation d'émulateur portable invalide")
        if cancel.is_set():raise InterruptedError()
        target.parent.mkdir(parents=True,exist_ok=True)
        previous_source_backup=None;broken_image=None;seeded=[];target_existed=target.exists() or target.is_symlink()
        if target.exists() and target.is_file() and not target.is_symlink() \
                and target.stat().st_size==manifest["size"] and _sha256(target)==manifest["sha256"]:
            target.chmod(0o700)
        else:
            if not manifest.get("_prefetched"): _check_space(Path(home),manifest)
            previous=""
            if target.exists() and target.is_file() and not target.is_symlink():
                digest=_sha256(target)
                if digest in manifest.get("previous_sha256",()): previous=digest
            if ((target.exists() or target.is_symlink()) and not previous and plan_data.get("repair")
                    and _repairable_image(manifest) and target.is_file() and not target.is_symlink()
                    and broken_romdeck_appdir(Path(home).resolve()/"Applications"/manifest["appdir"],manifest["frontend"])):
                # 25/12/2026: the damaged image of a ROMDeck copy being repaired: set aside, then downloaded again.
                progress(4,"emulator-repair",0,f"Réparation de {manifest['label']} : copie endommagée mise de côté")
                broken_image=_set_aside_broken(Path(home),target,manifest["label"],_sha256(target),"AppImage")
                target_existed=False
            if (target.exists() or target.is_symlink()) and not previous:
                raise FileExistsError(f"La destination {manifest['label']} existe déjà ; aucun écrasement")
            staging=target.parent/(".romdeck-"+str(manifest.get("sha256") or manifest.get("archive_sha256") or "")[:16]+".AppImage")
            # What a stop left here is taken again: a complete download is kept, anything else is dropped.
            _drop_leftover(staging,"" if manifest.get("archive") in ("7z-appimage","zip-appimage","zip-binary")
                           else str(manifest.get("sha256") or ""))
            progress(10,"emulator-download",5,f"Téléchargement de l’AppImage {manifest['label']} officiel")
            archive=None
            try:
                if manifest.get("archive")=="7z-appimage":
                    archive=target.parent/(".romdeck-"+manifest["archive_sha256"][:16]+".7z")
                    _drop_leftover(archive,manifest["archive_sha256"])
                    result=_fetch(manifest,manifest["url"],archive,manifest["archive_sha256"],cancel,progress,Path(home))
                    if result["bytes"]!=manifest["archive_size"] or _sha256(archive)!=manifest["archive_sha256"]:
                        raise ValueError(f"L’archive {manifest['label']} diffère du manifeste ROMDeck")
                    from .game_acquisition import _ensure_sevenzip,_extract_archive_member
                    from .retroarch_portable import seed_home
                    tools=Path(home).resolve()/"homebrew/data/ROMDeck/tools"
                    sevenzip=_ensure_sevenzip(tools,cancel,progress)
                    progress(60,"emulator-extract",50,f"Extraction de l’AppImage {manifest['label']}")
                    member_size=manifest["size"]
                    if member_size is None:
                        # An update without a published digest: the image's size is the one the archive lists.
                        member_size=_sevenzip_member_size(archive,sevenzip,manifest["member"])
                        if not 1024*1024<member_size<=512*1024*1024:
                            raise ValueError(f"L’archive {manifest['label']} ne contient pas l’AppImage attendue")
                    _extract_archive_member(archive,(manifest["member"],Path(manifest["member"]).name,member_size),
                                            staging,sevenzip,"7z",cancel)
                    progress(75,"emulator-extract",80,f"Menus et profils de manettes de {manifest['label']} (dossiers absents seulement)")
                    seeded=seed_home(archive,Path(home).resolve(),sevenzip,_owner(Path(home))[:2])
                    if manifest.get("sha256") is None:
                        # An update from a source without digests (emulator_updates.prefetch_unsigned): the archive
                        # was measured on download; the image inside becomes this version's reference.
                        manifest["sha256"]=_sha256(staging);manifest["size"]=staging.stat().st_size
                    if _sha256(staging)!=manifest["sha256"] or staging.stat().st_size!=manifest["size"]:
                        raise ValueError(f"L’AppImage {manifest['label']} diffère du manifeste ROMDeck")
                elif manifest.get("archive") in ("zip-appimage","zip-binary"):
                    archive=target.parent/(".romdeck-"+manifest["archive_sha256"][:16]+".zip")
                    _drop_leftover(archive,manifest["archive_sha256"])
                    result=_fetch(manifest,manifest["url"],archive,manifest["archive_sha256"],cancel,progress,Path(home))
                    if result["bytes"]!=manifest["archive_size"] or _sha256(archive)!=manifest["archive_sha256"]:
                        raise ValueError(f"L’archive {manifest['label']} diffère du manifeste ROMDeck")
                    progress(60,"emulator-extract",50,f"Extraction de l’AppImage {manifest['label']}")
                    _zip_image(archive,staging,manifest,cancel)
                    if manifest.get("sha256") is None:
                        # An update (emulator_updates.py): GitHub's digest covers the ZIP just checked; the image
                        # inside becomes this version's reference.
                        manifest["sha256"]=_sha256(staging);manifest["size"]=staging.stat().st_size
                    if _sha256(staging)!=manifest["sha256"] or staging.stat().st_size!=manifest["size"]:
                        raise ValueError(f"L’AppImage {manifest['label']} diffère du manifeste ROMDeck")
                else:
                    seeded=[]
                    result=_fetch(manifest,manifest["url"],staging,manifest["sha256"],cancel,progress,Path(home))
                    if result["bytes"]!=manifest["size"] or _sha256(staging)!=manifest["sha256"]:
                        raise ValueError(f"L’AppImage {manifest['label']} diffère du manifeste ROMDeck")
                with staging.open("rb") as stream:header=stream.read(6)
                if manifest.get("archive")=="tar.xz":
                    if header!=b"\xfd7zXZ\x00":raise ValueError(f"L’archive {manifest['label']} n’est pas un tar.xz")
                elif manifest.get("archive")=="tar.gz-tree":
                    if header[:2]!=b"\x1f\x8b":raise ValueError(f"L’archive {manifest['label']} n’est pas un tar.gz")
                elif manifest.get("archive")=="tar.xz-tree":
                    if header!=b"\xfd7zXZ\x00":raise ValueError(f"L’archive {manifest['label']} n’est pas un tar.xz")
                elif manifest.get("archive")=="zip-tree":
                    if header[:4]!=b"PK\x03\x04":raise ValueError(f"L’archive {manifest['label']} n’est pas un ZIP")
                elif header[:4]!=b"\x7fELF":raise ValueError(f"L’AppImage {manifest['label']} n’est pas un ELF Linux")
                uid,gid,_=_owner(Path(home));os.chown(staging,uid,gid)
                staging.chmod(0o600 if manifest.get("archive") in ("tar.xz","tar.gz-tree","tar.xz-tree","zip-tree") else 0o700)
                if previous:
                    previous_source_backup=_eden_backup_path(Path(home),f"{manifest['label']}-{previous[:12]}.AppImage")
                    os.replace(target,previous_source_backup)
                os.replace(staging,target)
            except BaseException:
                # A repair that could not download the new image leaves the damaged one where it was.
                if broken_image is not None and broken_image.exists() and not (target.exists() or target.is_symlink()):
                    os.replace(broken_image,target);broken_image=None
                raise
            finally:
                staging.unlink(missing_ok=True)
                if archive is not None: archive.unlink(missing_ok=True)
        progress(90,"emulator-verify",92,f"AppImage {manifest['label']} vérifié ; préparation du runtime local")
        try:
            eden_runtime=prepare_portable_runtime(Path(home),str(adapter),manifest_override)
        except Exception:
            if previous_source_backup and previous_source_backup.exists():
                target.unlink(missing_ok=True)
                os.replace(previous_source_backup,target)
            elif not target_existed:
                target.unlink(missing_ok=True)
                if broken_image is not None and broken_image.exists() and not target.exists():
                    os.replace(broken_image,target)
            raise
        try:
            from .emulator_updates import write_record
            write_record(Path(home),manifest)
        except (OSError,KeyError,TypeError):
            pass
        uid,gid,_=_owner(Path(home))
        try: os.chown(Path(home).resolve()/"Applications"/manifest["appdir"]/".romdeck-portable.json",uid,gid)
        except OSError: pass
        switch_assets=prepare_eden_switch_assets(Path(home)) if adapter in EDEN_FAMILY else {}
        try: pruned=prune_emulator_backups(Path(home),manifest["label"])
        except OSError: pruned=[]
        result={"installed":True,"system":system,"emulator_system":system,
                "adapter":adapter,"app_id":app_id,"source":manifest["source"],
                "version":manifest["version"],"target":str(target),
                "sha256":manifest["sha256"],"runtime":eden_runtime,
                "switch_assets":switch_assets}
        if seeded: result["config_seeded"]=seeded
        if eden_runtime.get("state")=="repaired" or broken_image is not None:
            result["repaired"]=True
            result["broken_backups"]=[str(item) for item in (eden_runtime.get("broken_backup"),broken_image) if item]
        if previous_source_backup: result["previous_source_backup"]=str(previous_source_backup)
        if pruned: result["pruned_backups"]=pruned
        return result
    flatpak = plan_data.get("_flatpak")
    if (system not in SYSTEMS or adapter not in FLATPAK_APPS
            or app_id not in FLATPAK_APPS[adapter] or flatpak != _flatpak_binary()):
        raise ValueError("Aperçu d'installation d'émulateur invalide")
    if cancel.is_set():
        raise InterruptedError()
    if _app_installed(flatpak, app_id, Path(home)):
        raise RuntimeError("L'émulateur Flatpak est déjà installé ; relancez la détection automatique")
    if plan_data.get("remote_required"):
        progress(8, "flatpak-remote", 0, "Ajout de la source officielle Flathub")
        _run_cancelable([flatpak, "--user", "remote-add", "--if-not-exists",
                         "flathub", FLATHUB_REPOSITORY], Path(home), cancel, 120)
    progress(20, "emulator-download", 5, f"Installation de {app_id} depuis Flathub")
    _run_cancelable([flatpak, "--user", "install", "--noninteractive",
                     "flathub", app_id], Path(home), cancel)
    progress(92, "emulator-verify", 90, "Vérification du paquet installé")
    if not _app_installed(flatpak, app_id, Path(home)):
        raise RuntimeError("Flatpak n'a pas confirmé l'installation de l'émulateur")
    return {"installed": True, "system": system, "emulator_system": system,
            "adapter": adapter, "app_id": app_id, "source": "Flathub"}


def update(plan_data: dict, home: Path, cancel, progress) -> dict:
    system=plan_data.get('system');adapter=plan_data.get('adapter');app_id=plan_data.get('app_id')
    flatpak=plan_data.get('_flatpak');expected=plan_data.get('latest_commit')
    if (system not in SYSTEMS or adapter not in FLATPAK_APPS or app_id not in FLATPAK_APPS[adapter]
            or flatpak!=_flatpak_binary() or not expected):
        raise ValueError("Aperçu de mise à jour d'émulateur invalide")
    if cancel.is_set(): raise InterruptedError()
    current=update_plan(system,Path(home))
    if (not current.get('allowed') or current.get('app_id')!=app_id
            or current.get('installed_commit')!=plan_data.get('installed_commit')
            or current.get('latest_commit')!=expected):
        raise ValueError("L'état de l'émulateur ou de Flathub a changé ; revérifiez la mise à jour")
    progress(15,'emulator-update-download',5,f'Mise à jour de {app_id} depuis Flathub')
    # 25/12/2026: the exact commit checked in the preview, not whatever Flathub publishes in the meantime.
    _run_cancelable(flatpak_update_command(flatpak,app_id,expected),Path(home),cancel)
    progress(94,'emulator-update-verify',90,"Vérification du commit Flatpak installé")
    installed=_value([flatpak,'--user','info','--show-commit',app_id],Path(home))
    if installed!=expected: raise RuntimeError("Flatpak n'a pas confirmé le commit attendu")
    return {'updated':True,'emulator_system':system,'system':system,'adapter':adapter,
            'app_id':app_id,'source':'Flathub','kind':'flatpak','previous_commit':plan_data['installed_commit'],
            'installed_commit':installed,'previous':str(plan_data.get('installed_version') or ''),
            'version':_flatpak_version_or_blank(flatpak,app_id,Path(home))}


def _flatpak_version_or_blank(flatpak: str, app_id: str, home: Path) -> str:
    try: return _flatpak_version(flatpak,app_id,home)
    except (OSError,subprocess.SubprocessError): return ""


def flatpak_update_command(flatpak: str, app_id: str, commit: str) -> list[str]:
    """`flatpak update` pinned to one Flathub commit: the newer one an update checked, or the previous one a rollback
    puts back (Flathub keeps the earlier commits of an application)."""
    if not re.fullmatch(r"[0-9a-f]{64}",str(commit or "")):
        raise ValueError("Commit Flatpak invalide")
    return [flatpak,'--user','update','--noninteractive',f'--commit={commit}',app_id]
