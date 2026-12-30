"""Optional debrid service: Real-Debrid or TorBox unlocks a hoster page into a direct link (PC request of 19/12/2026).

ROMDeck has no torrent path, so only the hoster pages it already resolves (1fichier, FileKeeper, VikingFile and the
hoster contract of the catalogue) are offered to the service. Any failure gives the page back to the usual path,
unchanged: the service is a shortcut, never a requirement.

Nothing here runs, and no connection is opened, until the author types a key. The key lives in ``debrid.json`` in
ROMDeck's data folder (mode 0600, outside the settings, so neither the settings export nor the diagnostic archive carries
it). It is never returned by an RPC, never written to a log or a job, never put in an error message, and only sent to the
service's own API: redirects are refused, so it cannot follow a ``Location`` to another host. A link the service hands
back that contains the key is refused.

No CAPTCHA is solved or bypassed here: the service fetches the file with its own account. When it cannot, the usual path
(with its human steps) takes over.

API used (read on 21/12/2026):

* Real-Debrid, https://api.real-debrid.com/ (REST 1.0 documentation): ``Authorization: Bearer <token>``; errors are JSON
  ``{error, error_code}`` (8 bad token, HTTP 401; 9 permission denied, HTTP 403); ``GET /torrents/activeCount`` → ``{nb,
  limit}`` (key test, as GameDeck does: it does not read the account); ``POST /unrestrict/link`` (form ``link``) → ``{id,
  filename, filesize, link, host, download, …}``, a list for a multi-file link.
* TorBox, official SDK documentation ``TorBox-App/torbox-sdk-py`` ``docs/WebDownloadsApi.md`` and ``TorrentsApi.md``:
  ``Authorization: Bearer <key>``; answers ``{success, error, detail, data}``; ``GET /v1/api/torrents/checkcached?hash=``
  (key test with a hash of zeros, as GameDeck does); ``POST /v1/api/webdl/createwebdownload`` (form ``link``,
  ``add_only_if_cached=true``: nothing is added when TorBox does not hold the file already) → ``data.webdownload_id``;
  ``GET /v1/api/webdl/myitem?id=`` → ``files[{id, name, short_name, size}]``, ``download_finished``;
  ``GET /v1/api/webdl/requestdl?token=&web_id=&file_id=`` → ``data`` = the CDN link (this one takes the key as a
  parameter, per its documentation; the URL is never logged).
* ``/user`` is never called (PC request): the key test must not read the player's account.
"""
from __future__ import annotations

import ipaddress
import json
import os
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request

from . import netconnect

CONFIG_FILE = 'debrid.json'
TIMEOUT = 20
BODY_LIMIT = 1024 * 1024
USER_AGENT = 'ROMDeck/0.10'
# Tests point `base` at a fake server on 127.0.0.1.
PROVIDERS = {
    'realdebrid': {'name': 'Real-Debrid', 'base': 'https://api.real-debrid.com/rest/1.0'},
    'torbox': {'name': 'TorBox', 'base': 'https://api.torbox.app/v1/api'},
}
TORBOX_ZERO_HASH = '0' * 40


class DebridError(ValueError):
    """`kind`: refused (key), unavailable, not_cached, unsupported. A French message; never the key, never a raw body."""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind


# --- configuration -----------------------------------------------------------------------------------------------------

def check_provider(provider: str) -> str:
    provider = str(provider or '').strip().lower()
    if provider not in PROVIDERS:
        raise DebridError('unsupported', 'Service de débridage inconnu')
    return provider


def check_key(key: str) -> str:
    key = str(key or '').strip()
    if not key:
        raise DebridError('refused', 'Clé vide')
    if not 8 <= len(key) <= 256 or any(ord(ch) < 33 or ord(ch) > 126 for ch in key):
        raise DebridError('refused', 'Clé invalide : copiez-la telle que le service l’affiche')
    return key


def _path(base: Path) -> Path:
    return Path(base) / CONFIG_FILE


def load(base: Path) -> dict | None:
    """The saved service and key, read from disk only (no network)."""
    path = _path(base)
    try:
        if path.is_symlink() or not path.is_file():
            return None
        if os.stat(path).st_mode & 0o077:
            os.chmod(path, 0o600)
        data = json.loads(path.read_text(encoding='utf-8'))
        provider = check_provider(data.get('provider', ''))
        key = check_key(data.get('key', ''))
        saved_at = int(data.get('saved_at') or 0)
    except (OSError, ValueError, AttributeError, TypeError):
        return None
    return {'provider': provider, 'key': key, 'saved_at': max(0, saved_at)}


def save(base: Path, provider: str, key: str, clock=time.time) -> None:
    provider, key = check_provider(provider), check_key(key)
    path = _path(base)
    Path(base).mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    for item in (path, temporary):
        if item.is_symlink():
            raise DebridError('unavailable', 'Fichier de la clé invalide')
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
        json.dump({'version': 1, 'provider': provider, 'key': key, 'saved_at': int(clock())}, stream)
        stream.flush()
        os.fsync(stream.fileno())
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)


def forget(base: Path) -> None:
    for name in (CONFIG_FILE, CONFIG_FILE + '.tmp'):
        try:
            _path(base).with_name(name).unlink()
        except FileNotFoundError:
            pass


def public_status(base: Path) -> dict:
    """What the screens may know: whether a key is saved, for which service, since when. Never the key."""
    config = load(base)
    if not config:
        return {'configured': False, 'providers': [[pid, item['name']] for pid, item in PROVIDERS.items()]}
    return {'configured': True, 'provider': config['provider'], 'name': PROVIDERS[config['provider']]['name'],
            'saved_at': config['saved_at'], 'key': 'configured',
            'providers': [[pid, item['name']] for pid, item in PROVIDERS.items()]}


def client_for(base: Path):
    """A client when a key is saved, else None (and then nothing in ROMDeck calls a debrid service)."""
    config = load(base)
    return Client(config['provider'], config['key']) if config else None


# --- transport ---------------------------------------------------------------------------------------------------------

class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # The Authorization header must never reach another host.
        raise DebridError('unavailable', 'Le service de débridage a répondu par une redirection')


def _public_host(host: str) -> bool:
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return bool(host) and '.' in host and not host.endswith(('.local', '.lan', '.internal', '.home.arpa', 'localhost'))
    return address.is_global


def _filename(value, url: str) -> str:
    name = str(value or '').replace('\\', '/').rsplit('/', 1)[-1].strip()
    if not name:
        name = unquote(urlsplit(url).path).rsplit('/', 1)[-1].strip()
    if not name or name in ('.', '..') or len(name) > 220 or any(ord(ch) < 32 for ch in name):
        raise DebridError('unavailable', 'Le service de débridage n’a pas donné de nom de fichier valable')
    return name


class Client:
    def __init__(self, provider: str, key: str, opener=None):
        self.provider = check_provider(provider)
        self._key = check_key(key)
        self._opener = opener

    def __repr__(self):  # never the key, even in a traceback
        return f'<debrid.Client {self.provider}>'

    @property
    def name(self) -> str:
        return PROVIDERS[self.provider]['name']

    def _call(self, method: str, path: str, query: dict | None = None, form: dict | None = None,
              key_in_query: bool = False) -> tuple[int, object]:
        query = dict(query or {})
        if key_in_query:
            query['token'] = self._key
        url = PROVIDERS[self.provider]['base'] + path + ('?' + urlencode(query) if query else '')
        headers = {'User-Agent': USER_AGENT, 'Accept': 'application/json'}
        if not key_in_query:
            headers['Authorization'] = 'Bearer ' + self._key
        data = None
        if form is not None:
            data = urlencode(form).encode()
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
        request = Request(url, data=data, headers=headers, method=method)
        opener = self._opener or netconnect.opener(_NoRedirect())
        try:
            response = opener.open(request, timeout=TIMEOUT)
            with response:
                status, raw = getattr(response, 'status', 200), response.read(BODY_LIMIT + 1)
        except HTTPError as error:
            status = error.code
            try:
                raw = error.read(BODY_LIMIT + 1)
            except OSError:
                raw = b''
            finally:
                error.close()
        except DebridError:
            raise
        except (URLError, OSError, ValueError) as error:
            # Only the error's type: its text may quote the URL, which carries the key for requestdl.
            kind = type(error).__name__[:40]
            raise DebridError('unavailable', f'Service de débridage injoignable ({kind})') from None
        if len(raw) > BODY_LIMIT:
            raise DebridError('unavailable', 'Réponse du service de débridage trop longue')
        try:
            payload = json.loads(raw.decode('utf-8')) if raw.strip() else {}
        except (UnicodeDecodeError, ValueError):
            payload = {}
        return status, payload

    def _refused(self, status: int, payload) -> bool:
        if status in (401, 403):
            return True
        if self.provider == 'realdebrid':
            return isinstance(payload, dict) and payload.get('error_code') in (8, 9, 14, 15)
        error = str(payload.get('error') or '').upper() if isinstance(payload, dict) else ''
        return 'TOKEN' in error or 'AUTH' in error

    def _fail(self, status: int, payload, default_kind: str = 'unavailable') -> DebridError:
        if self._refused(status, payload):
            return DebridError('refused', 'Clé refusée par le service de débridage (ou compte sans abonnement)')
        if status == 429 or (isinstance(payload, dict) and payload.get('error_code') in (5, 34)):
            return DebridError('unavailable', 'Le service de débridage demande d’attendre un peu')
        if self.provider == 'realdebrid' and isinstance(payload, dict) and payload.get('error_code') in (16, 20):
            return DebridError('unsupported', 'Le service de débridage ne prend pas en charge cet hébergeur')
        if self.provider == 'realdebrid' and isinstance(payload, dict) and payload.get('error_code') == 24:
            return DebridError('not_cached', 'Fichier indisponible chez l’hébergeur pour le service de débridage')
        return DebridError(default_kind, 'Le service de débridage n’a pas servi ce lien')

    # --- key test (never /user) ---

    def test(self) -> dict:
        if self.provider == 'realdebrid':
            status, payload = self._call('GET', '/torrents/activeCount')
            if status == 200 and isinstance(payload, dict) and 'nb' in payload:
                return {'ok': True}
        else:
            status, payload = self._call('GET', '/torrents/checkcached', {'hash': TORBOX_ZERO_HASH, 'format': 'list'})
            if status == 200 and isinstance(payload, dict) and payload.get('success') is True:
                return {'ok': True}
        raise self._fail(status, payload)

    # --- unlock one hoster page ---

    def _checked_link(self, url) -> str:
        url = str(url or '').strip()
        parts = urlsplit(url)
        host = (parts.hostname or '').lower()
        if (len(url) > 2000 or parts.scheme != 'https' or not host or parts.username or parts.password
                or not _public_host(host) or self._key in url):
            raise DebridError('unavailable', 'Le lien rendu par le service de débridage a été refusé')
        return url

    def unlock(self, link: str) -> dict:
        """The direct link the service gives for this hoster page: {url, filename, host, size}."""
        page = urlsplit(str(link or ''))
        if page.scheme != 'https' or not page.hostname or page.username or page.password:
            raise DebridError('unsupported', 'Adresse d’hébergeur non prise en charge')
        if self.provider == 'realdebrid':
            return self._unlock_realdebrid(str(link))
        return self._unlock_torbox(str(link))

    def _unlock_realdebrid(self, link: str) -> dict:
        status, payload = self._call('POST', '/unrestrict/link', form={'link': link})
        if status != 200 or not isinstance(payload, dict):
            if status == 200 and isinstance(payload, list):
                raise DebridError('unsupported', 'Ce lien donne plusieurs fichiers : la voie habituelle le prend')
            raise self._fail(status, payload)
        url = self._checked_link(payload.get('download'))
        size = payload.get('filesize')
        return {'url': url, 'filename': _filename(payload.get('filename'), url), 'host': urlsplit(url).hostname.lower(),
                'size': size if isinstance(size, int) and size > 0 else 0}

    def _unlock_torbox(self, link: str) -> dict:
        status, payload = self._call('POST', '/webdl/createwebdownload',
                                     form={'link': link, 'add_only_if_cached': 'true'})
        data = payload.get('data') if isinstance(payload, dict) else None
        web_id = data.get('webdownload_id') if isinstance(data, dict) else None
        if status != 200 or not isinstance(payload, dict) or payload.get('success') is not True:
            raise self._fail(status, payload, 'not_cached')
        if isinstance(web_id, bool) or not isinstance(web_id, int) or web_id <= 0:
            raise DebridError('not_cached', 'Le service de débridage ne garde pas encore ce fichier')
        status, payload = self._call('GET', '/webdl/myitem', {'id': web_id, 'bypass_cache': 'true'})
        item = payload.get('data') if isinstance(payload, dict) else None
        if status != 200 or not isinstance(item, dict):
            raise self._fail(status, payload)
        if item.get('download_finished') is not True and item.get('download_present') is not True:
            raise DebridError('not_cached', 'Le service de débridage ne garde pas encore ce fichier')
        files = [entry for entry in (item.get('files') or []) if isinstance(entry, dict)] \
            if isinstance(item.get('files'), list) else []
        if len(files) != 1 or isinstance(files[0].get('id'), bool) or not isinstance(files[0].get('id'), int):
            raise DebridError('unsupported', 'Ce lien donne plusieurs fichiers : la voie habituelle le prend')
        entry = files[0]
        status, payload = self._call('GET', '/webdl/requestdl', {'web_id': web_id, 'file_id': entry['id']},
                                     key_in_query=True)
        if status != 200 or not isinstance(payload, dict) or payload.get('success') is not True:
            raise self._fail(status, payload)
        url = self._checked_link(payload.get('data'))
        size = entry.get('size')
        return {'url': url, 'filename': _filename(entry.get('short_name') or entry.get('name'), url),
                'host': urlsplit(url).hostname.lower(), 'size': size if isinstance(size, int) and size > 0 else 0}
