"""Titles a player says (design review, 20/12/2026).

The same rule as the interface's src/romTitle.ts, itself NovaHome's (src/storeMerge.ts, MIT): what is between brackets and
parentheses goes, a final version (« v1.1 ») goes, No-Intro's « Legend of Zelda, The » is put back in order; a title that
would be empty keeps its name. A file's slug (« chroma-circuit ») is written as words. Used for the Steam shortcuts' names."""
from __future__ import annotations

import re

_ARTICLE = re.compile(r"^(.+?),\s*(The|A|An|Le|La|Les|L')\b\s*(.*)$", re.I)
_SLUG = re.compile(r"^[a-z0-9]+(?:[-_][a-z0-9]+)+$")


def rom_title(title) -> str:
    raw = re.sub(r"\s+", " ", str(title or "")).strip()
    text = re.sub(r"\[[^\]]*\]", " ", raw)
    text = re.sub(r"\([^()]*\)", " ", text)
    text = re.sub(r"[\[\]()]", " ", text)
    text = re.sub(r"\s+[-–—]?\s*v\d+(?:\.\d+)*[a-z]?\s*$", "", text, flags=re.I)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"[\s,:;–—-]+$", "", text).strip()
    match = _ARTICLE.match(text)
    if match:
        text = re.sub(r"\s+", " ", f"{match[2]} {match[1]}{' ' + match[3] if match[3] else ''}").strip()
    return text if len(text) >= 2 else raw


def readable_title(title) -> str:
    clean = rom_title(title)
    if _SLUG.match(clean):
        return " ".join(word[:1].upper() + word[1:] for word in re.split(r"[-_]+", clean))
    return clean
