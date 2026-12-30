"""Optional RomM server: a ROM library the player hosts and opens to this console (PC request of 19/12/2026).

Nothing here runs, and no connection is opened, until the player types an address and an access token. Both live in
``romm.json`` in ROMDeck's data folder (mode 0600, outside the settings so neither the settings export nor the diagnostic
archive carries them). The token is never returned by an RPC, never written to a log or a job, and never sent anywhere but
the configured server: redirects are refused, so it cannot follow a ``Location`` to another host.

HTTPS is the normal case. Plain HTTP is accepted only when every address the server answers on is private (local network,
link-local or the console itself): the socket's peer is checked after each connection.

API used (RomM documentation, docs.romm.app « API authentication », « Client API tokens », « API reference », and the
``rommapp/romm`` sources ``backend/endpoints/{heartbeat,platform}.py``, ``backend/endpoints/roms/__init__.py``,
``backend/endpoints/responses/rom.py``, read on 21/12/2026):

* ``Authorization: Bearer <token>`` (client API token ``rmm_…`` or an OAuth2 access token), or HTTP Basic when the player
  types ``user:password``;
* ``GET /api/heartbeat``: ``SYSTEM.VERSION``, no authentication;
* ``GET /api/platforms``: a plain list (``id``, ``slug``, ``fs_slug``, ``name``, ``display_name``, ``rom_count``);
* ``GET /api/roms?platform_ids=…&search_term=…&limit=…&offset=…``: ``{items, total, limit, offset}``;
* ``GET /api/roms/{id}``: one ROM with its ``files`` (``file_name``, ``file_size_bytes``, ``sha1_hash``, ``md5_hash``,
  ``crc_hash``);
* ``GET /api/roms/{id}/content/{file_name}``: the file itself (a zip when the ROM has several files).
"""
from __future__ import annotations

import base64
import hashlib
import http.client
import ipaddress
import json
import os
import re
import shutil
import time
import zlib
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit, urlunsplit
from urllib.request import HTTPHandler, HTTPRedirectHandler, Request, build_opener

from . import netconnect
from .progress import transfer_detail
from .systems import BY_FOLDER, SYSTEMS, canonical_system_id

CONFIG_FILE = 'romm.json'
TIMEOUT = 15
READ_TIMEOUT = 30
JSON_LIMIT = 16 * 1024 * 1024
FILE_LIMIT = 128 * 1024**3
PAGE_SIZE = 24
CHUNK = 1024 * 1024
RETRY_DELAYS = (3, 10, 20)
USER_AGENT = 'ROMDeck/0.10'

# RomM names platforms by their IGDB slug (`slug`) and by the library folder (`fs_slug`). Most folder names are the ones
# ROMDeck scans already (EmuDeck/ES-DE); these are the IGDB slugs that differ. A platform matched by none stays listed
# but cannot be installed: its console is never guessed from a display name.
SLUG_ALIASES = {
    'ngc': 'gc', 'gamecube': 'gc', 'genesis-slash-megadrive': 'genesis', 'sega-mega-drive-slash-genesis': 'genesis',
    'sfam': 'snes', 'famicom': 'nes', 'dc': 'dreamcast', 'turbografx16--1': 'pcengine', 'tg16': 'pcengine',
    'turbografx-16-slash-pc-engine-cd': 'pcenginecd', 'lynx': 'atarilynx', 'jaguar': 'atarijaguar',
    'atari-jaguar-cd': 'atarijaguarcd', 'neo-geo-pocket': 'ngp', 'neo-geo-pocket-color': 'ngpc',
    'neo-geo-cd': 'neogeocd', 'neogeoaes': 'neogeo', 'neogeomvs': 'neogeo', 'wonderswan-color': 'wonderswancolor',
    'pokemon-mini': 'pokemini', 'pc-fx': 'pcfx', 'philips-cd-i': 'cdi', 'odyssey-2': 'odyssey2', 'sega32': 'sega32x',
    'sega-cd': 'segacd', 'sega-master-system': 'sms', 'game-gear': 'gg', 'gamegear': 'gg', 'virtualboy': 'virtualboy',
    'acpc': 'amstradcpc', 'zxs': 'zxspectrum', 'atari8bit': 'atari800', 'win': '', 'linux': '', 'mac': '',
}


class RommError(ValueError):
    """A readable French message for the player; never carries the token."""


# --- configuration -----------------------------------------------------------------------------------------------------

def private_address(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value.split('%', 1)[0])
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    return address.is_private or address.is_loopback or address.is_link_local


def normalise_address(text: str) -> str:
    """The server's base address: scheme, host, port and an optional path prefix (reverse proxy), nothing else."""
    raw = str(text or '').strip()
    if not raw:
        raise RommError('Adresse du serveur vide')
    if '://' not in raw:
        raw = 'https://' + raw
    if len(raw) > 300 or any(ord(ch) < 33 for ch in raw):
        raise RommError('Adresse du serveur invalide')
    parts = urlsplit(raw)
    if parts.scheme not in ('https', 'http') or not parts.hostname:
        raise RommError('Adresse du serveur invalide : https://adresse ou http://adresse-du-réseau-local')
    if parts.username or parts.password:
        raise RommError('L’adresse ne doit contenir ni identifiant ni mot de passe : le jeton se saisit à part')
    if parts.query or parts.fragment:
        raise RommError('Adresse du serveur invalide : ni « ? » ni « # »')
    try:
        port = parts.port
    except ValueError:
        raise RommError('Adresse du serveur invalide : port incorrect') from None
    if parts.scheme == 'http' and not plain_http_allowed(parts.hostname):
        raise RommError('HTTP sans chiffrement seulement sur le réseau local : utilisez https:// pour ce serveur')
    path = re.sub(r'/+$', '', parts.path)
    if path.endswith('/api'):
        path = path[:-4]
    host = parts.hostname
    netloc = (f'[{host}]' if ':' in host else host) + (f':{port}' if port else '')
    return urlunsplit((parts.scheme, netloc, path, '', ''))


def plain_http_allowed(host: str) -> bool:
    """HTTP is kept for addresses of the local network: a private IP, or a local name (checked again at connection)."""
    host = (host or '').lower().rstrip('.')
    if private_address(host):
        return True
    if re.fullmatch(r'[0-9.]+', host) or ':' in host:
        return False   # a public IP literal
    return '.' not in host or host.endswith(('.local', '.lan', '.home', '.home.arpa', '.internal', '.localdomain'))


def check_token(token: str) -> str:
    token = str(token or '').strip()
    if not token:
        raise RommError('Jeton d’accès vide')
    if len(token) > 512 or any(ord(ch) < 33 or ord(ch) > 126 for ch in token):
        raise RommError('Jeton d’accès invalide')
    return token


def _config_path(base: Path) -> Path:
    return Path(base) / CONFIG_FILE


def load(base: Path) -> dict | None:
    path = _config_path(base)
    try:
        if path.is_symlink() or not path.is_file():
            return None
        data = json.loads(path.read_text(encoding='utf-8'))
        if os.stat(path).st_mode & 0o077:
            os.chmod(path, 0o600)
        address = normalise_address(data.get('address', ''))
        token = check_token(data.get('token', ''))
    except (OSError, ValueError, AttributeError):
        return None
    return {'address': address, 'token': token}


def save(base: Path, address: str, token: str) -> None:
    path = _config_path(base)
    Path(base).mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    for item in (path, temporary):
        if item.is_symlink():
            raise RommError('Fichier de configuration du serveur invalide')
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
        json.dump({'version': 1, 'address': address, 'token': token}, stream)
        stream.flush()
        os.fsync(stream.fileno())
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)


def forget(base: Path) -> None:
    for name in (CONFIG_FILE, CONFIG_FILE + '.tmp'):
        try:
            _config_path(base).with_name(name).unlink()
        except FileNotFoundError:
            pass


def public_status(base: Path) -> dict:
    """What the screens may know: whether a server is configured, its address and how it is reached. Never the token."""
    config = load(base)
    if not config:
        return {'configured': False}
    parts = urlsplit(config['address'])
    return {'configured': True, 'address': config['address'], 'secure': parts.scheme == 'https',
            'local': parts.scheme == 'http' or private_address(parts.hostname or ''), 'token': 'configured'}


# --- transport ---------------------------------------------------------------------------------------------------------

class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RommError('Le serveur a renvoyé vers une autre adresse : saisissez l’adresse finale du serveur')


class _PrivateHTTPConnection(http.client.HTTPConnection):
    """Plain HTTP only to a peer on the local network, whatever the name resolved to."""

    def connect(self):
        self.sock = netconnect.create_connection((self.host, self.port), self.timeout, self.source_address)
        peer = self.sock.getpeername()[0]
        if not private_address(peer):
            self.sock.close()
            self.sock = None
            raise RommError('HTTP sans chiffrement refusé : ce serveur n’est pas sur le réseau local')


class _PrivateHTTPHandler(HTTPHandler):
    def http_open(self, req):
        return self.do_open(_PrivateHTTPConnection, req)


def _opener():
    return build_opener(_PrivateHTTPHandler(), netconnect.FastHTTPSHandler(context=netconnect.tls_context()), _NoRedirect())


def _authorization(token: str) -> str:
    if ':' in token and not token.startswith('rmm_'):
        return 'Basic ' + base64.b64encode(token.encode('utf-8')).decode('ascii')
    return 'Bearer ' + token


def _failure(error: BaseException) -> RommError:
    """A message without the address's secrets nor the token: urllib's texts never contain the headers."""
    if isinstance(error, RommError):
        return error
    if isinstance(error, HTTPError):
        code = error.code
        try:
            error.close()
        except Exception:
            pass
        if code in (401, 403):
            return RommError('Jeton refusé par le serveur (expiré, révoqué ou sans le droit de lire les jeux)')
        if code == 404:
            return RommError('Introuvable sur le serveur : vérifiez l’adresse (et son chemin) ou que le jeu y est encore')
        if code == 422:
            return RommError('Le serveur a refusé la requête : version du serveur trop ancienne ?')
        return RommError(f'Le serveur a répondu HTTP {int(code)}')
    if isinstance(error, (TimeoutError,)) or 'timed out' in str(error):
        return RommError('Le serveur ne répond pas')
    if isinstance(error, URLError):
        reason = error.reason
        if isinstance(reason, RommError):
            return reason
        if 'CERTIFICATE_VERIFY_FAILED' in str(reason):
            return RommError('Certificat HTTPS du serveur non reconnu')
        return RommError('Serveur injoignable')
    if isinstance(error, (ConnectionError, OSError, http.client.HTTPException)):
        return RommError('Connexion au serveur interrompue')
    if isinstance(error, (ValueError, json.JSONDecodeError)):
        return RommError('Réponse du serveur illisible : est-ce bien un serveur RomM ?')
    return RommError('Erreur de communication avec le serveur')


class Client:
    def __init__(self, address: str, token: str, opener=None):
        self.address = normalise_address(address)
        self.token = check_token(token)
        self._opener = opener or _opener()

    def url(self, path: str, params: dict | None = None) -> str:
        query = urlencode([(k, v) for k, v in (params or {}).items() if v not in (None, '')], doseq=True)
        return self.address + path + (('?' + query) if query else '')

    def _open(self, url: str, headers: dict | None = None, auth=True, timeout=TIMEOUT):
        request = Request(url, headers={'User-Agent': USER_AGENT, **(headers or {})})
        if auth:
            # Unredirected: never copied onto a redirect, which _NoRedirect refuses anyway.
            request.add_unredirected_header('Authorization', _authorization(self.token))
        return self._opener.open(request, timeout=timeout)

    def get_json(self, path: str, params: dict | None = None, auth=True):
        try:
            with self._open(self.url(path, params), {'Accept': 'application/json'}, auth) as response:
                data = response.read(JSON_LIMIT + 1)
            if len(data) > JSON_LIMIT:
                raise RommError('Réponse du serveur trop grande')
            return json.loads(data.decode('utf-8'))
        except Exception as error:
            raise _failure(error) from None

    # The calls of the screens --------------------------------------------------------------------------------------

    def version(self) -> str:
        beat = self.get_json('/api/heartbeat', auth=False)
        system = beat.get('SYSTEM') if isinstance(beat, dict) else None
        version = system.get('VERSION') if isinstance(system, dict) else None
        if not isinstance(version, str):
            raise RommError('Ce serveur ne répond pas comme un serveur RomM')
        return version[:40]

    def platforms(self) -> list[dict]:
        rows = self.get_json('/api/platforms')
        if isinstance(rows, dict) and isinstance(rows.get('items'), list):
            rows = rows['items']
        if not isinstance(rows, list):
            raise RommError('Liste des consoles du serveur illisible')
        out = []
        for row in rows[:500]:
            if not isinstance(row, dict) or not isinstance(row.get('id'), int):
                continue
            count = row.get('rom_count') if isinstance(row.get('rom_count'), int) else 0
            name = str(row.get('display_name') or row.get('custom_name') or row.get('name') or row.get('slug') or '')[:120]
            out.append({'id': row['id'], 'name': name, 'slug': str(row.get('slug') or '')[:80],
                        'system': platform_system(row), 'games': max(0, count)})
        out = [row for row in out if row['games'] > 0]
        out.sort(key=lambda row: (not row['system'], row['name'].lower()))
        return out

    def games(self, platform_id: int, query: str = '', offset: int = 0, limit: int = PAGE_SIZE) -> dict:
        # `platform_ids` (current API) and `platform_id` (older servers): the other one is ignored.
        page = self.get_json('/api/roms', {'platform_ids': platform_id, 'platform_id': platform_id,
                                           'search_term': query.strip()[:80], 'limit': limit, 'offset': offset,
                                           'order_by': 'name', 'order_dir': 'asc'})
        if isinstance(page, list):
            items, total = page[offset:offset + limit] if len(page) > limit else page, len(page)
        elif isinstance(page, dict) and isinstance(page.get('items'), list):
            items = page['items']
            total = page.get('total') if isinstance(page.get('total'), int) else offset + len(items)
        else:
            raise RommError('Liste des jeux du serveur illisible')
        rows = [game_row(item) for item in items[:limit] if isinstance(item, dict) and isinstance(item.get('id'), int)]
        rows = [row for row in rows if row['platformId'] in (0, platform_id)]
        return {'items': rows, 'total': max(0, total), 'offset': offset, 'limit': limit}

    def rom(self, rom_id: int) -> dict:
        data = self.get_json(f'/api/roms/{int(rom_id)}')
        if not isinstance(data, dict) or data.get('id') != rom_id:
            raise RommError('Fiche du jeu illisible sur le serveur')
        return data


def platform_system(row: dict) -> str:
    for key in ('fs_slug', 'slug'):
        value = str(row.get(key) or '').strip().lower()
        if not value:
            continue
        if value in SLUG_ALIASES:
            if SLUG_ALIASES[value]:
                return SLUG_ALIASES[value]
            continue
        found = canonical_system_id(value)
        if found:
            return found
        if value in BY_FOLDER:
            return BY_FOLDER[value].id
    return ''


def _single_file(item: dict) -> dict | None:
    """The one file of a single-file ROM (with its hashes), else None."""
    if item.get('has_multiple_files') or item.get('multi'):
        return None
    files = [entry for entry in (item.get('files') or []) if isinstance(entry, dict)]
    if len(files) > 1:
        return None
    entry = files[0] if files else {}
    name = str(entry.get('file_name') or item.get('fs_name') or '')
    size = entry.get('file_size_bytes', item.get('fs_size_bytes'))
    return {'name': name, 'size': size if isinstance(size, int) and size >= 0 else 0,
            'sha1': str(entry.get('sha1_hash') or item.get('sha1_hash') or '').lower(),
            'md5': str(entry.get('md5_hash') or item.get('md5_hash') or '').lower(),
            'crc': str(entry.get('crc_hash') or item.get('crc_hash') or '').lower()}


def safe_file_name(name: str) -> str:
    name = str(name or '')
    if (not name or len(name) > 220 or '/' in name or '\\' in name or name in ('.', '..') or name.startswith('.')
            or any(ord(ch) < 32 for ch in name)):
        return ''
    return name


def game_row(item: dict) -> dict:
    single = _single_file(item)
    platform = item.get('platform_id') if isinstance(item.get('platform_id'), int) else 0
    size = item.get('fs_size_bytes') if isinstance(item.get('fs_size_bytes'), int) else 0
    return {'id': item['id'], 'name': str(item.get('name') or item.get('fs_name_no_tags') or item.get('fs_name') or '')[:160],
            'file': str(item.get('fs_name') or '')[:220], 'size': max(0, size), 'platformId': platform,
            'multiple': single is None}


# --- download ----------------------------------------------------------------------------------------------------------

def _transient(error: BaseException) -> bool:
    if isinstance(error, HTTPError):
        return error.code in (502, 503, 504)
    if isinstance(error, URLError):
        return isinstance(error.reason, (TimeoutError, ConnectionError)) or 'timed out' in str(error.reason)
    return isinstance(error, (TimeoutError, ConnectionError, http.client.IncompleteRead, IncompleteTransfer))


class IncompleteTransfer(IOError):
    pass


def _write_marker(path: Path, payload: dict) -> None:
    temporary = path.with_name(path.name + '.tmp')
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
        json.dump(payload, stream)
    os.replace(temporary, path)


def _digests(path: Path, cancel=None) -> dict:
    sha256, sha1, md5, crc = hashlib.sha256(), hashlib.sha1(), hashlib.md5(), 0
    with path.open('rb') as stream:
        while chunk := stream.read(CHUNK):
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Verification interrupted')
            sha256.update(chunk); sha1.update(chunk); md5.update(chunk); crc = zlib.crc32(chunk, crc)
    return {'sha256': sha256.hexdigest(), 'sha1': sha1.hexdigest(), 'md5': md5.hexdigest(), 'crc': f'{crc & 0xffffffff:08x}'}


def verify(digests: dict, expected: dict) -> str:
    """The strongest checksum the server gave ('' when none), raising when it differs."""
    for kind, pattern in (('sha1', r'[0-9a-f]{40}'), ('md5', r'[0-9a-f]{32}'), ('crc', r'[0-9a-f]{1,8}')):
        value = expected.get(kind) or ''
        if not re.fullmatch(pattern, value):
            continue
        if digests[kind] != (value.zfill(8) if kind == 'crc' else value):
            raise RommError('Le fichier reçu ne correspond pas à l’empreinte annoncée par le serveur ; il a été écarté')
        return kind
    return ''


def download(client: Client, rom_id: int, single: dict, folder: Path, cancel=None, progress=None) -> dict:
    """Bounded download of a single-file ROM into ``folder``, resumed from its ``.part`` after a cut or a pause."""
    name = safe_file_name(single['name'])
    if not name:
        raise RommError('Nom de fichier du jeu invalide sur le serveur')
    folder.mkdir(parents=True, exist_ok=True)
    target, part, marker = folder / name, folder / (name + '.part'), folder / (name + '.part.json')
    for item in (target, part, marker):
        if item.is_symlink():
            raise RommError('Lien symbolique refusé dans le dossier de téléchargement')
    url = client.url(f'/api/roms/{int(rom_id)}/content/{quote(name, safe="")}')
    if target.exists():
        target.unlink()   # ours, from a previous attempt whose import did not finish: fetched again
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            return _download_once(client, url, single, target, part, marker, cancel, progress)
        except Exception as error:
            if attempt >= len(RETRY_DELAYS) or not _transient(error):
                if isinstance(error, (InterruptedError, RommError)):
                    raise
                raise _failure(error) from None
            delay = RETRY_DELAYS[attempt]
            if progress:
                progress(5, 'download', 0, f'Connexion interrompue · reprise {attempt + 1}/{len(RETRY_DELAYS)} dans {delay} s')
            if cancel is not None:
                if cancel.wait(delay):
                    raise InterruptedError('Download paused; staging retained')
            else:
                time.sleep(delay)
    raise RommError('Téléchargement impossible')


def _download_once(client, url, single, target, part, marker, cancel, progress) -> dict:
    previous = {}
    if marker.exists():
        try:
            previous = json.loads(marker.read_text())
        except (OSError, ValueError):
            previous = {}
    kept = part.stat().st_size if part.exists() else 0
    same = previous.get('url') == url and previous.get('size') == single['size'] and previous.get('sha1') == single['sha1']
    resume = kept if same and 0 < kept < (single['size'] or FILE_LIMIT) else 0
    if not resume:
        part.unlink(missing_ok=True)
    headers = {'Accept': 'application/octet-stream'}
    if resume:
        headers['Range'] = f'bytes={resume}-'
        if previous.get('etag'):
            headers['If-Range'] = previous['etag']
    if progress:
        progress(1, 'download', 0, f'Connexion au serveur · {target.name}')
    with client._open(url, headers, timeout=READ_TIMEOUT) as response:
        code = getattr(response, 'status', 200)
        length = response.headers.get('Content-Length', '')
        if code == 206 and resume:
            match = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', response.headers.get('Content-Range', ''))
            if not match or int(match.group(1)) != resume:
                raise RommError('Reprise refusée par le serveur')
            total = int(match.group(3))
        else:
            resume = 0
            total = int(length) if length.isdigit() else single['size']
        if single['size'] and total and total != single['size']:
            raise RommError('Taille du fichier différente de celle annoncée par le serveur')
        if total > FILE_LIMIT:
            raise RommError('Fichier trop grand')
        if total and shutil.disk_usage(target.parent).free < total - resume + 16 * 1024 * 1024:
            raise RommError('Espace disque insuffisant pour ce jeu')
        _write_marker(marker, {'url': url, 'size': single['size'], 'sha1': single['sha1'],
                               'etag': response.headers.get('ETag', '')[:200]})
        written, started = resume, time.monotonic()
        with part.open('ab' if resume else 'wb') as out:
            while chunk := response.read(CHUNK):
                if cancel is not None and cancel.is_set():
                    raise InterruptedError('Download paused; staging retained')
                out.write(chunk)
                written += len(chunk)
                if written > FILE_LIMIT or (total and written > total):
                    raise RommError('Le serveur envoie plus que la taille annoncée')
                if progress:
                    progress(min(90, written / total * 90) if total else 5, 'download',
                             min(100, written / total * 100) if total else 0,
                             transfer_detail(written, total, time.monotonic() - started, resume))
            out.flush()
            os.fsync(out.fileno())
    if total and written != total:
        raise IncompleteTransfer('Incomplete server response')
    if progress:
        progress(92, 'verify', 20, 'Vérification du fichier téléchargé')
    digests = _digests(part, cancel)
    try:
        checked = verify(digests, single)
    except RommError:
        part.unlink(missing_ok=True)
        marker.unlink(missing_ok=True)
        raise
    os.replace(part, target)
    marker.unlink(missing_ok=True)
    if progress:
        progress(100, 'complete', 100, 'Téléchargement vérifié')
    return {'path': str(target), 'sha256': digests['sha256'], 'bytes': written, 'checked': checked}


def install_plan(client: Client, rom_id: int) -> dict:
    """What an install of this ROM needs, read from the server: console, single file, checksums."""
    data = client.rom(rom_id)
    single = _single_file(data)
    if single is None:
        raise RommError('Ce jeu tient en plusieurs fichiers sur le serveur : pas encore pris en charge ici')
    system = ''
    platform = data.get('platform_fs_slug') or data.get('platform_slug')
    if platform:
        system = platform_system({'fs_slug': data.get('platform_fs_slug'), 'slug': data.get('platform_slug')})
    if not system:
        raise RommError('Console de ce jeu non prise en charge ici')
    name = safe_file_name(single['name'])
    if not name:
        raise RommError('Nom de fichier du jeu invalide sur le serveur')
    if Path(name).suffix.lower() not in SYSTEMS[system].extensions:
        raise RommError('Format du fichier non pris en charge pour cette console')
    return {'system': system, 'file': {**single, 'name': name},
            'title': str(data.get('name') or name)[:160]}
