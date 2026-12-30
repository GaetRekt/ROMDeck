"""Steam's interface language, read from Steam's own registry file, for the emulators' menus (30/12/2026).

Field report of 30/12/2026 (Steam in French): RetroArch's and DuckStation's menus were in English (EmuDeck leaves
RetroArch's « user_language » at 0). ROMDeck gives the language of Steam to the session only, never to the player's own
configuration, and only for languages whose letters the emulators' default menu fonts draw (Latin alphabet).
"""
from __future__ import annotations

import re
from pathlib import Path

# libretro.h, enum retro_language.
RETROARCH_LANGUAGES = {'french': 2, 'spanish': 3, 'latam': 3, 'german': 4, 'italian': 5, 'dutch': 6,
                       'brazilian': 7, 'portuguese': 8, 'polish': 14, 'turkish': 18}
# DuckStation's translation names ([Main] Language).
DUCKSTATION_LANGUAGES = {'french': 'fr', 'spanish': 'es-ES', 'latam': 'es', 'german': 'de', 'italian': 'it',
                         'dutch': 'nl', 'brazilian': 'pt-BR', 'portuguese': 'pt-PT', 'polish': 'pl', 'turkish': 'tr'}
_LANGUAGE = re.compile(r'^\s*"language"\s+"([A-Za-z_]{2,24})"\s*$', re.I | re.M)


def steam_language(home: Path | None) -> str:
    """« french », « german »… as Steam names it; '' when unknown."""
    root = Path(home or Path.home())
    for candidate in (root / '.steam/registry.vdf', root / '.steam/steam/registry.vdf'):
        try:
            if candidate.is_file() and candidate.stat().st_size <= 4 * 1024 * 1024:
                found = _LANGUAGE.search(candidate.read_text(encoding='utf-8', errors='replace'))
                if found: return found.group(1).lower()
        except OSError:
            continue
    return ''


def retroarch_language(home: Path | None) -> int:
    """RetroArch's « user_language » for Steam's language, 0 (English, RetroArch's default) when not covered."""
    return RETROARCH_LANGUAGES.get(steam_language(home), 0)


def duckstation_language(home: Path | None) -> str:
    return DUCKSTATION_LANGUAGES.get(steam_language(home), '')
