"""Kyty PS5-Native, offered by ROMDeck as the player's choice, with its own plugin (29/11/2026).

KytyPS5-Native (superkeka, GPL-2.0, https://github.com/superkeka/KytyPS5-Native) runs PS5 games on the PS5 chip of the
BC-250. Its own Decky plugin does the whole job, as root and on the player's action: it installs the emulator, sets the kernel
(GTT 14 GiB, amdgpu options) and asks for a reboot, installs its helper service, scans a games folder and makes the Steam
shortcuts. ROMDeck does not redo any of that. It shows where things stand, read without writing anything, and asks Decky to
install the plugin from one pinned release whose SHA-256 it checks first; Decky then shows its own confirmation and installs.
ROMDeck provides no PS5 game, firmware or Sony file.
"""
from __future__ import annotations

import glob
import hashlib
import json
import re
import urllib.request
from pathlib import Path

from .netconnect import tls_context

PLUGIN_NAME = 'KytyPS5-Native'
REPO = 'https://github.com/superkeka/KytyPS5-Native'
# The latest stable release on 29/11/2026 (the others are nightly prereleases); digest as GitHub publishes it, checked here
# on the downloaded zip (43 488 bytes).
RELEASE = 'KytyPS5-Native-2026-11-28-b4520f4'
ASSET = f'{RELEASE}-Decky.zip'
URL = f'{REPO}/releases/download/{RELEASE}/{ASSET}'
SHA256 = '6d1c1e31baebe493aacc87febcdcaa149c716c0925588a80750e2f743b31afc1'
SIZE = 43488
LICENSE = 'GPL-2.0'
# What its plugin sets (its main.py: GTT_PAGES, AMDGPU), read back here only to say whether it is done.
GTT_PAGES = '3670016'
AMDGPU = {'sched_policy': '2', 'vm_update_mode': '0', 'cwsr_enable': '0'}
PS5_DEVICES = ('0x13fe', '0x13da')   # BC-250, PS5


def _read(path: Path | str) -> str:
    try:
        return Path(path).read_text(encoding='utf-8', errors='replace').strip()[:4096]
    except OSError:
        return ''


def ps5_apu(sys_root: str = '/sys') -> bool:
    for device in glob.glob(f'{sys_root}/class/drm/card*/device'):
        if _read(f'{device}/vendor') == '0x1002' and _read(f'{device}/device') in PS5_DEVICES:
            return True
    return False


GTT_WANTED_MIB = int(GTT_PAGES) * 4096 // (1 << 20)


def video_memory(sys_root: str = '/sys') -> dict:
    """VRAM the BIOS reserves and GTT the kernel gives, in MiB, on the PS5 chip (test console 29/11/2026: 4096 MiB reserved left
    11 673 MiB of GTT for Kyty's 14 GiB, and only the BIOS video memory setting, set at the console, changes it)."""
    for device in glob.glob(f'{sys_root}/class/drm/card*/device'):
        if _read(f'{device}/vendor') == '0x1002' and _read(f'{device}/device') in PS5_DEVICES:
            def mib(name: str) -> int:
                value = _read(f'{device}/{name}')
                return int(value) // (1 << 20) if value.isdigit() else 0
            vram, gtt = mib('mem_info_vram_total'), mib('mem_info_gtt_total')
            return {'vram_mib': vram, 'gtt_mib': gtt, 'gtt_wanted_mib': GTT_WANTED_MIB,
                    'gtt_short': bool(gtt) and gtt < GTT_WANTED_MIB * 95 // 100}
    return {}


def kernel_rows(sys_root: str = '/sys', proc_root: str = '/proc') -> list[dict]:
    gtt = _read(f'{sys_root}/module/ttm/parameters/pages_limit')
    if gtt in ('', '0'):
        found = re.findall(r'ttm\.pages_limit=(\d+)', _read(f'{proc_root}/cmdline'))
        gtt = found[-1] if found else ''
    rows = [{'key': 'gtt', 'label': 'GTT 14 Gio', 'want': GTT_PAGES, 'active': gtt}]
    rows += [{'key': key, 'label': f'amdgpu {key}={want}', 'want': want,
              'active': _read(f'{sys_root}/module/amdgpu/parameters/{key}')} for key, want in AMDGPU.items()]
    for row in rows:
        row['ok'] = row['active'] == row['want']
    return rows


def _games(folder: Path) -> int:
    count = 0
    try:
        entries = list(folder.iterdir())[:2000]
    except OSError:
        return 0
    for entry in entries:
        if entry.name.endswith('.zar') and entry.is_file():
            count += 1
        elif entry.is_dir() and (entry / 'sce_sys' / 'param.json').is_file():
            count += 1
    return count


def status(home: Path, sys_root: str = '/sys', proc_root: str = '/proc') -> dict:
    """Where Kyty stands on this console, read only."""
    plugin = home / 'homebrew' / 'plugins' / PLUGIN_NAME
    installed = (plugin / 'plugin.json').is_file()
    emulator = home / '.local/share/KytyPS5-Native/kyty'
    try:
        settings = json.loads(_read(home / 'homebrew' / 'settings' / PLUGIN_NAME / 'settings.json') or '{}')
    except ValueError:
        settings = {}
    games_dir = Path(str(settings.get('games_dir') or '') or home / 'Games') if isinstance(settings, dict) else home / 'Games'
    apu = ps5_apu(sys_root)
    rows = kernel_rows(sys_root, proc_root)
    # test console 29/11/2026: Kyty's default games folder, ~/Games, is where GameDeck installs PC games (hundreds of GB walked at
    # each search, no PS5 game). Said on the card, with a folder of its own to choose in Kyty.
    shared = games_dir.resolve() == (home / 'Games').resolve() if isinstance(games_dir, Path) else False
    return {
        'pinned': {'release': RELEASE, 'url': URL, 'sha256': SHA256, 'size': SIZE, 'license': LICENSE, 'source': REPO,
                   'name': PLUGIN_NAME},
        'ps5_apu': apu,
        'plugin_installed': installed,
        'plugin_release': _read(plugin / 'RELEASE')[:80] if installed else '',
        'emulator_installed': (emulator / 'kyty_emulator').is_file(),
        'emulator_version': _read(emulator / 'VERSION')[:80],
        # Off the PS5 chip Kyty runs on its Vulkan path and needs no kernel setting (its main.py, _ps5_apu).
        'kernel': rows if apu else [],
        'kernel_ok': all(row['ok'] for row in rows) if apu else True,
        'games_dir': str(games_dir)[:300],
        'games': _games(games_dir),
        'games_dir_shared': shared,
        'games_dir_suggested': str(home / 'Games' / 'PS5')[:300],
        'video_memory': video_memory(sys_root) if apu else {},
    }


def check_release(opener=urllib.request.urlopen) -> dict:
    """Downloads the pinned zip and checks its SHA-256 before ROMDeck asks Decky to install it (Decky checks it again)."""
    digest = hashlib.sha256()
    size = 0
    try:
        # Decky's own OpenSSL has no CA bundle on CachyOS/SteamOS: use ROMDeck's shared verifying context.
        with opener(URL, timeout=30, context=tls_context()) as response:
            while True:
                chunk = response.read(1 << 16)
                if not chunk:
                    break
                size += len(chunk)
                if size > SIZE * 4:
                    return {'ok': False, 'error': 'Archive du plugin Kyty plus grosse qu’annoncé'}
                digest.update(chunk)
    except OSError as error:
        return {'ok': False, 'error': f'Release Kyty injoignable : {str(error)[:120]}'}
    if digest.hexdigest() != SHA256:
        return {'ok': False, 'error': 'Empreinte inattendue pour l’archive du plugin Kyty : installation refusée'}
    return {'ok': True, 'url': URL, 'sha256': SHA256, 'release': RELEASE, 'name': PLUGIN_NAME, 'size': size}
