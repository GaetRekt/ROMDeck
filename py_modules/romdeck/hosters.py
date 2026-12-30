"""Hoster pages ROMDeck resolves itself when GameSourceHub publishes them but does not resolve them.

21/11/2026: on a sample of 16 consoles, vikingfile.com was the only source of 41 games, and
ROMDeck refused its contract. Measured that day: the public page `/f/<id>` answers 302 to
`/d/<id>/<name>`, which answers 302 to `https://<storage>.vikingfile.com/download/…?md5=…&expires=…`
(valid about 48 h, `Range` accepted). No browser, cookie or human step was needed, whatever
GameSourceHub's `human_checkbox` hint says. A missing file redirects to a look-alike domain.

Rules kept from GameDeck's resolvers (read-only reference, nothing copied): HTTPS only, origins
written here, every redirect checked before it is followed, no body read, a link that leaves
the hoster's own domain is refused, and nothing is written to disk.
"""
from __future__ import annotations

import re
from typing import Callable
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request

from . import __version__
from .netconnect import opener as _opener

TIMEOUT = 20


class HosterError(Exception):
    """`kind`: deleted, human_step, quota, unavailable, unsupported."""

    def __init__(self, kind: str, message: str, retry_after: int = 0):
        super().__init__(message)
        self.kind = kind
        self.retry_after = max(0, min(int(retry_after or 0), 6 * 3600))


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


Fetch = Callable[[str], tuple[int, dict]]


def _fetch(url: str) -> tuple[int, dict]:
    """One request, redirects not followed, body not read: (status, lower-cased headers)."""
    request = Request(url, headers={"User-Agent": f"ROMDeck/{__version__}", "Accept": "text/html,*/*"})
    try:
        response = _opener(_NoRedirect()).open(request, timeout=TIMEOUT)
    except HTTPError as error:
        headers = {key.lower(): value for key, value in (error.headers or {}).items()}
        error.close()
        return error.code, headers
    with response:
        return getattr(response, "status", 200), {key.lower(): value for key, value in response.headers.items()}


def _on(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


VIKINGFILE = "vikingfile.com"
_VIKING_PAGE = re.compile(r"/f/[A-Za-z0-9]{6,24}")
_VIKING_STEP = re.compile(r"/d/[A-Za-z0-9]{6,24}/[^/?#]{1,240}")
_VIKING_FILE = re.compile(r"/download/[A-Za-z0-9]{6,24}/[^/?#]{1,240}")


def is_vikingfile(url: str) -> bool:
    parts = urlsplit(str(url or ""))
    host = (parts.hostname or "").lower()
    return (parts.scheme == "https" and host in (VIKINGFILE, "www." + VIKINGFILE)
            and not parts.username and not parts.password and bool(_VIKING_PAGE.fullmatch(parts.path)))


def _redirect(status: int, headers: dict, step: str) -> str:
    if status == 404 or status == 410:
        raise HosterError("deleted", "Fichier introuvable ou supprimé chez vikingfile")
    if status == 429:
        retry = headers.get("retry-after", "")
        raise HosterError("quota", "vikingfile limite les demandes ; réessayer plus tard",
                          int(retry) if str(retry).isdigit() else 600)
    if status == 200:
        # A page instead of the redirect: whatever it asks (checkbox, wait), ROMDeck does not answer it.
        raise HosterError("human_step", "vikingfile demande une étape dans un navigateur pour ce fichier")
    if status not in (301, 302, 303, 307, 308) or not headers.get("location"):
        raise HosterError("unavailable", f"vikingfile n’a pas donné le lien ({step}, HTTP {status})")
    return headers["location"]


def resolve_vikingfile(url: str, fetch: Fetch | None = None) -> dict:
    """Public page → direct file link, without downloading anything."""
    if not is_vikingfile(url):
        raise HosterError("unsupported", "Adresse vikingfile non reconnue")
    fetch = fetch or _fetch
    step = _redirect(*fetch(url), "page")
    parts = urlsplit(step)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or host != VIKINGFILE or parts.username or parts.password:
        # Measured: a missing file is sent to a look-alike domain. Never followed.
        raise HosterError("deleted", "vikingfile ne sert plus ce fichier (redirection hors de vikingfile.com)")
    if not _VIKING_STEP.fullmatch(parts.path) or parts.query:
        raise HosterError("unavailable", "vikingfile a répondu sous une forme inconnue")
    final = _redirect(*fetch(step), "fichier")
    target = urlsplit(final)
    target_host = (target.hostname or "").lower()
    if (target.scheme != "https" or not _on(target_host, VIKINGFILE) or target_host == VIKINGFILE
            or target.username or target.password or not _VIKING_FILE.fullmatch(target.path)):
        raise HosterError("unavailable", "Le lien rendu par vikingfile ne pointe pas vers son stockage")
    query = dict(pair.split("=", 1) for pair in target.query.split("&") if "=" in pair)
    expires = int(query["expires"]) if str(query.get("expires", "")).isdigit() else 0
    filename = unquote(target.path.rsplit("/", 1)[-1]).strip()
    if not filename or filename in (".", "..") or "/" in filename or "\\" in filename or len(filename) > 220:
        raise HosterError("unavailable", "Nom de fichier invalide chez vikingfile")
    return {"url": final, "filename": filename, "host": target_host, "expires_at": expires}


def resolve(url: str, fetch: Fetch | None = None) -> dict | None:
    """The hoster ROMDeck knows for this page, resolved; None when it knows none."""
    if is_vikingfile(url):
        return resolve_vikingfile(url, fetch)
    return None


# ---------------------------------------------------------------------------------------------
# Hosters that make every visitor wait, then hand the link over through their own form
# (21/11/2026, from GameDeck's contracts; measured that day on the catalogue's
# pages). The preview only reads the page once (name, deleted, password, quota); the wait and the
# form happen in the download job (`finish`), where the wait is shown and can be cancelled.

class _Session:
    """HTTPS only, own cookie jar, redirects never followed automatically, bounded bodies."""

    def __init__(self):
        import http.cookiejar
        from urllib.request import HTTPCookieProcessor
        self.jar = http.cookiejar.CookieJar()
        self.opener = _opener(HTTPCookieProcessor(self.jar), _NoRedirect())

    def request(self, url: str, method: str = "GET", data: dict | None = None, headers: dict | None = None,
                max_bytes: int = 1_000_000) -> tuple[int, dict, str]:
        from urllib.parse import urlencode
        parts = urlsplit(str(url or ""))
        if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
            raise HosterError("unavailable", "Adresse HTTPS invalide")
        body = urlencode(data).encode("ascii") if data is not None else None
        request = Request(url, data=body, method=method, headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 ROMDeck",
            "Accept": "text/html,application/xhtml+xml", **(headers or {})})
        try:
            response = self.opener.open(request, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        try:
            status = int(getattr(response, "status", None) or response.getcode() or 0)
            out = {key.lower(): value for key, value in (response.headers.items() if response.headers else [])}
            text = response.read(max_bytes).decode("utf-8", "replace") if 200 <= status < 300 else ""
            return status, out, text
        finally:
            try: response.close()
            except Exception: pass



_ENTITIES = {"amp": "&", "quot": '"', "apos": "'", "lt": "<", "gt": ">", "nbsp": " "}


def _unescape(text: str) -> str:
    """HTML character references (Decky's Python has no `html` package)."""
    def one(match):
        name = match.group(1)
        try:
            if name[:2].lower() == "#x": return chr(int(name[2:], 16))
            if name[:1] == "#": return chr(int(name[1:]))
        except (ValueError, OverflowError):
            return match.group(0)
        return _ENTITIES.get(name.lower(), match.group(0))
    return re.sub(r"&(#[0-9]{1,7}|#[xX][0-9a-fA-F]{1,6}|[A-Za-z]{2,6});", one, str(text or ""))

def _safe_name(value: str) -> str:
    name = _unescape(unquote(str(value or ""))).strip().replace("/", "_").replace("\\", "_")
    name = re.sub(r"[\x00-\x1f]", "", name)
    return "" if name in ("", ".", "..") or len(name) > 220 else name


def _wait(seconds: float, sleep, cancel, waiting, hoster: str):
    if seconds <= 0: return
    if waiting: waiting(int(seconds + 0.5), hoster)
    end = seconds
    while end > 0:
        if cancel is not None and cancel.is_set():
            raise InterruptedError("Téléchargement annulé pendant l’attente de l’hébergeur")
        step = min(1.0, end); sleep(step); end -= step


ONEFICHIER = "1fichier.com"
_OF_ID = re.compile(r"[a-z0-9]{8,40}")
_OF_FORM = re.compile(r'<form\b[^>]*\bid\s*=\s*"f1"[^>]*>(.*?)</form>', re.I | re.S)
_OF_ACTION = re.compile(r'<form\b[^>]*\bid\s*=\s*"f1"[^>]*\baction\s*=\s*"([^"]+)"', re.I)
_OF_HIDDEN = re.compile(r'<input\b[^>]*\btype\s*=\s*"hidden"[^>]*>', re.I)
_OF_COUNT = re.compile(r"\bvar\s+ct\s*=\s*(\d{1,4})\s*;")
_OF_QUOTA = re.compile(r"(?:attendre encore|must wait|have to wait)\D{0,60}?(\d{1,4})\s*minute", re.I)
_OF_NAME = re.compile(r'<span\b[^>]*class\s*=\s*"tier-name"[^>]*>([^<]{1,300})</span>', re.I)
_OF_LINK = re.compile(r'href\s*=\s*"(https://[a-z0-9-]{1,40}\.1fichier\.com/[A-Za-z0-9_-]{4,200})"', re.I)
# Markers read in 1fichier's own page (French and English), not messages shown by ROMDeck.
_OF_GONE = ("could not be found", "has been deleted", "n'existe pas", "n’existe pas", "a été supprimé", "file not found")
OF_MAX_WAIT = 180.0


def onefichier_id(url: str) -> str:
    parts = urlsplit(str(url or ""))
    host = (parts.hostname or "").lower().removeprefix("www.")
    if (parts.scheme != "https" or host != ONEFICHIER or parts.username or parts.password
            or parts.port not in (None, 443) or parts.path not in ("", "/")):
        return ""
    first = parts.query.split("&", 1)[0]
    return first if _OF_ID.fullmatch(first) else ""


def _attr(tag: str, name: str) -> str | None:
    found = re.search(r"\b" + name + r'\s*=\s*"([^"]*)"', tag, re.I)
    return _unescape(found.group(1)) if found else None


def _of_page(session, ident: str) -> dict:
    page = f"https://{ONEFICHIER}/?{ident}"
    status, _headers, text = session.request(page)
    low = text.casefold()
    if status in (404, 410) or any(mark in low for mark in _OF_GONE):
        raise HosterError("deleted", "Fichier introuvable ou supprimé chez 1fichier")
    if status == 429:
        raise HosterError("quota", "1fichier limite les demandes ; réessayer plus tard", 600)
    if not 200 <= status < 300:
        raise HosterError("unavailable", f"1fichier n’a pas donné la page (HTTP {status})")
    quota = _OF_QUOTA.search(text)
    if quota:
        raise HosterError("quota", f"1fichier demande d’attendre encore {quota.group(1)} min avant un autre téléchargement gratuit",
                          int(quota.group(1)) * 60)
    form, action = _OF_FORM.search(text), _OF_ACTION.search(text)
    if not form or not action or onefichier_id(_attr(action.group(0), "action") or "") != ident:
        raise HosterError("unavailable", "Formulaire de téléchargement 1fichier introuvable")
    if re.search(r'<input\b[^>]*\bname\s*=\s*"pass"', form.group(1), re.I):
        raise HosterError("human_step", "Fichier 1fichier protégé par mot de passe")
    fields = {}
    for tag in _OF_HIDDEN.findall(form.group(1))[:12]:
        name = _attr(tag, "name")
        if name and len(name) <= 64: fields[name] = (_attr(tag, "value") or "")[:512]
    count = _OF_COUNT.search(text)
    named = _OF_NAME.search(text)
    return {"page": page, "fields": fields, "wait": min(float(count.group(1)), OF_MAX_WAIT) + 2.0 if count else 0.0,
            "filename": _safe_name(named.group(1)) if named else ""}


def _of_finish(url: str, session, sleep, cancel, waiting) -> dict:
    ident = onefichier_id(url)
    if not ident: raise HosterError("unsupported", "Adresse 1fichier non reconnue")
    state = _of_page(session, ident)
    page, fields, pause = state["page"], state["fields"], state["wait"]
    direct = ""
    for last in (False, True):
        _wait(pause, sleep, cancel, waiting, "1fichier")
        status, headers, answer = session.request(page, method="POST", data=fields, headers={"Referer": page})
        location = headers.get("location", "").strip()
        if status in (301, 302, 303, 307, 308) and location: direct = location
        else:
                    found = _OF_LINK.search(_unescape(answer)); direct = found.group(1) if found else ""
        if direct: break
        quota = _OF_QUOTA.search(answer)
        if quota:
            raise HosterError("quota", f"1fichier demande d’attendre encore {quota.group(1)} min avant un autre téléchargement gratuit",
                              int(quota.group(1)) * 60)
        again, counted = _OF_FORM.search(answer), _OF_COUNT.search(answer)
        if last or not again or not counted:
            raise HosterError("unavailable", "1fichier n’a rendu aucun lien de téléchargement")
        fields = {(_attr(tag, "name") or ""): (_attr(tag, "value") or "")[:512] for tag in _OF_HIDDEN.findall(again.group(1))[:12] if _attr(tag, "name")}
        pause = min(float(counted.group(1)), OF_MAX_WAIT) + 2.0
    target = urlsplit(direct)
    host = (target.hostname or "").lower()
    if target.scheme != "https" or not host.endswith("." + ONEFICHIER) or target.username or target.password:
        raise HosterError("unavailable", "Le lien rendu par 1fichier ne pointe pas vers son stockage")
    return {"url": direct, "host": host, "filename": state["filename"]}


FILEKEEPER = "filekeeper.net"
_FK_PAGE = re.compile(r"/[a-z0-9]{8,16}(?:/[^/?#]{1,240})?")
FK_MAX_WAIT = 30.0


def is_filekeeper(url: str) -> bool:
    parts = urlsplit(str(url or ""))
    return (parts.scheme == "https" and (parts.hostname or "").lower() in (FILEKEEPER, "www." + FILEKEEPER)
            and not parts.username and not parts.password and bool(_FK_PAGE.fullmatch(parts.path)))


def _data(text: str, name: str) -> str | None:
    found = re.search(r"data-" + re.escape(name) + r'\s*=\s*"([^"]*)"', text, re.I)
    return _unescape(found.group(1)) if found else None


def _fk_follow(session, url: str, method: str = "GET", data: dict | None = None, headers: dict | None = None):
    """FileKeeper's own redirects only: (status, text, url, left_to)."""
    current = url
    for _ in range(6):
        status, out, text = session.request(current, method=method, data=data, headers=headers)
        location = out.get("location", "").strip()
        if status in (301, 302, 303, 307, 308) and location:
            from urllib.parse import urljoin
            following = urljoin(current, location)
            host = (urlsplit(following).hostname or "").lower()
            if host not in (FILEKEEPER, "www." + FILEKEEPER):
                return status, "", following, True
            current, method, data = following, "GET", None
            continue
        return status, text, current, False
    raise HosterError("unavailable", "FileKeeper : trop de redirections")


def _fk_page(session, url: str) -> dict:
    status, text, page, left = _fk_follow(session, url)
    if status in (404, 410):
        raise HosterError("deleted", "Fichier introuvable ou supprimé chez FileKeeper")
    if left or not 200 <= status < 300:
        raise HosterError("unavailable", f"FileKeeper n’a pas donné la page (HTTP {status})")
    code = _data(text, "code")
    if not code:
        raise HosterError("deleted", "Fichier introuvable ou supprimé chez FileKeeper")
    if str(_data(text, "has-password") or "").casefold() == "true":
        raise HosterError("human_step", "Fichier FileKeeper protégé par mot de passe")
    if str(_data(text, "has-captcha") or "").casefold() == "true":
        raise HosterError("human_step", "FileKeeper demande un CAPTCHA pour ce fichier")
    try: countdown = max(0.0, min(float(_data(text, "countdown") or 0), FK_MAX_WAIT))
    except ValueError: countdown = 0.0
    # Measured 21/11: the page links the file as //filekeeper.net/<code>/<name>.
    named = re.search(r"//(?:www\.)?filekeeper\.net/" + re.escape(code) + r"/([^\"'<>?#/]{1,240})", _unescape(text), re.I)
    return {"page": page, "code": code, "wait": countdown, "filename": _safe_name(named.group(1)) if named else "",
            "form": {"op": "download2", "id": code, "rand": _data(text, "rand") or "", "referer": _data(text, "referer") or "",
                     "method_free": _data(text, "method") or "Free download", "down_direct": "1"}}


def _fk_finish(url: str, session, sleep, cancel, waiting) -> dict:
    if not is_filekeeper(url): raise HosterError("unsupported", "Adresse FileKeeper non reconnue")
    state = _fk_page(session, url)
    _wait(state["wait"], sleep, cancel, waiting, "FileKeeper")
    _status, _text, target, left = _fk_follow(session, state["page"], method="POST", data=state["form"],
                                              headers={"Referer": state["page"]})
    parts = urlsplit(target)
    host = (parts.hostname or "").lower()
    if not left or parts.scheme != "https" or not host or parts.username or parts.password or not _public_host(host):
        raise HosterError("unavailable", "FileKeeper n’a rendu aucun lien de téléchargement")
    return {"url": target, "host": host,
            "filename": state["filename"] or _safe_name(parts.path.rsplit("/", 1)[-1])}


def _public_host(host: str) -> bool:
    """FileKeeper hands the file over on another server: a public name, never a private address."""
    import ipaddress, socket
    if host in ("localhost",) or host.endswith((".local", ".lan", ".internal")): return False
    try: addresses = {info[4][0] for info in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)}
    except OSError: return False
    return bool(addresses) and all(ipaddress.ip_address(a.split("%")[0]).is_global for a in addresses)


DEFERRED = {"1fichier": (lambda url: bool(onefichier_id(url)), lambda s, url: _of_page(s, onefichier_id(url)), _of_finish),
            "filekeeper": (is_filekeeper, _fk_page, _fk_finish)}


def deferred_name(url: str) -> str:
    return next((name for name, (match, _, _) in DEFERRED.items() if match(url)), "")


def inspect_deferred(url: str, session=None) -> dict:
    """Preview: one read of the page (name, deleted, password, quota). No wait, no form."""
    name = deferred_name(url)
    if not name: raise HosterError("unsupported", "Hébergeur non pris en charge par ROMDeck")
    state = DEFERRED[name][1](session or _Session(), url)
    if not state["filename"]:
        raise HosterError("unavailable", "La page de l’hébergeur ne donne pas le nom du fichier")
    return {"hoster": name, "filename": state["filename"], "wait": int(state["wait"] + 0.5),
            "host": (urlsplit(url).hostname or "").lower()}


def finish_deferred(name: str, url: str, session=None, sleep=None, cancel=None, waiting=None) -> dict:
    """Download job: the wait the page imposes on every visitor, then its form; the direct link."""
    import time as _time
    if name not in DEFERRED or not DEFERRED[name][0](url):
        raise HosterError("unsupported", "Hébergeur non pris en charge par ROMDeck")
    return DEFERRED[name][2](url, session or _Session(), sleep or _time.sleep, cancel, waiting)
