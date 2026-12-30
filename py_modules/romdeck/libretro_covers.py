"""Fallback box art for games without a catalogue entry (audit G-04, 18/11/2026).

The public libretro thumbnail server (thumbnails.libretro.com, HTTPS, no account) names box
art after the No-Intro / Redump title, which is also the usual ROM file name. ROMDeck only
builds the address; the image is loaded by Steam's browser when the option is turned on."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

BASE = 'https://thumbnails.libretro.com'
# ROMDeck console → libretro playlist (database) name.
PLAYLISTS = {
    'nes': 'Nintendo - Nintendo Entertainment System', 'fds': 'Nintendo - Family Computer Disk System',
    'snes': 'Nintendo - Super Nintendo Entertainment System', 'n64': 'Nintendo - Nintendo 64',
    'gb': 'Nintendo - Game Boy', 'gbc': 'Nintendo - Game Boy Color', 'gba': 'Nintendo - Game Boy Advance',
    'nds': 'Nintendo - Nintendo DS', '3ds': 'Nintendo - Nintendo 3DS', 'virtualboy': 'Nintendo - Virtual Boy',
    'gc': 'Nintendo - GameCube', 'wii': 'Nintendo - Wii', 'pokemini': 'Nintendo - Pokemon Mini',
    'satellaview': 'Nintendo - Satellaview', 'sufamiturbo': 'Nintendo - Sufami Turbo',
    'sms': 'Sega - Master System - Mark III', 'genesis': 'Sega - Mega Drive - Genesis', 'gg': 'Sega - Game Gear',
    'sg1000': 'Sega - SG-1000', 'sega32x': 'Sega - 32X', 'segacd': 'Sega - Mega-CD - Sega CD',
    'saturn': 'Sega - Saturn', 'dreamcast': 'Sega - Dreamcast', 'pico': 'Sega - PICO', 'naomi': 'Sega - Naomi',
    'psx': 'Sony - PlayStation', 'ps2': 'Sony - PlayStation 2', 'psp': 'Sony - PlayStation Portable',
    'ps3': 'Sony - PlayStation 3',
    'pcengine': 'NEC - PC Engine - TurboGrafx 16', 'pcenginecd': 'NEC - PC Engine CD - TurboGrafx-CD',
    'supergrafx': 'NEC - PC Engine SuperGrafx', 'pcfx': 'NEC - PC-FX',
    'atari2600': 'Atari - 2600', 'atari5200': 'Atari - 5200', 'atari7800': 'Atari - 7800',
    'atarilynx': 'Atari - Lynx', 'atarijaguar': 'Atari - Jaguar', 'atarist': 'Atari - ST',
    'colecovision': 'Coleco - ColecoVision', 'intellivision': 'Mattel - Intellivision',
    'vectrex': 'GCE - Vectrex', 'odyssey2': 'Magnavox - Odyssey2', 'channelf': 'Fairchild - Channel F',
    'ngp': 'SNK - Neo Geo Pocket', 'ngpc': 'SNK - Neo Geo Pocket Color', 'neogeocd': 'SNK - Neo Geo CD',
    'wonderswan': 'Bandai - WonderSwan', 'wonderswancolor': 'Bandai - WonderSwan Color',
    'msx': 'Microsoft - MSX', 'msx2': 'Microsoft - MSX2', 'c64': 'Commodore - 64', 'vic20': 'Commodore - VIC-20',
    'amiga': 'Commodore - Amiga', 'amigacd32': 'Commodore - CD32', 'amstradcpc': 'Amstrad - CPC',
    'zxspectrum': 'Sinclair - ZX Spectrum', 'zx81': 'Sinclair - ZX 81', 'x68000': 'Sharp - X68000',
    '3do': 'The 3DO Company - 3DO', 'cdi': 'Philips - CD-i', 'supervision': 'Watara - Supervision',
    'xbox': 'Microsoft - Xbox', 'arcade': 'MAME', 'mame': 'MAME', 'fbneo': 'FBNeo - Arcade Games',
    'neogeo': 'SNK - Neo Geo', 'scv': 'Epoch - Super Cassette Vision', 'gx4000': 'Amstrad - GX4000',
}
# Characters libretro replaces by « _ » in thumbnail file names.
_UNSAFE = str.maketrans({char: '_' for char in '&*/:`<>?\\|"'})


def cover_url(system: str | None, path_or_title: str) -> str:
    playlist = PLAYLISTS.get(str(system or ''))
    stem = Path(str(path_or_title or '')).stem if '/' in str(path_or_title or '') or '.' in Path(str(path_or_title or '')).name else str(path_or_title or '')
    stem = stem.strip()
    if not playlist or not stem or len(stem) > 200:
        return ''
    return f"{BASE}/{quote(playlist)}/Named_Boxarts/{quote(stem.translate(_UNSAFE))}.png"
