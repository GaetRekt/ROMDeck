"""Public rooms and servers of the emulators, on the game's page (request, 22/11/2026 21:10 UTC).

« Faire ça sur les émulateurs où il y a des serveurs publics rejoignables, intégré sur les pages des jeux concernés » :
the same list as GameDeck's server list at launch, for the emulators whose public list exists (measured from the test machine
on 23/11/2026, docs/MULTIJOUEUR-CONSOLES.md):

- RetroArch: http://lobby.libretro.com/list/ (HTTPS does not answer) — game name and CRC, core, versions, country,
  password, whether the host is directly reachable (`connectable`) or behind the MITM relay;
- Eden: https://api.ynet-fun.xyz/lobby (Eden's own `web_api_url`) — rooms with the game's title ID, players/places,
  password, address and port;
- Dolphin: https://lobby.dolphin-emu.org/v0/list — sessions with the disc ID, region, players, version, traversal;
- PPSSPP: http://metadata.ppsspp.org/adhoc-servers.json (PPSSPP's `AdhocServerListUrl`) — ad hoc servers, not games;
- Ryubing: https://ldn.ryujinx.app/api/public_games (its LDN master server, 30/11/2026) — local wireless games with
  the title ID, the game's version, players/places, public or private group, and whether it still accepts players.

Anonymous GET requests only, nothing about the player is sent. Each list is kept for a minute, bounded in size and
time. Addresses never leave the backend: the page gets rows with an opaque id, and joining resolves that id again
from the list itself (service.join_public_lobby), so nothing the page sends can point ROMDeck at another host.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import threading
import time
import unicodedata
from urllib.request import Request

from .netconnect import opener as _net_opener

SOURCES = {
    'retroarch': 'http://lobby.libretro.com/list/',
    'eden': 'https://api.ynet-fun.xyz/lobby',
    'dolphin-emu': 'https://lobby.dolphin-emu.org/v0/list',
    'ppsspp': 'http://metadata.ppsspp.org/adhoc-servers.json',
    'ryujinx': 'https://ldn.ryujinx.app/api/public_games',
}
LABELS = {'retroarch': 'Salons RetroArch publics', 'eden': 'Salons Eden publics',
          'dolphin-emu': 'Sessions Dolphin publiques', 'ppsspp': 'Serveurs ad hoc PPSSPP',
          'ryujinx': 'Parties sans fil local Ryubing'}
CACHE_SECONDS = 60
TIMEOUT = 8
MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 200
USER_AGENT = 'ROMDeck-public-lobbies'
_cache: dict[str, tuple[float, list]] = {}
_lock = threading.Lock()


def _text(value, limit: int = 120) -> str:
    text = ''.join(ch for ch in str(value if value is not None else '') if ch.isprintable() or ch == ' ')
    return re.sub(r'\s+', ' ', text).strip()[:limit]


def _int(value, low: int = 0, high: int = 1 << 31) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        return 0
    return number if low <= number <= high else 0


def normalize_title(value: str) -> str:
    """« Pokemon - Emerald Version (USA, Europe) » → « pokemon emerald version »: accents, brackets and tags out."""
    text = unicodedata.normalize('NFKD', str(value or '')).encode('ascii', 'ignore').decode('ascii').lower()
    text = re.sub(r'\([^)]*\)|\[[^\]]*\]', ' ', text)
    return re.sub(r'[^a-z0-9]+', ' ', text).strip()


def public_host(value: str) -> str:
    """A public IPv4 address, or a host name (PPSSPP servers): never a private, loopback or reserved address."""
    text = str(value or '').strip()
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return text.lower() if re.fullmatch(r'(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}', text.lower()) else ''
    return str(address) if address.version == 4 and address.is_global else ''


def fill_state(players: int, maximum: int) -> str:
    if maximum <= 0:
        return 'open' if players > 0 else 'unknown'
    if players <= 0:
        return 'empty'
    if players >= maximum:
        return 'full'
    if players * 4 >= maximum * 3:   # GameDeck's rule (rc678): « presque plein » from 75 % of the places
        return 'almost'
    return 'open'


def _row_id(adapter: str, *parts) -> str:
    return hashlib.sha256(('\0'.join([adapter, *[str(part) for part in parts]])).encode()).hexdigest()[:20]


def _core_key(value: str) -> str:
    """« Genesis Plus GX » and « genesis_plus_gx_libretro » → « genesisplusgx »."""
    text = re.sub(r'_libretro$', '', str(value or '').lower())
    return re.sub(r'[^a-z0-9]', '', text)


DOLPHIN_HOST_CODE = re.compile(r'[0-9A-Za-z]{8}')
RELAY_SESSION = re.compile(r'[A-Za-z0-9+/=]{8,64}')


def parse_retroarch(data, game: dict) -> list[dict]:
    rows = []
    for item in data if isinstance(data, list) else []:
        raw = item.get('fields') if isinstance(item, dict) and isinstance(item.get('fields'), dict) else None
        if raw is None:
            continue
        crc = _text(raw.get('game_crc'), 8).upper()
        name = _text(raw.get('game_name'))
        match = bool(game.get('crc32') and crc == game['crc32']) or (
            not crc.strip('0') and bool(name) and normalize_title(name) == normalize_title(game.get('title', '')))
        core_ok = not game.get('core') or _core_key(raw.get('core_name')) == _core_key(game['core'])
        players = _int(raw.get('player_count'), 0, 64)
        host = public_host(raw.get('ip'))
        port = _int(raw.get('port'), 1024, 65535)
        password = raw.get('has_password') is True
        connectable = raw.get('connectable') is True
        # A room behind RetroArch's relay (host_method 3) is listed `connectable` too, but its host sits behind NAT:
        # it is joined at the relay with its session (`--mitm-session`), never at the host's own address
        # (lobby.libretro.com, 23/11/2026: five relayed rooms among 26).
        session = _text(raw.get('mitm_session'), 64)
        relay_host, relay_port = public_host(raw.get('mitm_ip')), _int(raw.get('mitm_port'), 1024, 65535)
        relayed = (_int(raw.get('host_method'), 0, 9) == 3 and bool(RELAY_SESSION.fullmatch(session))
                   and bool(relay_host and relay_port))
        if relayed:
            host, port = relay_host, relay_port
        else:
            session = ''
        reason = ('Protégé par un mot de passe' if password else
                  'Hôte injoignable : ni ouvert ni relayé' if not connectable and not relayed else
                  'Autre jeu ou autre fichier que le tien' if not match else
                  f'Il faut le cœur {_text(raw.get("core_name"), 40)}' if not core_ok else
                  'Adresse de l’hôte non publique' if not (host and port) else '')
        rows.append({'id': _row_id('retroarch', raw.get('id'), host, port), 'name': _text(raw.get('username'), 40) or 'Anonymous',
                     'game': name, 'match': match, 'players': players, 'maxPlayers': 0, 'password': password,
                     'country': _text(raw.get('country'), 2).upper(), 'version': _text(raw.get('retroarch_version'), 20),
                     'detail': ' · '.join(part for part in (_text(raw.get('core_name'), 40), _text(raw.get('core_version'), 30),
                                                            'relais RetroArch' if relayed else '') if part),
                     'fill': fill_state(players, 0), 'joinable': not reason, 'reason': reason,
                     '_host': host, '_port': port, '_session': session})
    return rows


# « Use Game Version: v4.0.1 » in a room's description (EU Official, 23/11/2026).
ROOM_GAME_VERSION = re.compile(r'(?i)\bversion\b[^0-9]{0,12}v?(\d{1,2}\.\d{1,2}(?:\.\d{1,2})?)\b')


def parse_eden(data, game: dict) -> list[dict]:
    rows = []
    wanted = str(game.get('title_id') or '').upper()
    for raw in (data.get('rooms') if isinstance(data, dict) and isinstance(data.get('rooms'), list) else []):
        if not isinstance(raw, dict):
            continue
        preferred = raw.get('preferredGameId')
        # « All Games Welcome » rooms announce 0xFFFFFFFFFFFFFFFF (Eden lobby, 23/11/2026)
        title_id = ('' if not preferred or _int(preferred, 0, (1 << 64) - 1) in (0, (1 << 64) - 1)
                    else f'{_int(preferred, 0, (1 << 64) - 1):016X}')
        members = [member for member in (raw.get('players') if isinstance(raw.get('players'), list) else [])[:254]
                   if isinstance(member, dict)]
        # Who plays this very game in the room (23/11/2026, test console: « All Games » rooms with nobody on Mario Kart):
        # each member announces its running game id.
        in_game = sum(1 for member in members if wanted and member.get('gameId')
                      and f'{_int(member.get("gameId"), 0, (1 << 63) - 1):016X}' == wanted)
        # A room kept for another game is not this game's, even with one member on it (test console, 23/11/2026: « ACNH Only »
        # listed under Mario Kart with « 1 dans ce jeu »); an open room (« All Games ») is when someone plays it there.
        # Several Mario Kart rooms announce another id with the game's name (« 0x01000ABF0C84C000 · Mario Kart 8 Deluxe »).
        named = bool(game.get('title')) and normalize_title(raw.get('preferredGameName')) == normalize_title(game.get('title'))
        match = bool(wanted and (title_id == wanted or named or (in_game and not title_id)))
        # What is played there (23/11/2026: « il manque le jeu par exemple sur les serveurs eden »).
        counts: dict[str, int] = {}
        for member in members:
            name = _text(member.get('gameName'), 60)
            if name:
                counts[name] = counts.get(name, 0) + 1
        playing = [{'name': name, 'count': count} for name, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:4]]
        asked = ROOM_GAME_VERSION.search(f"{raw.get('description') or ''} {raw.get('name') or ''}")
        game_version = asked.group(1) if asked else ''
        mine = str(game.get('version_label') or '').lstrip('vV')
        players = len(raw.get('players')) if isinstance(raw.get('players'), list) else 0
        maximum = _int(raw.get('maxPlayers'), 0, 254)
        host = public_host(raw.get('address'))
        port = _int(raw.get('port'), 1024, 65535)
        password = raw.get('hasPassword') is True
        reason = ('Protégé par un mot de passe' if password else
                  'Salon plein' if maximum and players >= maximum else
                  'Salon d’un autre jeu' if not match else
                  'Adresse du salon non publique' if not (host and port) else '')
        rows.append({'id': _row_id('eden', host, port, raw.get('name')), 'name': _text(raw.get('name'), 80),
                     'game': _text(raw.get('preferredGameName'), 80), 'match': match, 'players': players, 'maxPlayers': maximum,
                     'password': password, 'country': '', 'version': f'réseau v{_int(raw.get("netVersion"), 0, 99)}',
                     'detail': _text(raw.get('description'), 140), 'fill': fill_state(players, maximum),
                     'joinable': not reason, 'reason': reason, 'inGame': in_game, 'playing': playing,
                     'gameVersion': game_version, 'versionDiffers': bool(game_version and mine and game_version != mine),
                     '_host': host, '_port': port})
    return rows


DOLPHIN_ID = re.compile(r'\(([A-Z0-9]{6})(?:,[^)]*)?\)\s*$')


def parse_dolphin(data, game: dict) -> list[dict]:
    rows = []
    wanted = str(game.get('disc_id') or '').upper()
    for raw in (data.get('sessions') if isinstance(data, dict) and isinstance(data.get('sessions'), list) else []):
        if not isinstance(raw, dict):
            continue
        title = _text(raw.get('game'), 120)
        found = DOLPHIN_ID.search(title)
        disc = found.group(1) if found else ''
        match = bool(wanted and disc == wanted) or (not wanted and normalize_title(title) == normalize_title(game.get('title', '')))
        players = _int(raw.get('player_count'), 0, 16)
        password = raw.get('password') is True
        method = _text(raw.get('method'), 12)
        server = _text(raw.get('server_id'), 64)
        port = _int(raw.get('port'), 1024, 65535)
        # Traversal: the server id is the host code Dolphin's traversal server knows (8 characters; a password-protected
        # session publishes it encrypted). Direct: the server id is the host's address.
        code = server if method == 'traversal' and DOLPHIN_HOST_CODE.fullmatch(server) else ''
        host = public_host(server) if method == 'direct' else ''
        reason = ('Protégé par un mot de passe' if password else
                  'Autre jeu ou autre fichier que le tien' if not match else
                  'Partie déjà commencée : Dolphin n’accepte personne en cours de partie' if raw.get('in_game') is True else
                  'Session illisible' if not (code or (host and port)) else '')
        rows.append({'id': _row_id('dolphin-emu', raw.get('server_id'), raw.get('port'), raw.get('name')),
                     'name': _text(raw.get('name'), 40), 'game': DOLPHIN_ID.sub('', title).strip(), 'match': match,
                     'players': players, 'maxPlayers': 0, 'password': raw.get('password') is True,
                     'country': _text(raw.get('region'), 4).upper(), 'version': _text(raw.get('version'), 20),
                     'detail': 'partie en cours' if raw.get('in_game') is True else 'dans le salon',
                     'fill': fill_state(players, 0), 'joinable': not reason, 'reason': reason,
                     '_host': host, '_port': port or 2626, '_code': code})
    return rows


def parse_ppsspp(data, game: dict) -> list[dict]:
    rows = []
    for raw in (data.get('servers') if isinstance(data, dict) and isinstance(data.get('servers'), list) else []):
        if not isinstance(raw, dict):
            continue
        host = public_host(raw.get('host'))
        reason = '' if host else 'Adresse du serveur non publique'
        rows.append({'id': _row_id('ppsspp', host, raw.get('name')), 'name': _text(raw.get('name'), 60), 'game': '',
                     'match': True, 'players': 0, 'maxPlayers': 0, 'password': False,
                     'country': _text(raw.get('location'), 30), 'version': '', 'detail': _text(raw.get('description'), 140),
                     'fill': 'unknown', 'joinable': not reason, 'reason': reason, '_host': host, '_port': 27312})
    return rows


SWITCH_TITLE_ID = re.compile(r'[0-9A-Fa-f]{16}')


def parse_ryujinx(data, game: dict) -> list[dict]:
    """Ryubing's LDN games (ldn.ryujinx.app, 30/11/2026: 41 games, each with title_id, title_version, player_count,
    max_player_count, is_public, status « Joinable », mode « Master Server Proxy »). A game is reached in the game's own
    local wireless menu once Ryubing is in LDN mode: there is no address to give, only the master server."""
    rows = []
    wanted = str(game.get('title_id') or '').upper()
    mine = str(game.get('version_label') or '').lstrip('vV')
    for raw in (data if isinstance(data, list) else [])[:MAX_ROWS * 4]:
        if not isinstance(raw, dict):
            continue
        title_id = str(raw.get('title_id') or '').upper()
        title_id = title_id if SWITCH_TITLE_ID.fullmatch(title_id) else ''
        match = bool(wanted and title_id == wanted) or (
            not wanted and bool(game.get('title')) and normalize_title(raw.get('game_name')) == normalize_title(game.get('title')))
        players = _int(raw.get('player_count'), 0, 64)
        maximum = _int(raw.get('max_player_count'), 0, 64)
        public = raw.get('is_public') is True
        status = _text(raw.get('status'), 30)
        version = _text(raw.get('title_version'), 20)
        reason = ('Groupe privé : il faut la phrase de l’hôte' if not public else
                  'Salon plein' if maximum and players >= maximum else
                  'Partie déjà lancée' if status and status.lower() != 'joinable' else
                  'Partie d’un autre jeu' if not match else '')
        names = [_text(name, 32) for name in (raw.get('players') if isinstance(raw.get('players'), list) else [])[:8]
                 if isinstance(name, str)]
        rows.append({'id': _row_id('ryujinx', raw.get('id'), title_id), 'name': ', '.join(name for name in names if name)[:80]
                     or _text(raw.get('game_name'), 80), 'game': _text(raw.get('game_name'), 80), 'match': match,
                     'players': players, 'maxPlayers': maximum, 'password': not public, 'country': '',
                     'version': _text(raw.get('mode'), 30), 'detail': '',
                     'fill': fill_state(players, maximum), 'joinable': not reason, 'reason': reason,
                     'gameVersion': version, 'versionDiffers': bool(version and mine and version != mine),
                     '_host': 'ldn.ryujinx.app', '_port': 30456})
    return rows


PARSERS = {'retroarch': parse_retroarch, 'eden': parse_eden, 'dolphin-emu': parse_dolphin, 'ppsspp': parse_ppsspp,
           'ryujinx': parse_ryujinx}


def fetch(adapter: str, opener=None, clock=time.monotonic):
    """The source's JSON, kept CACHE_SECONDS; raises OSError/ValueError when unreachable or invalid."""
    url = SOURCES[adapter]
    with _lock:
        cached = _cache.get(adapter)
        if cached and clock() - cached[0] < CACHE_SECONDS:
            return cached[1]
    request = Request(url, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'})
    with (opener or _net_opener().open)(request, timeout=TIMEOUT) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('Liste publique trop grande')
    data = json.loads(raw.decode('utf-8', 'replace'))
    with _lock:
        _cache[adapter] = (clock(), data)
    return data


def lobbies(adapter: str, game: dict, opener=None, clock=time.monotonic) -> dict:
    """Rows for the page (no address), this game's first; `error` when the list could not be read."""
    if adapter not in SOURCES:
        return {'adapter': adapter, 'available': False, 'label': '', 'rows': [], 'error': ''}
    try:
        rows = PARSERS[adapter](fetch(adapter, opener, clock), game)
        error = ''
    except (OSError, ValueError) as exc:
        rows, error = [], f'Liste publique injoignable ({type(exc).__name__})'
    rows.sort(key=lambda row: (not row['match'], not row['joinable'], -int(row.get('inGame') or 0), -row['players'],
                               row['name'].lower()))
    public = [{key: value for key, value in row.items() if not key.startswith('_')} for row in rows[:MAX_ROWS]]
    return {'adapter': adapter, 'available': True, 'label': LABELS[adapter], 'rows': public, 'error': error,
            'matching': sum(1 for row in rows if row['match']), 'total': len(rows)}


PING_ROWS = 24
PING_CACHE_SECONDS = 60
_ping_cache: dict[str, tuple[float, int | None]] = {}
_PING_TIME = re.compile(r'time[=<]([0-9.]+) ?ms')


def system_ping(host: str) -> int | None:
    """Round trip to a room's public host, in ms, with the system's own « ping » (one packet, one second at most).
    The host comes from the public list and is passed as one argument: no shell."""
    import shutil
    import subprocess
    binary = shutil.which('ping')
    if not binary or not host or host.startswith('-'):
        return None
    try:
        done = subprocess.run([binary, '-c', '1', '-W', '1', '-n', host], capture_output=True, text=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    found = _PING_TIME.search(done.stdout or '')
    return max(1, round(float(found.group(1)))) if done.returncode == 0 and found else None


def measure_pings(rows: list[dict], pinger=None, clock=time.monotonic) -> None:
    """`ping` (ms or None) on each row, measured in parallel for the first rows only, kept a minute per host
    (23/11/2026: « ping » like GameDeck's server list)."""
    from .workers import DaemonExecutor
    pinger = pinger or system_ping
    hosts = sorted({row['_host'] for row in rows if row.get('_host')})
    now = clock()
    with _lock:
        missing = [host for host in hosts if host not in _ping_cache or now - _ping_cache[host][0] > PING_CACHE_SECONDS]
    if missing:
        with DaemonExecutor(max_workers=min(12, len(missing))) as pool:
            measured = dict(zip(missing, pool.map(pinger, missing)))
        with _lock:
            for host, value in measured.items():
                _ping_cache[host] = (now, value)
    with _lock:
        for row in rows:
            row['ping'] = _ping_cache.get(row.get('_host') or '', (0, None))[1]


def pings(adapter: str, game: dict, opener=None, clock=time.monotonic, pinger=None) -> dict:
    """Row id → ping (ms or None) for the first rows of the list, asked by the page once the list is shown."""
    if adapter not in SOURCES:
        return {}
    rows = PARSERS[adapter](fetch(adapter, opener, clock), game)
    rows.sort(key=lambda row: (not row['match'], not row['joinable'], -int(row.get('inGame') or 0), -row['players'],
                               row['name'].lower()))
    measure_pings(rows[:PING_ROWS], pinger, clock)
    return {row['id']: row.get('ping') for row in rows[:PING_ROWS]}


def resolve(adapter: str, row_id: str, game: dict, opener=None, clock=time.monotonic) -> dict | None:
    """The full row (with its address) for an id the page sent, read again from the list itself."""
    if adapter not in SOURCES or not re.fullmatch(r'[a-f0-9]{20}', str(row_id or '')):
        return None
    rows = PARSERS[adapter](fetch(adapter, opener, clock), game)
    return next((row for row in rows if row['id'] == row_id), None)


def clear_cache():
    with _lock:
        _cache.clear()
