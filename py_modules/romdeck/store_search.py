"""Answers of a title search in the catalogue, the known games first (26/12/2026).

Report of the console's store (« Découvrir », ROMDeck alpha.481): « mario », 20 answers asked, gave 18 titles that all
began with « Mario », in the catalogue's alphabetical order; neither Super Mario Bros., 64, Odyssey nor Galaxy. The
store cannot put first a game it never received. A search therefore:

- gathers its candidates from more than the first alphabetical page: the games with the most versions in the catalogue
  (the known ones), then the alphabetical order;
- ranks them by the words found, the same wherever they stand in the name (« Super Mario Bros. » is as good an answer
  to « mario » as « Mario Paint »); a word only begun inside another (« Marionette ») comes after;
- then puts the games the catalogue recognises (an IGDB sheet, an image) before a bare file;
- then breaks ties by renown: IGDB's number of ratings, its rating, the number of versions in the catalogue;
- the title last, so the order never depends on the order the pages came in.

Pure functions: the requests are made by ``Service.store_games`` (sort ``relevance``)."""
from __future__ import annotations

import re
import unicodedata

#: The pages a search reads: (sort, page number). The catalogue caps a page at 60 games.
PAGES = (('variants', 0), ('variants', 1), ('title', 0))
#: Rows handed back at most (every version of each game kept, so the store groups them).
ROWS_MAX = 200

_BRACKETS = re.compile(r'\s*[\(\[][^\)\]]*[\)\]]')


def words(text) -> list[str]:
    """The words of a name: accents and case aside, apostrophes dropped, anything else separates."""
    flat = unicodedata.normalize('NFD', str(text or ''))
    flat = ''.join(char for char in flat if not unicodedata.combining(char)).lower()
    flat = re.sub(r"[’'`]", '', flat)
    return [word for word in re.split(r'[^0-9a-z]+', flat) if word]


# A disc said without brackets (« - Disc 2 », « CD2 », « Disk 2/5 »): the discs of one game are one game (27/12/2026).
_DISC = re.compile(r'(?i)[\s,:;–—-]*\b(?:disc|disk|cd|dvd)\s*#?\s*\d+(?:\s*(?:of|/)\s*\d+)?\b')


def game_key(row: dict) -> str:
    """One game on one console: its console and its title without the tags in brackets nor its disc number (as the
    store groups them)."""
    title = _DISC.sub(' ', _BRACKETS.sub(' ', str(row.get('title') or '')))
    return f"{str(row.get('system') or '').lower()}:{' '.join(words(title))}"


def match_tier(query_words: list[str], title) -> int:
    """0: every word typed is a whole word of the name; 1: every word at least begins one; 2: otherwise."""
    found = words(_BRACKETS.sub(' ', str(title or '')))
    if not query_words:
        return 0
    if all(word in found for word in query_words):
        return 0
    if all(any(name.startswith(word) for name in found) for word in query_words):
        return 1
    return 2


def _number(value, maximum: float) -> float:
    if isinstance(value, bool):
        return 0.0
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return number if 0 <= number <= maximum else 0.0


def recognised(row: dict) -> int:
    """2: an IGDB sheet and an image; 1: one of them; 0: a file the catalogue knows nothing about."""
    sheet = bool(str(row.get('igdb_id') or '').strip()) or _number(row.get('rating_count'), 1e9) > 0
    art = row.get('artwork') if isinstance(row.get('artwork'), dict) else {}
    image = bool(str(row.get('cover_url') or art.get('cover') or '').strip())
    return int(sheet) + int(image)


def rank(query: str, rows: list[dict], limit: int) -> list[dict]:
    """The rows of the ``limit`` best games for ``query``: the best copy of each game in rank order, then their other
    copies."""
    query_words = words(query)
    groups: dict[str, list[dict]] = {}
    seen_ids: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        row_id = str(row.get('id') or '')
        if not row_id or row_id in seen_ids:
            continue
        seen_ids.add(row_id)
        groups.setdefault(game_key(row), []).append(row)

    def order(item):
        key, members = item
        tier = min(match_tier(query_words, member.get('title')) for member in members)
        known = max(recognised(member) for member in members)
        votes = max(_number(member.get('rating_count'), 1e9) for member in members)
        score = max(_number(member.get('rating'), 100) for member in members)
        versions = max(len(members), *(int(_number(member.get('release_count'), 1e6)) for member in members))
        return (tier, -known, -votes, -score, -versions, key)

    def best(member):
        return (match_tier(query_words, member.get('title')), -recognised(member), -_number(member.get('rating_count'), 1e9),
                -_number(member.get('rating'), 100), -_number(member.get('release_count'), 1e6))

    # Test console, 27/12/2026: « Resident Evil 4 | gc » took 7 of the first 8 rows, « Super Mario Bros. | nes » 4. Each game's
    # best copy first, one per game, so distinct games fill the first page; the other copies follow, after every game
    # (a reader that groups by game still finds them, a reader that does not sees them last).
    ranked = sorted(groups.items(), key=order)[:max(1, int(limit))]
    copies = [sorted(members, key=best) for _, members in ranked]  # stable: equal copies keep the catalogue's order
    out = [members[0] for members in copies]
    out.extend(member for members in copies for member in members[1:])
    return out[:ROWS_MAX]
