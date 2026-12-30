"""Bounded GameSourceHub ROM Discovery client with an offline last-good cache."""
from __future__ import annotations

import hashlib
from http.client import IncompleteRead
import json
import os
import secrets
import re
import threading
import time
import uuid
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, urlencode, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from .netconnect import opener as fast_opener
from . import hosters
from . import __version__
from .systems import SYSTEM_ALIASES, SYSTEMS, canonical_system_id
from .discs import disc_number as _title_disc_number, disc_set_key


def _credit(value) -> str:
    """A developer or a publisher: one name, or a list of names (the first two)."""
    if isinstance(value, (list, tuple)):
        names = [_string(item.get("name") if isinstance(item, dict) else item, 120).strip() for item in value[:4]]
        return ", ".join([name for name in names if name][:2])[:200]
    return _string(value, 200).strip()


def _release_disc_number(item: dict) -> int:
    disc=item.get("disc") if isinstance(item.get("disc"),dict) else {}
    number=disc.get("number")
    if isinstance(number,int) and not isinstance(number,bool) and 0<number<100: return number
    return _title_disc_number(_string(item.get("title"),300))

# ROMDeck id → GameSourceHub platform id. GameSourceHub 0.1.323 answers 0 games, with no
# error, to `platform=gc|sms|gg` (test machine, 16/11/2026); its own ids are gamecube,
# mastersystem and gamegear. Requests always carry the provider id.
PROVIDER_PLATFORM_IDS = {romdeck: provider for provider, romdeck in SYSTEM_ALIASES.items()}


# Consoles GameSourceHub keeps inside another platform, picked by a release flag (filter
# `flag`, GameSourceHub 0.1.347): Amiga 1200 = the `amiga` releases flagged `aga`.
FLAGGED_CONSOLES = {'amiga1200': ('amiga', 'aga')}
GLOBAL_SEARCH_MIN = 2


# Wide images (hero, header) may be shown full frame by a launcher, so only a drawn
# illustration qualifies: IGDB "artworks" or a publisher's key art. A screenshot, a title
# screen or a libretro snapshot cropped to 16:9 does not, and neither does an image whose
# kind the catalogue does not declare.
ILLUSTRATION_KINDS = re.compile(r"^(?:igdb_)?(?:artworks?|key_?art|publisher(?:_[a-z_]+)?|official(?:_[a-z_]+)?)$")
SCREEN_KINDS = re.compile(r"screen|snap|shot|title|capture|frame")
SCREEN_URLS = re.compile(r"named_(?:titles|snaps)|thumbnails\.libretro|/snaps?/|/titles?/|screenshot", re.I)


def is_illustration(kind: str, url: str = "") -> bool:
    kind = (kind or "").strip().lower()
    return bool(ILLUSTRATION_KINDS.match(kind)) and not SCREEN_KINDS.search(kind) and not SCREEN_URLS.search(url or "")


def provider_platform_id(platform: str) -> str:
    value=str(platform or '')
    if value in FLAGGED_CONSOLES: return FLAGGED_CONSOLES[value][0]
    return PROVIDER_PLATFORM_IDS.get(value, value)


def same_provider_platform(provider_platform, system: str) -> bool:
    """A provider contract's platform is the console's own, or the one a flagged console lives in."""
    canonical=canonical_system_id(provider_platform)
    return bool(canonical) and (canonical==system or FLAGGED_CONSOLES.get(system,('',))[0]==canonical)

MAX_JSON_BYTES = 4 * 1024 * 1024
# GameSourceHub rejects longer search strings with HTTP 422 (string_too_long, 0.1.310).
STORE_QUERY_MAX = 150
SCHEMA = "gamesourcehub-rom-discovery-v1"
DOWNLOAD_SCHEMA = "gamesourcehub-rom-download-v1"
SYSTEM_ASSET_SCHEMA = "gamesourcehub-rom-system-assets-v1"
CORE_COMPONENT_SCHEMA = "gamesourcehub-libretro-cores-v1"
CORE_PREFLIGHT_SCHEMA = "libretro-core-v1"
SUPPLEMENTS_SCHEMA = "gamesourcehub-rom-supplements-v1"
GAME_SUPPLEMENTS_SCHEMA = "gamesourcehub-rom-game-supplements-v1"
# Contract 2 (GameSourceHub 0.1.367, 22/11/2026) only adds fields and the per-game list: contract 1 clients keep working.
SUPPLEMENT_CONTRACTS = (1, 2)
SUPPLEMENT_DOWNLOAD_SCHEMA = "gamesourcehub-rom-supplement-download-v1"
CORE_PROVIDER_SYSTEM_ALIASES = {"sms":"mastersystem", "gg":"gamegear"}
SYSTEM_ASSET_TYPE_ORDER = ("bios", "firmware", "utility", "decryption_keys", "support_files")
SYSTEM_ASSET_TYPES = frozenset(SYSTEM_ASSET_TYPE_ORDER)
# Historical gaming computers belong to the ROM catalog just like consoles.
# Only native-PC launcher families are excluded; unknown Windows/Linux/macOS
# identities already fail canonical_system_id and never enter Discovery.
STORE_EXCLUDED_SYSTEMS = frozenset({"dos", "scummvm"})
DIAGNOSTIC_FILE = "gamesourcehub-diagnostics.jsonl"
# Facets only change with the catalog revision; the bound keeps counts from drifting
# if a provider ever reuses a revision.
FACETS_CACHE_SECONDS = 15 * 60
# Catalogue being rebuilt: « index_preparing » for downloads, « rom_index_preparing » for ROM
# discovery (seen on the test machine, 19/11/2026, GameSourceHub 0.1.351: retried, then shown as unavailable).
INDEX_PREPARING_CODES = frozenset({"index_preparing", "rom_index_preparing"})
_DIAGNOSTIC_LOCK = threading.Lock()
_TRACE_RE = re.compile(r"^[0-9a-f]{32}$")


def _diagnostic_suffix(error) -> str:
    diagnostic=getattr(error,"diagnostic",{})
    trace=diagnostic.get("trace_id") if isinstance(diagnostic,dict) else ""
    return f" · trace {trace}" if trace else " · trace indisponible"


def public_diagnostic(value) -> dict:
    """Project one copyable, secret-free provider attempt for UI/support."""
    if not isinstance(value,dict):return {}
    return {key:value.get(key) for key in (
      "v","started_utc","finished_utc","operation_id","phase","attempt","method","route",
      "http_status","trace_id","trace_unavailable","server_version","error_code","retryable",
      "refresh_required","retry_after_s","network_ms","server_ms","local_error_type",
      "validation_field","validation_type","response_headers_sent","response_complete")}


def _validation_issue(payload) -> dict:
    """Keep only the first validation field path and type, never input or text."""
    if not isinstance(payload,dict):return {}
    details=payload.get("detail")
    item=details[0] if isinstance(details,list) and details and isinstance(details[0],dict) else {}
    loc=item.get("loc")
    if not isinstance(loc,(list,tuple)):loc=[]
    path=[]
    for part in loc[:8]:
        value=str(part)
        if len(value)>80 or not re.fullmatch(r"[A-Za-z0-9_.:-]+",value):continue
        path.append(value)
    kind=_string(item.get("type"),80)
    if kind and not re.fullmatch(r"[A-Za-z0-9_.:-]+",kind):kind=""
    return {"loc":path,"type":kind} if path or kind else {}


def _registry_console_labels(result: dict) -> dict:
    """Console chips use ROMDeck's own names: the provider's labels can carry typos or
    odd casing ("Entext Adventure Vision", "Amiga Cd32", "Amstrad Cpc", 18/11/2026)."""
    items=[]
    for item in result.get("items") or []:
        system=SYSTEMS.get(canonical_system_id(item.get("id"))) if isinstance(item,dict) else None
        items.append({**item,"label":system.label} if system else item)
    return {**result,"items":items}


class SnapshotMismatchError(RuntimeError):
    """The requested ROM catalog snapshot is no longer served upstream."""

    def __init__(self, message="GameSourceHub ROM snapshot changed", diagnostic=None):
        self.provider_code="catalog_revision_mismatch"
        self.retryable=False
        self.diagnostic=diagnostic if isinstance(diagnostic,dict) else {}
        super().__init__(message+_diagnostic_suffix(self))


class PreflightContextError(RuntimeError):
    """A fresh download preflight rejected one of the declared client contexts."""

    def __init__(self, provider_code: str, retryable=False, diagnostic=None, payload=None):
        self.provider_code=_string(provider_code,80) or "download_context_rejected"
        self.retryable=retryable is True
        self.diagnostic=diagnostic if isinstance(diagnostic,dict) else {}
        self.provider_payload=payload if isinstance(payload,dict) else {}
        super().__init__(self.provider_code+_diagnostic_suffix(self))


class ProviderTemporaryError(RuntimeError):
    """A fresh provider selection cannot be checked while its index rebuilds."""

    def __init__(self, provider_code: str, retryable=True, diagnostic=None):
        self.provider_code=_string(provider_code,80) or "provider_temporarily_unavailable"
        self.retryable=retryable is True
        self.diagnostic=diagnostic if isinstance(diagnostic,dict) else {}
        super().__init__(self.provider_code+_diagnostic_suffix(self))


class ProviderPermissionError(PermissionError):
    def __init__(self, provider_code: str, diagnostic=None):
        self.provider_code=_string(provider_code,80) or "access_denied"
        self.retryable=False
        self.diagnostic=diagnostic if isinstance(diagnostic,dict) else {}
        super().__init__(self.provider_code+_diagnostic_suffix(self))


class ProviderHTTPError(RuntimeError):
    def __init__(self, status: int, provider_code: str, retryable=False, diagnostic=None,
                 payload=None):
        self.status=int(status)
        self.provider_code=_string(provider_code,80) or "provider_http_error"
        self.retryable=retryable is True
        self.diagnostic=diagnostic if isinstance(diagnostic,dict) else {}
        field=_string(self.diagnostic.get("validation_field"),160)
        kind=_string(self.diagnostic.get("validation_type"),80)
        self.validation_issue=({"loc":field.split("."),"type":kind}
                               if field or kind else _validation_issue(payload))
        super().__init__(f"HTTP {self.status} [{self.provider_code}]"+_diagnostic_suffix(self))

_DAT_SUFFIX = re.compile(r"\s*(\([^()]+\)|\[[^\[\]]+\])\s*$")
_SERIAL_TAG = re.compile(r"^(?:SCUS|SLUS|SLES|SCES|SLPS|SLPM|SCPH|NPUB|NPEB|BLUS|BLES|BCUS|BCES|CUSA|ULUS|ULES|T-[0-9A-Z]+)[-_ ]?[0-9A-Z.-]*$", re.I)
_LANGUAGE_TAG = re.compile(r"^(?:[A-Z][a-z]?(?:,[A-Z][a-z]?)+(?:\+[A-Z][a-z]?(?:,[A-Z][a-z]?)+)?|En(?:glish)?|Fr(?:ench)?|De(?:utsch)?|Es(?:panol)?|It(?:alian)?|Nl(?:Dutch)?)$", re.I)
_DUMP_TAG = re.compile(r"^(?:!|a[0-9]*|b[0-9]*|f[0-9]*|h[0-9A-Z+_-]*|o[0-9]*|p[0-9]*|t[0-9A-Z+_-]*)$", re.I)
_TECHNICAL_TAG = re.compile(
    r"^(?:Aftermarket|Homebrew|Unlicensed|Unl|Proto(?:type)?|Beta|Alpha|Demo|Sample|Promo|"
    r"Rev(?:ision)?\s*[0-9A-Z.]+|v(?:er(?:sion)?)?\s*[0-9][0-9A-Z._-]*|"
    r"USA|UK|Europe|World|Japan|Korea|Asia|Australia|Brazil|Canada|France|Germany|Spain|Italy|"
    r"Numbered Edition|[0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{2}xx)$", re.I)
_ROM_EXTENSION = re.compile(r"\.(?:3ds|7z|a26|a52|a78|bin|chd|cue|dsk|elf|exe|gb|gba|gbc|gen|iso|md|n64|nds|nro|pbp|rar|rom|sfc|smc|v64|wad|wbfs|xci|zip)$", re.I)
_INVERTED_ARTICLE_SUBTITLE = re.compile(r"^(.*(?:\s-\s|:\s))(.+),\s+(The|A|An)$", re.I)
_INVERTED_ARTICLE = re.compile(r"^(.+),\s+(The|A|An)$", re.I)


class SameOriginRedirects(HTTPRedirectHandler):
    def __init__(self, origin: str):
        super().__init__()
        self.origin = origin

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if _origin(newurl) != self.origin:
            raise ValueError("GameSourceHub redirect left the configured origin")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _origin(url: str) -> str:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("GameSourceHub must use an HTTPS origin without credentials")
    host = parsed.hostname.lower()
    port = f":{parsed.port}" if parsed.port else ""
    return f"https://{host}{port}"


def _string(value, limit=1000) -> str:
    return str(value)[:limit] if value is not None else ""


DESCRIPTION_LANGUAGES = ("fr", "en")
ABOUT_MAX = 600


def short_text(value, limit=ABOUT_MAX) -> str:
    """A description cut for a short field: whitespace folded, at most ``limit`` characters, cut after the last full
    sentence that fits (when that keeps at least a third of it), else after the last word, with « … »."""
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if len(text) <= limit:
        return text
    head = text[:limit - 1]
    sentence = max(head.rfind(". "), head.rfind("! "), head.rfind("? "))
    if sentence >= limit // 3:
        return head[:sentence + 1]
    space = head.rfind(" ")
    return (head[:space] if space >= limit // 3 else head).rstrip(" ,;:–—-") + "…"


def _descriptions(merged: dict, lang: str = ""):
    """(description to show, its language or '', credit, short texts by language) from GameSourceHub's fields:
    ``description`` and ``descriptionLanguage`` (« en » for IGDB's summary), ``descriptions`` (language → text),
    ``descriptionSources`` (language → provider, url, licence), ``localizedDescription`` and its language (asked with
    ``lang``). A description whose language is not said is shown as before but never given as a language's text, except
    IGDB's summary, which is English."""
    base = _string(merged.get("description"), 8000).strip()
    base_lang = _string(merged.get("descriptionLanguage") or merged.get("description_language"), 8).strip().lower()
    if base_lang not in DESCRIPTION_LANGUAGES:
        base_lang = "en" if (base and "descriptionLanguage" not in merged
                             and str(merged.get("metadata_source") or "").strip().lower() == "igdb") else ""
    texts = {}
    by_language = merged.get("descriptions") if isinstance(merged.get("descriptions"), dict) else {}
    for code in DESCRIPTION_LANGUAGES:
        value = by_language.get(code)
        if isinstance(value, str) and value.strip():
            texts[code] = value.strip()[:8000]
    localized = _string(merged.get("localizedDescription"), 8000).strip()
    localized_lang = _string(merged.get("localizedDescriptionLanguage"), 8).strip().lower()
    if localized and localized_lang in DESCRIPTION_LANGUAGES:
        texts.setdefault(localized_lang, localized)
    if base and base_lang:
        texts.setdefault(base_lang, base)
    if lang in texts:
        chosen, chosen_lang = texts[lang], lang
    elif base:
        chosen, chosen_lang = base, base_lang
    elif "en" in texts:
        chosen, chosen_lang = texts["en"], "en"
    else:
        chosen, chosen_lang = (next(iter(texts.items()))[::-1] if texts else ("", ""))
    sources = merged.get("descriptionSources") if isinstance(merged.get("descriptionSources"), dict) else {}

    def credit_of(code):
        source = sources.get(code) if isinstance(sources.get(code), dict) else {}
        provider = _string(source.get("provider"), 40).strip().lower()
        url = _string(source.get("url"), 500).strip()
        if not provider or (url and not re.match(r"^https://[^\s\"'<>]+$", url)):
            return {}
        return {"provider": provider, "url": url, "license": _string(source.get("license"), 40).strip()}

    credit = credit_of(chosen_lang) if chosen_lang and chosen == texts.get(chosen_lang) else {}
    about = {}
    for code, value in texts.items():
        line = short_text(value)
        if credit_of(code).get("provider") == "wikipedia":
            # CC BY-SA 4.0: the text says where it comes from wherever it is shown.
            mark = " (Wikipédia, CC BY-SA 4.0)" if code == "fr" else " (Wikipedia, CC BY-SA 4.0)"
            line = short_text(value, ABOUT_MAX - len(mark)) + mark
        about[code] = line
    return chosen, chosen_lang, credit, about


def _rating(value, maximum):
    """A number of the catalogue between 0 and ``maximum``, else None (IGDB's rating, its number of ratings)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        return None
    return value if 0 <= value <= maximum else None


def _strings(value, limit=16, item_limit=120) -> list[str]:
    if not isinstance(value, list):
        return []
    result = []
    for item in value[:limit]:
        text = _string(item.get("name") if isinstance(item, dict) else item, item_limit).strip()
        if text and text not in result:
            result.append(text)
    return result


def _bounded_int(value, maximum=64):
    if isinstance(value, bool):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if 0 < number <= maximum else None


def _asset_version(value) -> dict:
    if not isinstance(value,dict): return {}
    components=[]
    for item in (value.get('components') if isinstance(value.get('components'),list) else [])[:12]:
        number=_bounded_int(item,1_000_000_000)
        if number is not None: components.append(number)
    return {'label':_string(value.get('label'),80),'scheme':_string(value.get('scheme'),40),
      'components':components,'comparison_scope':_string(value.get('comparisonScope'),80),
      'provenance':_string(value.get('provenance'),240),
      'payload_verified':value.get('payloadVerified') is True,
      'conflict':value.get('conflict') is True,'console_model':_string(value.get('consoleModel'),80),
      'region':_string(value.get('region'),40),'romver':_string(value.get('romver'),80)}


def _asset_dates(value) -> dict:
    if not isinstance(value,dict): return {}
    result={}
    for name in ('buildDate','releasedAt','sourcePublishedAt','sourceUpdatedAt','fileUploadedAt',
                 'sourceUploadMonth','profiledAt','metadataCheckedAt','catalogDate'):
        raw=value.get(name)
        if not isinstance(raw,dict): continue
        date={'value':_string(raw.get('value'),40),'precision':_string(raw.get('precision'),16),
              'meaning':_string(raw.get('meaning'),100),'provenance':_string(raw.get('provenance'),240),
              'payload_verified':raw.get('payloadVerified') is True}
        if date['value']: result[name]=date
    return result


def _release_year(value) -> int | None:
    if isinstance(value, bool): return None
    try: year = int(value)
    except (TypeError, ValueError): return None
    return year if 1950 <= year <= 2100 else None


# GSH 0.1.303 typed tags removed from the public title. Serials and dump dates
# stay out of the visible label: they are file facts, not what a player reads.
_TITLE_TAG_KINDS_SHOWN = ("disc","region","language","revision","flag","annotation")


def _provider_title_tags(item: dict) -> list[str]:
    tags: list[str] = []
    raw = item.get("titleTags")
    for value in (raw if isinstance(raw, list) else [])[:16]:
        if not isinstance(value, dict) or value.get("kind") not in _TITLE_TAG_KINDS_SHOWN: continue
        label = _string(value.get("label"), 60).strip()
        if label and label not in tags: tags.append(label)
    return tags[:8]


def _source_title(item: dict, shown: str) -> str:
    """DAT name replaced by a provider title (FF IV shown as FF II); empty when identical."""
    value = _string(item.get("sourceTitle"), 300).strip()
    return value if value and value.casefold() != (shown or "").casefold() else ""


def _display_title(item: dict) -> tuple[str, str, list[str], str]:
    """Prefer an upstream official title, else hide only recognised DAT metadata suffixes."""
    metadata = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
    original = _string(item.get("title") or item.get("name"), 500).strip()
    official = ""
    for key in ("officialTitle", "official_title", "displayTitle", "display_title"):
        official = _string(item.get(key) or metadata.get(key), 500).strip()
        if official:
            break
    if official:
        return official, original or official, _provider_title_tags(item), "upstream_official"
    title = _ROM_EXTENSION.sub("", original).rstrip()
    tags: list[str] = []
    while title:
        match = _DAT_SUFFIX.search(title)
        if not match:
            break
        token = match.group(1)[1:-1].strip()
        recognised = bool(_SERIAL_TAG.fullmatch(token) or _LANGUAGE_TAG.fullmatch(token)
                          or _DUMP_TAG.fullmatch(token)
                          or _TECHNICAL_TAG.fullmatch(token))
        if not recognised:
            break
        tags.insert(0, token)
        title = title[:match.start()].rstrip()
    subtitle_article = _INVERTED_ARTICLE_SUBTITLE.fullmatch(title)
    article = _INVERTED_ARTICLE.fullmatch(title)
    if subtitle_article:
        title = f"{subtitle_article.group(1)}{subtitle_article.group(3)} {subtitle_article.group(2)}"
    elif article:
        title = f"{article.group(2)} {article.group(1)}"
    return title or original, original, tags[:8], "derived_from_source"


def _inspection_evidence(inspection: dict) -> dict:
    result={}
    preferred=inspection.get("preferredMember")
    if isinstance(preferred,dict):
        name=_string(preferred.get("name"),240)
        if name and "/" not in name and "\\" not in name and ".." not in name and "\0" not in name:
            result["preferred_member"]={"name":name,"contractVersion":preferred.get("contractVersion",1)}
    media=inspection.get("mediaConsistency")
    if isinstance(media,dict):
        result["media_consistency"]={
          "platformMismatchSuspected":media.get("platformMismatchSuspected") is True,
          "medium":_string(media.get("medium"),24),"largestMember":_string(media.get("largestMember"),200),
          "largestMemberBytes":_bounded_int(media.get("largestMemberBytes"),16*1024**4),
          "mediumCapacityBytes":_bounded_int(media.get("mediumCapacityBytes"),16*1024**4)}
    header=inspection.get("cartridgeHeader")
    if isinstance(header,dict) and isinstance(header.get("headered"),bool):
        result["cartridge_header"]={"headered":header["headered"],"launchRisk":_string(header.get("launchRisk"),80)}
    return result


_SWITCH_NAME=re.compile(r"\[(0100[0-9A-Fa-f]{12})\](?:\[v(\d{1,10})\])?")


def _supplement_identity(raw: dict) -> dict:
    """What a supplement line says of its content: version label and number, title ids. GameSourceHub gives them when the
    source does; a Switch file name (« … [0100152000022800][v1507328] … ») gives them otherwise. Never verified."""
    version=_string(raw.get("version"),40)
    number=raw.get("versionNumber")
    number=number if isinstance(number,int) and not isinstance(number,bool) and 0<=number<2**32 else None
    title=_string(raw.get("titleId"),16).upper();base=_string(raw.get("baseTitleId"),16).upper()
    found=_SWITCH_NAME.search(_string(raw.get("filename"),240))
    if found:
        title=title or found.group(1).upper()
        if number is None and found.group(2): number=int(found.group(2))
    if title and not re.fullmatch(r"[0-9A-F]{16}",title): title=""
    if base and not re.fullmatch(r"[0-9A-F]{16}",base): base=""
    if title and not base and str(raw.get("package_type") or "").lower()=="update" and title.endswith("800"):
        base=title[:-3]+"000"
    return {"version":version,"version_number":number,"title_id":title,"base_title_id":base,
            "version_verified":raw.get("versionVerified") is True}


CACHE_MAX_AGE = 30 * 86400
CACHE_MAX_RESPONSES = 1000
_CACHE_BODY = re.compile(r"[0-9a-f]{64}\.json")
_CACHE_FACETS = re.compile(r"facets-[0-9a-f]{32}\.json")


def purge_cache(cache_dir: Path, now=time.time, max_age: float = CACHE_MAX_AGE,
                keep: int = CACHE_MAX_RESPONSES) -> dict:
    """The catalogue's answers were kept for ever (3 416 files, 46 MB in six weeks on a console). At start:
    answers older than 30 days go, then the oldest beyond 1 000, with their ETag; temporary files a stopped
    write left behind go after an hour. Only ROMDeck's own cache names; the diagnostics log stays."""
    removed = {"responses": 0, "temporary": 0, "bytes": 0}
    folder = Path(cache_dir)
    try: entries = list(os.scandir(folder))
    except OSError: return removed
    clock = now()
    bodies = []
    def drop(path: Path) -> bool:
        try:
            size = path.stat().st_size
            path.unlink()
        except OSError:
            return False
        removed["bytes"] += size
        return True
    for entry in entries:
        try:
            if not entry.is_file(follow_symlinks=False): continue
            mtime = entry.stat(follow_symlinks=False).st_mtime
        except OSError:
            continue
        name = entry.name
        if name.endswith((".tmp", ".part")):
            if clock - mtime > 3600 and drop(Path(entry.path)): removed["temporary"] += 1
        elif _CACHE_BODY.fullmatch(name) or _CACHE_FACETS.fullmatch(name):
            bodies.append((mtime, Path(entry.path)))
    bodies.sort(reverse=True)
    for index, (mtime, path) in enumerate(bodies):
        if (clock - mtime > max_age or index >= keep) and drop(path):
            removed["responses"] += 1
            if _CACHE_BODY.fullmatch(path.name):
                drop(path.with_name(path.name[:-5] + ".meta.json"))
    return removed


class StoreClient:
    def __init__(self, configured_url: str, cache_dir: Path, operation_id: str = ""):
        if not configured_url:
            raise ValueError("Configure the GameSourceHub URL first")
        self.origin = _origin(configured_url)
        path = urlsplit(configured_url).path.rstrip("/")
        if path in ("", "/"):
            self.path_prefix = ""
            self.bootstrap_path = "/api/rom-discovery/bootstrap"
        elif path.endswith("/api/rom-discovery/bootstrap") or path.endswith("/api/rom-discovery/capabilities"):
            marker = path.rfind("/api/rom-discovery/")
            self.path_prefix = path[:marker]
            self.bootstrap_path = path[marker:]
        else:
            raise ValueError("Use the GameSourceHub origin or ROM Discovery bootstrap URL")
        # A client lives for one operation (one preview, one job, one RPC). Within it the
        # bootstrap and system-asset pages are reused: an Amiga acquisition preview sent
        # 121 bootstraps and 113 identical list pages (one walk per BIOS requirement).
        self._operation_bootstrap = None
        # Tests replace it; None means a real request (hosters._fetch).
        self._hoster_fetch = None
        self._hoster_session = None
        # debrid.Client when the author saved a key (Service._store), else None: no debrid call at all.
        self._debrid = None
        self._asset_pages = {}
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.opener = fast_opener(SameOriginRedirects(self.origin))
        try:
            self.operation_id=str(uuid.UUID(operation_id)) if operation_id else str(uuid.uuid4())
        except (ValueError,AttributeError):
            raise ValueError("GameSourceHub operation id must be a UUID")
        self.last_diagnostic={}

    @staticmethod
    def _route_template(path: str) -> str:
        route=urlsplit(path).path
        patterns=(
          (r"(/games)/[^/]+",r"\1/{game_id}"),
          (r"(/releases)/[^/]+",r"\1/{release_id}"),
          (r"(/artifacts)/[^/]+",r"\1/{artifact_id}"),
          (r"(/supplements)/[^/]+",r"\1/{supplement_id}"),
          (r"(/requirements)/[^/]+",r"\1/{requirement_id}"),
          (r"(/system-assets)/[^/]+",r"\1/{requirement_id}"),
          (r"(/core-components)/[^/]+",r"\1/{component_id}"),
        )
        for pattern,replacement in patterns: route=re.sub(pattern,replacement,route)
        return route[:500]

    @staticmethod
    def _phase(path: str) -> str:
        route=urlsplit(path).path
        if route.endswith("/inspection"): return "artifact_inspection"
        if "/supplements" in route: return "supplement"
        if "download-resolver" in route: return "resolver"
        if "system-assets" in route: return "system_asset"
        if "core-components" in route: return "core_component"
        if "store-downloads" in route: return "preflight"
        if route.endswith("/bootstrap") or route.endswith("/capabilities"): return "capabilities"
        if "/games/" in route: return "game_detail"
        if route.endswith("/games"): return "game_list"
        return "discovery"

    @staticmethod
    def _header(headers, name: str) -> str:
        try:return _string(headers.get(name),300).strip()
        except (AttributeError,TypeError):return ""

    def _diagnostic(self, method: str, path: str, params: dict | None, attempt: int,
                    started_utc: str, started: float, status: int | None,
                    headers=None, payload=None, local_error: str = "") -> dict:
        payload=payload if isinstance(payload,dict) else {}
        nested=payload.get("diagnostic") if isinstance(payload.get("diagnostic"),dict) else {}
        trace=self._header(headers,"X-GSH-Trace-Id").lower()
        if not _TRACE_RE.fullmatch(trace): trace=""
        error_code=(self._header(headers,"X-GSH-Error-Code")
                    or _string(nested.get("errorCode") or payload.get("code"),80))
        raw_retry=self._header(headers,"X-GSH-Retryable").lower()
        retryable=(True if raw_retry=="true" else False if raw_retry=="false"
                   else payload.get("retryable") is True)
        if status==429 and not raw_retry and "retryable" not in payload:retryable=True
        retry_after=self._header(headers,"Retry-After")
        try:retry_after_s=max(0,min(3600,int(retry_after))) if retry_after else None
        except ValueError:
            try:
                target=parsedate_to_datetime(retry_after)
                if target.tzinfo is None:target=target.replace(tzinfo=timezone.utc)
                retry_after_s=max(0,min(3600,int((target-datetime.now(timezone.utc)).total_seconds())))
            except (TypeError,ValueError,OverflowError):retry_after_s=None
        server_ms=self._header(headers,"X-GSH-Response-Ms")
        try:server_ms_value=max(0,min(3_600_000,float(server_ms))) if server_ms else None
        except ValueError:server_ms_value=None
        validation_field=(self._header(headers,"X-GSH-Validation-Field")
                          or _string(nested.get("validationField"),160))
        validation_type=(self._header(headers,"X-GSH-Validation-Type")
                         or _string(nested.get("validationType"),80))
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",validation_field):validation_field=""
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}",validation_type):validation_type=""
        nested_headers=nested.get("responseHeadersSent")
        response_headers_sent=(nested_headers if isinstance(nested_headers,bool)
                               else status not in (None,0))
        nested_complete=nested.get("responseComplete")
        response_complete=(nested_complete if isinstance(nested_complete,bool)
                           else bool(response_headers_sent and not local_error))
        selection={}
        for key in ("canonical_game_id","game_id","catalog_revision","source_id",
                    "client_domain","execution_revision","artifact_id","platform","source"):
            if isinstance(params,dict) and params.get(key) not in (None,""):
                selection[key]=_string(params[key],512)
        result={"v":1,"started_utc":started_utc,
          "finished_utc":datetime.now(timezone.utc).isoformat(),
          "operation_id":self.operation_id,"phase":self._phase(path),"attempt":attempt,
          "method":method,"route":self._route_template(path),"http_status":status,
          "trace_id":trace,"trace_unavailable":not bool(trace),
          "server_version":self._header(headers,"X-GSH-Server-Version"),
          "error_code":error_code,"retryable":retryable,
          "refresh_required":payload.get("refreshRequired") is True,
          "retry_after_s":retry_after_s,"network_ms":round((time.monotonic()-started)*1000,3),
          "server_ms":server_ms_value,"local_error_type":_string(local_error,80),
          "validation_field":validation_field,"validation_type":validation_type,
          "response_headers_sent":response_headers_sent,"response_complete":response_complete,
          "selection":selection}
        return result

    def _record_diagnostic(self, value: dict) -> None:
        self.last_diagnostic=dict(value)
        encoded=(json.dumps(value,separators=(",",":"),ensure_ascii=True)+"\n").encode()
        if len(encoded)>8192:return
        path=self.cache_dir/DIAGNOSTIC_FILE
        with _DIAGNOSTIC_LOCK:
            if path.exists() and path.stat().st_size>2*1024*1024:
                try:
                    lines=path.read_bytes().splitlines()[-1000:]
                    tmp=path.with_suffix(".tmp")
                    tmp.write_bytes(b"\n".join(lines)+b"\n")
                    os.replace(tmp,path)
                except OSError:
                    pass
            fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_APPEND,0o600)
            with os.fdopen(fd,"ab") as stream:
                stream.write(encoded)

    def _request_headers(self, content_type: bool = False) -> dict:
        headers={"Accept":"application/json","User-Agent":f"ROMDeck/{__version__}",
          "X-GSH-Client":"romdeck","X-GSH-Client-Version":__version__,
          "X-GSH-Operation-Id":self.operation_id}
        if content_type:headers["Content-Type"]="application/json"
        return headers

    def _url(self, path: str, params: dict | None = None) -> str:
        parsed_path = urlsplit(path).path
        if self.path_prefix and parsed_path.startswith("/api/"):
            path = self.path_prefix + path
        url = urljoin(self.origin + "/", path)
        allowed_prefix = self.path_prefix + "/api/"
        if _origin(url) != self.origin or not urlsplit(url).path.startswith(allowed_prefix):
            raise ValueError("Unsafe GameSourceHub API path")
        if params:
            url += ("&" if "?" in url else "?") + urlencode(params)
        return url

    def _cache_paths(self, url: str):
        key = hashlib.sha256(url.encode()).hexdigest()
        return self.cache_dir / f"{key}.json", self.cache_dir / f"{key}.meta.json"

    INSPECTION_TIMEOUT = 90

    def _request(self, path: str, params: dict | None = None, allow_cache=True,
                 force_refresh=False, timeout: float = 15) -> dict:
        url = self._url(path, params)
        body_path, meta_path = self._cache_paths(url)
        meta = {}
        if meta_path.is_file():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                meta = {}
        headers = self._request_headers()
        # 25/12/2026: an ETag whose answer is gone (purged, removed) got 304 and nothing to show, at every request.
        if allow_cache and not force_refresh and meta.get("etag") and body_path.is_file():
            headers["If-None-Match"] = meta["etag"]
        last_diagnostic={}
        # Two attempts on every path; on the cached path only a catalogue rebuild uses the second.
        for attempt in range(1,3):
            started=time.monotonic();started_utc=datetime.now(timezone.utc).isoformat()
            try:
                with self.opener.open(Request(url, headers=headers), timeout=timeout) as response:
                    if _origin(response.geturl()) != self.origin:
                        raise ValueError("GameSourceHub response left the configured origin")
                    try:
                        raw = response.read(MAX_JSON_BYTES + 1)
                    except (OSError,TimeoutError,IncompleteRead) as error:
                        diagnostic=self._diagnostic("GET",path,params,attempt,started_utc,started,
                          getattr(response,"status",200),response.headers,
                          {"code":"response_interrupted","diagnostic":{
                            "responseHeadersSent":True,"responseComplete":False}},
                          local_error=type(error).__name__)
                        self._record_diagnostic(diagnostic);error.gsh_diagnostic=diagnostic;raise
                    if len(raw) > MAX_JSON_BYTES:
                        raise ValueError("GameSourceHub response exceeds the safety limit")
                    payload = json.loads(raw)
                    if not isinstance(payload, dict):
                        raise ValueError("GameSourceHub response must be an object")
                    diagnostic=self._diagnostic("GET",path,params,attempt,started_utc,started,
                      getattr(response,"status",200),response.headers,payload)
                    self._record_diagnostic(diagnostic)
                    if allow_cache:
                        # A cache that cannot be written (disk full) is not a network failure: the answer is used.
                        try: self._write_cache(body_path, meta_path, raw, response.headers.get("ETag", ""))
                        except OSError: pass
                    payload=dict(payload);payload["_gsh_diagnostic"]=diagnostic
                    return payload
            except HTTPError as error:
                try:
                    raw=error.read(8192+1)
                    payload=json.loads(raw) if len(raw)<=8192 else {}
                except (OSError,ValueError):
                    payload={}
                diagnostic=self._diagnostic("GET",path,params,attempt,started_utc,started,
                  error.code,error.headers,payload)
                self._record_diagnostic(diagnostic);last_diagnostic=diagnostic
                if error.code == 304 and "If-None-Match" in headers:
                    try:
                        cached=json.loads(body_path.read_text(encoding="utf-8"))
                        if not isinstance(cached, dict): raise ValueError("Invalid cached GameSourceHub response")
                    except (OSError, ValueError):
                        # An unreadable kept answer is asked for again in full, once.
                        headers.pop("If-None-Match", None)
                        if attempt == 1: continue
                    else:
                        # still in use: the purge counts its age from here
                        try: os.utime(body_path)
                        except OSError: pass
                        cached=dict(cached);cached["_gsh_diagnostic"]=diagnostic
                        return cached
                code=diagnostic["error_code"] or {
                  401:"authentication_required",403:"access_denied",409:"selection_conflict",
                  422:"validation_error",429:"rate_limited",503:"service_unavailable"}.get(
                    error.code,"provider_http_error")
                retryable=diagnostic["retryable"]
                # A rebuild is retried once on every path (lists included): a cached page would
                # otherwise hide a catalogue that is ready two seconds later.
                if (attempt==1 and retryable
                        and ((not allow_cache and error.code==429) or (error.code==503 and code in INDEX_PREPARING_CODES))):
                    time.sleep(min(2,diagnostic.get("retry_after_s") or 0.25))
                    continue
                if error.code==409:
                    if code=="catalog_revision_mismatch":
                        raise SnapshotMismatchError(diagnostic=diagnostic) from error
                    raise PreflightContextError(code,retryable,diagnostic,payload) from error
                if error.code in (429,503) and not allow_cache:
                    raise ProviderTemporaryError(code,retryable,diagnostic) from error
                if error.code in (401,403):
                    raise ProviderPermissionError(code,diagnostic) from error
                if not allow_cache or not body_path.is_file():
                    raise ProviderHTTPError(error.code,code,retryable,diagnostic,payload) from error
                break
            except (OSError,TimeoutError) as error:
                diagnostic=self._diagnostic("GET",path,params,attempt,started_utc,started,0,
                  local_error=type(error).__name__)
                self._record_diagnostic(diagnostic);last_diagnostic=diagnostic
                if not allow_cache or not body_path.is_file():
                    error.gsh_diagnostic=diagnostic
                    raise
                break
            except ValueError as error:
                diagnostic=self._diagnostic("GET",path,params,attempt,started_utc,started,None,
                  local_error=type(error).__name__)
                self._record_diagnostic(diagnostic);error.gsh_diagnostic=diagnostic;raise
        payload = json.loads(body_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Invalid cached GameSourceHub response")
        payload = dict(payload)
        payload["offline_cached"] = True
        if last_diagnostic:payload["_gsh_diagnostic"]=last_diagnostic
        return payload

    def _post(self, path: str, payload: dict) -> dict:
        """POST one bounded JSON intent to the configured GameSourceHub origin."""
        if path != "/api/download-resolver/resolve":
            raise ValueError("Unsupported GameSourceHub resolver endpoint")
        raw=json.dumps(payload,separators=(",",":"),ensure_ascii=True).encode()
        if len(raw)>16*1024:
            raise ValueError("GameSourceHub resolver request exceeds the safety limit")
        url=self._url(path)
        request=Request(url,data=raw,method="POST",headers=self._request_headers(True))
        diagnostic={};result={};status=0;response_url=url;response_raw=b""
        for attempt in range(1,3):
            started=time.monotonic();started_utc=datetime.now(timezone.utc).isoformat()
            try:
                with self.opener.open(request,timeout=30) as response:
                    status=getattr(response,"status",200);response_url=response.geturl()
                    try:
                        response_raw=response.read(MAX_JSON_BYTES+1)
                    except (OSError,TimeoutError,IncompleteRead) as error:
                        diagnostic=self._diagnostic("POST",path,None,attempt,started_utc,started,
                          status,response.headers,{"code":"response_interrupted","diagnostic":{
                            "responseHeadersSent":True,"responseComplete":False}},
                          local_error=type(error).__name__)
                        self._record_diagnostic(diagnostic);error.gsh_diagnostic=diagnostic;raise
                    try:diagnostic_payload=json.loads(response_raw)
                    except ValueError:diagnostic_payload={}
                    diagnostic=self._diagnostic("POST",path,None,attempt,started_utc,started,status,
                                                response.headers,diagnostic_payload)
                    self._record_diagnostic(diagnostic)
                break
            except HTTPError as error:
                status=error.code;response_url=error.geturl()
                response_raw=error.read(MAX_JSON_BYTES+1)
                try:diagnostic_payload=json.loads(response_raw) if len(response_raw)<=8192 else {}
                except ValueError:diagnostic_payload={}
                diagnostic=self._diagnostic("POST",path,None,attempt,started_utc,started,status,
                                            error.headers,diagnostic_payload)
                self._record_diagnostic(diagnostic)
                if (attempt==1 and diagnostic["retryable"]
                        and (status==429 or (status==503
                             and diagnostic["error_code"]=="index_preparing"))):
                    time.sleep(min(2,diagnostic.get("retry_after_s") or .25));continue
                break
            except (OSError,TimeoutError) as error:
                diagnostic=self._diagnostic("POST",path,None,attempt,started_utc,started,0,
                                            local_error=type(error).__name__)
                self._record_diagnostic(diagnostic);error.gsh_diagnostic=diagnostic;raise
        if _origin(response_url)!=self.origin:
            raise ValueError("GameSourceHub resolver response left the configured origin")
        if len(response_raw)>MAX_JSON_BYTES:
            raise ValueError("GameSourceHub resolver response exceeds the safety limit")
        try: result=json.loads(response_raw)
        except ValueError as error: raise ValueError("Invalid GameSourceHub resolver response") from error
        if not isinstance(result,dict):
            raise ValueError("GameSourceHub resolver response must be an object")
        if status in (401,403):
            return {"download_ready":False,"interactive_required":True,
                    "code":"browser_required",
                    "reason":"source_authentication_or_protection_required",
                    "_gsh_diagnostic":diagnostic}
        if status>=400:
            return {"download_ready":False,
                    "interactive_required":result.get("interactive_required") is True,
                    "code":_string(result.get("code") or "resolver_refused",80),
                    "reason":_string(result.get("reason") or result.get("detail"),300),
                    "retryable":result.get("retryable") is True,
                    "_gsh_diagnostic":diagnostic}
        result=dict(result);result["_gsh_diagnostic"]=diagnostic
        return result

    DEBRID_RESOLVERS=frozenset({"1fichier","filekeeper","vikingfile"})

    def resolve_artifact(self, artifact: dict) -> dict:
        """Resolve one explicit file choice; a saved debrid key is tried first on a hoster page.

        PC request of 19/12/2026: any debrid failure gives the page back to the usual path, unchanged;
        the result then says so in `debrid_fallback` (a readable reason, never the key)."""
        unlocked=self._debrid_unlock(artifact)
        if unlocked and unlocked.get("download_ready"): return unlocked
        result=self._resolve_artifact_usual(artifact)
        if unlocked and isinstance(result,dict):
            result={**result,"debrid_fallback":unlocked.get("reason") or "Le service de débridage n’a pas servi ce lien"}
        return result

    def _debrid_unlock(self, artifact) -> dict | None:
        """None when no key is saved or the choice is not a hoster page (no call made)."""
        client=self._debrid
        if client is None or not isinstance(artifact,dict) or artifact.get("requires_resolution") is not True:
            return None
        contract=(artifact.get("resolution_contract")
                  if isinstance(artifact.get("resolution_contract"),dict) else {})
        resolver=_string(artifact.get("resolver_type") or contract.get("resolver_type"),40).lower()
        page_url=_string(artifact.get("url"),2000)
        parsed=urlsplit(page_url)
        if (parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password
                or not (resolver in self.DEBRID_RESOLVERS or _string(contract.get("mode"),40).lower()=="hoster")):
            return None
        from . import debrid
        try:
            found=client.unlock(page_url)
        except debrid.DebridError as exc:
            return {"download_ready":False,"reason":_string(str(exc),200)}
        except Exception:   # the usual path must never suffer from the shortcut
            return {"download_ready":False,"reason":"Le service de débridage n’a pas servi ce lien"}
        source=_string(contract.get("source") or artifact.get("source_id") or artifact.get("source"),80).lower()
        return {"download_ready":True,"interactive_required":False,"retryable":False,"code":"ready","reason":"",
                "client_resolution_required":False,"client_resolution_supported":True,
                "provider_resolution_failure":{},"provider_diagnostic":{},
                "resolution_intent":hashlib.sha256(f"{source}\0debrid\0{page_url}".encode()).hexdigest(),
                "resolved_by":"debrid","url":found["url"],"filename":found["filename"],
                "allowed_hosts":[found["host"]],"debrid_size":found.get("size",0)}

    def _resolve_artifact_usual(self, artifact: dict) -> dict:
        """Resolve one explicit file choice without downloading its payload.

        GameSourceHub's qualified contract comes first (decision of 16/11: trust it). ROMDeck's
        own resolvers (hosters.py) serve the hoster pages GameSourceHub publishes without resolving
        them, and VikingFile as a fallback when GameSourceHub's attempt fails (0.1.361 resolves it).
        """
        if not isinstance(artifact,dict):
            return self._resolve_artifact_provider(artifact)
        contract=(artifact.get("resolution_contract")
                  if isinstance(artifact.get("resolution_contract"),dict) else {})
        resolver=_string(artifact.get("resolver_type") or contract.get("resolver_type"),40).lower()
        artifact_url=_string(artifact.get("url"),2000)
        selected_url=_string(contract.get("url") or artifact_url,2000)
        source=_string(contract.get("source") or artifact.get("source_id") or artifact.get("source"),80).lower()
        host=_string(artifact.get("host"),253).lower().removeprefix("www.")
        provider_contract=_string(contract.get("mode"),40).lower()=="hoster"
        if (artifact.get("requires_resolution") is True and resolver in ("1fichier","filekeeper")
                and selected_url==artifact_url and not provider_contract
                and host=={"1fichier":"1fichier.com","filekeeper":"filekeeper.net"}[resolver]
                and hosters.deferred_name(artifact_url)==resolver):
            # 21/11/2026: hosters that make every visitor wait then post their form. The preview
            # reads the page once; the wait and the form happen in the download job.
            return self._resolve_on_client(artifact_url,source or resolver,deferred=True)
        viking=(artifact.get("requires_resolution") is True and resolver=="vikingfile"
                and selected_url==artifact_url and host=="vikingfile.com"
                and hosters.is_vikingfile(artifact_url))
        if viking and not provider_contract:
            return self._resolve_on_client(artifact_url,source or "vikingfile")
        try:
            result=self._resolve_artifact_provider(artifact)
        except (ValueError,OSError):
            if viking: return self._resolve_on_client(artifact_url,source or "vikingfile")
            raise
        if viking and not result.get("download_ready") and not result.get("interactive_required"):
            fallback=self._resolve_on_client(artifact_url,source or "vikingfile")
            if fallback.get("download_ready"): return fallback
        return result

    def _resolve_artifact_provider(self, artifact: dict) -> dict:
        """Resolve one explicit choice through GameSourceHub's contract (ROMSFUN or hoster)."""
        if not isinstance(artifact,dict) or artifact.get("requires_resolution") is not True:
            raise ValueError("Artifact does not require resolution")
        contract=(artifact.get("resolution_contract")
                  if isinstance(artifact.get("resolution_contract"),dict) else {})
        resolver=_string(artifact.get("resolver_type") or contract.get("resolver_type"),40).lower()
        source=_string(contract.get("source") or artifact.get("source_id")
                       or artifact.get("source"),80).lower()
        mode=_string(contract.get("mode") or resolver,40).lower()
        artifact_url=_string(artifact.get("url"),2000)
        selected_url=_string(contract.get("url") or artifact_url,2000)
        endpoint=_string(contract.get("endpoint") or "/api/download-resolver/resolve",300)
        parsed=urlsplit(selected_url)
        hoster=_string(contract.get("mode"),40).lower()=="hoster"
        if hoster:
            # GameSourceHub 0.1.342: a share page of a hoster it
            # resolves itself (Pixeldrain, GoFile, MultiUp, MediaFire, Rootz) carries a
            # qualified contract. ROMDeck posts exactly that request and still validates
            # the file it obtains.
            route=(artifact.get("acquisitionRoute")
                   if isinstance(artifact.get("acquisitionRoute"),dict) else {})
            request=contract.get("request") if isinstance(contract.get("request"),dict) else {}
            host=_string(contract.get("host"),253).lower()
            hostname=(parsed.hostname or "").lower()
            if (route.get("route") not in (None,"qualified_resolution")
                    or int(contract.get("contractVersion") or 0)<1
                    or _string(contract.get("method") or "POST",8).upper()!="POST"
                    or endpoint!="/api/download-resolver/resolve"
                    or not {"url","mode"}<=set(request)<={"url","mode","source"}
                    or request.get("mode")!="hoster"
                    # 0.1.345 also forwards the artifact's source name.
                    or ("source" in request and (not isinstance(request.get("source"),str)
                        or len(request["source"])>80
                        or request["source"]!=_string(artifact.get("source"),80)))
                    or request.get("url")!=artifact_url or selected_url!=artifact_url
                    or parsed.scheme!="https" or not hostname or parsed.username or parsed.password
                    or not host or not (hostname==host or hostname.endswith("."+host))):
                raise ValueError("Invalid hoster resolution contract")
            mode="hoster";source=source or "hoster"
        elif (resolver!="romsfun" or source!="rom-romsfun" or mode!="romsfun"
                or endpoint!="/api/download-resolver/resolve"
                or selected_url!=artifact_url or parsed.scheme!="https"
                or not parsed.hostname or parsed.username or parsed.password
                or not (parsed.hostname.lower()=="romsfun.com"
                        or parsed.hostname.lower().endswith(".romsfun.com"))):
            raise ValueError("Invalid ROMSFUN resolution contract")
        capabilities=self._request("/api/download-resolver/capabilities")
        resolvers=capabilities.get("resolvers") if isinstance(capabilities.get("resolvers"),list) else []
        advertised=next((item for item in resolvers if isinstance(item,dict)
          and item.get("id")==("hoster" if hoster else "romsfun")),None)
        if (capabilities.get("schema")!="gamesourcehub-download-resolution-v1"
                or int(capabilities.get("contract_version") or 0)<2
                or capabilities.get("endpoint")!="/api/download-resolver/resolve"
                or not isinstance(advertised,dict)
                or (not hoster and source not in advertised.get("sources",[]))):
            raise ValueError("GameSourceHub does not advertise the "+("hoster" if hoster else "ROMSFUN")+" resolver")
        response=self._post(endpoint,{key:request[key] for key in ("url","mode","source") if key in request}
                            if hoster else {"source":source,"mode":mode,"url":selected_url})
        code=_string(response.get("code") or response.get("status"),80).lower()
        interactive=(response.get("interactive_required") is True
                     or response.get("requiresInteraction") is True
                     or code in ("browser_required","interactive_required"))
        client_resolution=(response.get("clientResolution")
                           if isinstance(response.get("clientResolution"),dict) else {})
        client_resolution_valid=(client_resolution.get("allowed") is True
          and client_resolution.get("capabilityOwner")=="client"
          and _string(client_resolution.get("originalUrl"),2000)==selected_url
          and client_resolution.get("providerReady") is False
          and client_resolution.get("payloadVerified") is False
          and client_resolution.get("networkValidationRequired") is True
          and client_resolution.get("clientCapabilityMustBeChecked") is True)
        client_resolution_required=(not interactive and code=="client_resolution_required"
                                    and client_resolution_valid)
        provider_failure=(response.get("providerResolutionFailure")
                          if isinstance(response.get("providerResolutionFailure"),dict) else {})
        failure_scope=_string(provider_failure.get("scope"),40)
        failure_code=_string(provider_failure.get("code"),80)
        if failure_scope!="provider_attempt":failure_scope="";failure_code=""
        ready=response.get("download_ready") is True
        raw_targets=response.get("targets") if isinstance(response.get("targets"),list) else []
        hoster_request=(response.get(_string(contract.get("requestField"),40) or "download_request")
                        if hoster else None)
        if isinstance(hoster_request,dict) and _string(hoster_request.get("url"),2000):
            # The hoster contract names its request field: Pixeldrain also lists the share
            # page as a second target (0.1.344), the request is the file itself.
            raw_targets=[hoster_request]
        if not raw_targets:
            request=response.get("download_request") if isinstance(response.get("download_request"),dict) else {}
            final_url=_string(response.get("final_url") or response.get("finalUrl")
                              or request.get("url"),2000)
            if final_url: raw_targets=[{**request,"url":final_url,
              "filename":response.get("filename") or request.get("filename")}]
        targets=[]
        for raw in raw_targets[:4]:
            if not isinstance(raw,dict): continue
            # 0.1.345: a share page kept beside the file is marked as a non-downloadable fallback.
            if raw.get("downloadable") is False or raw.get("targetRole")=="fallback_page": continue
            url=_string(raw.get("url") or raw.get("final_url"),2000)
            parsed_target=urlsplit(url)
            if (parsed_target.scheme!="https" or not parsed_target.hostname
                    or parsed_target.username or parsed_target.password):
                continue
            headers=raw.get("headers") if isinstance(raw.get("headers"),dict) else {}
            cookies=raw.get("cookies") if isinstance(raw.get("cookies"),(dict,list)) else {}
            # A browser User-Agent and a Referer are not private (Pixeldrain, 0.1.342);
            # cookies or any other header would carry a session ROMDeck does not replay.
            private=bool(cookies) or any(str(name).lower() not in ("user-agent","referer")
                                         for name in headers)
            targets.append({"url":url,"filename":Path(_string(raw.get("filename"),240)
              or parsed_target.path).name,"host":parsed_target.hostname.lower(),
              "requires_private_request":private})
        if interactive: ready=False
        if client_resolution_required: ready=False
        if ready and len(targets)!=1: ready=False;code=code or "resolved_target_count_invalid"
        target=targets[0] if ready else {}
        if target.get("requires_private_request"):
            ready=False;code="resolved_request_headers_unsupported";target={}
        reason=_string(response.get("reason") or response.get("message"),300)
        if client_resolution_required and not reason:
            reason="Résolution côté client requise mais non prise en charge par ROMDeck"
        return {"download_ready":ready,"interactive_required":interactive,
                "code":code or ("ready" if ready else "not_ready"),
                "reason":reason,
                "retryable":response.get("retryable") is True,
                "url":target.get("url", ""),"filename":target.get("filename", ""),
                "allowed_hosts":[target["host"]] if target.get("host") else [],
                "client_resolution_required":client_resolution_required,
                "client_resolution_supported":False,
                "provider_resolution_failure":{"code":failure_code,"scope":failure_scope}
                  if failure_code else {},
                "provider_diagnostic":public_diagnostic(response.get("_gsh_diagnostic")),
                "resolution_intent":hashlib.sha256(
                  f"{source}\0{mode}\0{selected_url}".encode()).hexdigest()}

    def _resolve_on_client(self, page_url: str, source: str, deferred: bool = False) -> dict:
        """A hoster page ROMDeck resolves itself (hosters.py), in resolve_artifact()'s shape."""
        intent=hashlib.sha256(f"{source}\0client-hoster\0{page_url}".encode()).hexdigest()
        base={"interactive_required":False,"retryable":False,"client_resolution_required":False,
              "client_resolution_supported":True,"provider_resolution_failure":{},
              "provider_diagnostic":{},"resolution_intent":intent,"resolved_by":"romdeck"}
        try:
            if deferred:
                found=hosters.inspect_deferred(page_url,self._hoster_session)
                return {**base,"download_ready":True,"code":"ready","reason":"","url":page_url,
                        "filename":found["filename"],"allowed_hosts":[found["host"]],
                        "deferred_hoster":found["hoster"],"hoster_wait":found["wait"]}
            target=hosters.resolve(page_url,self._hoster_fetch)
        except hosters.HosterError as exc:
            return {**base,"download_ready":False,"interactive_required":exc.kind=="human_step",
                    "retryable":exc.kind in ("quota","unavailable"),"code":"client_"+exc.kind,
                    "reason":_string(str(exc),300),"retry_after":exc.retry_after,
                    "url":"","filename":"","allowed_hosts":[]}
        except OSError as exc:
            return {**base,"download_ready":False,"retryable":True,"code":"client_unavailable",
                    "reason":"Hébergeur injoignable : "+_string(type(exc).__name__,60),
                    "url":"","filename":"","allowed_hosts":[]}
        if not target:
            return {**base,"download_ready":False,"code":"client_unsupported",
                    "reason":"Hébergeur non pris en charge par ROMDeck","url":"","filename":"","allowed_hosts":[]}
        return {**base,"download_ready":True,"code":"ready","reason":"",
                "url":target["url"],"filename":target["filename"],"allowed_hosts":[target["host"]],
                "expires_at":target.get("expires_at",0)}

    @staticmethod
    def _write_cache(body_path: Path, meta_path: Path, raw: bytes, etag: str):
        """One temporary name per writer: two requests for the same address shared « <key>.tmp » and one of
        them failed with FileNotFoundError, then read as a network failure (robustness review, 24/12/2026)."""
        token = secrets.token_hex(8)
        written = []
        try:
            for path, data in ((body_path, raw), (meta_path, json.dumps({"etag": etag[:300]}).encode())):
                tmp = path.with_name(f"{path.name}.{token}.tmp")
                fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
                written.append((tmp, path))
                with os.fdopen(fd, "wb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
            for tmp, path in written:
                os.replace(tmp, path)
        except BaseException:
            for tmp, _path in written:
                try: tmp.unlink()
                except OSError: pass
            raise

    def use_bootstrap(self, payload: dict):
        """Browse with a bootstrap already fetched (shared by the Store screens)."""
        if isinstance(payload,dict) and payload.get("schema")==SCHEMA:
            self._operation_bootstrap=payload

    def bootstrap(self, fresh=False):
        if not fresh and self._operation_bootstrap is not None:
            return self._operation_bootstrap
        payload = self._request(self.bootstrap_path,force_refresh=bool(fresh))
        if payload.get("schema") != SCHEMA or payload.get("domain") != "rom":
            raise ValueError("The configured server is not a compatible ROM Discovery store")
        if payload.get("requiresFullCatalogFetch") is not False:
            raise ValueError("GameSourceHub ROM Discovery contract is incomplete")
        if not payload.get("offline_cached"):
            self._operation_bootstrap = payload
            self._asset_pages = {}
        return payload

    def _download_bootstrap(self):
        """Wait once for the local download indexes announced by bootstrap."""
        payload=self.bootstrap()
        preparation=payload.get("downloadIndexPreparation")
        if not isinstance(preparation,dict) or preparation.get("ready") is True:
            return payload
        retry_after=preparation.get("retryAfterSeconds")
        try:delay=max(0,min(2,float(retry_after)))
        except (TypeError,ValueError):delay=.25
        if delay:time.sleep(delay)
        payload=self._request(self.bootstrap_path,allow_cache=False)
        preparation=payload.get("downloadIndexPreparation")
        if isinstance(preparation,dict) and preparation.get("ready") is not True:
            raise ProviderTemporaryError("index_preparing",True,
                                         payload.get("_gsh_diagnostic"))
        return payload

    @staticmethod
    def _system_asset_catalog_contract(bootstrap: dict) -> dict:
        """Normalize effective, accepted and legacy-empty system asset filters."""
        def values(name):
            raw=bootstrap.get(name)
            if not isinstance(raw,list):return []
            result=[]
            for item in raw:
                value=_string(item.get("id") if isinstance(item,dict) else item,32)
                if value in SYSTEM_ASSET_TYPES and value not in result:result.append(value)
            return result
        effective=values("systemAssetContentTypes")
        accepted=values("systemAssetAcceptedContentTypeFilters")
        legacy=values("systemAssetLegacyEmptyContentTypeFilters")
        if not effective:
            certified={_string(item,32) for item in bootstrap.get(
              "providerCertifiedContentTypes",[]) if isinstance(item,str)}
            effective=[value for value in SYSTEM_ASSET_TYPE_ORDER if value in certified]
        if not effective:effective=values("contentTypes")
        if not accepted:accepted=list(effective)
        legacy=[value for value in legacy if value in accepted and value not in effective]
        return {"effective":effective,"accepted":accepted,"legacy_empty":legacy}

    @staticmethod
    def _system_asset_delivery(payload: dict) -> dict:
        """Project metadata-vs-external-delivery semantics without payload data."""
        raw=payload.get("systemAssetDelivery")
        if int(payload.get("systemAssetDeliveryContractVersion") or 0)!=1 or not isinstance(raw,dict):
            return {}
        return {"contract_version":1,
          "provides_binary_files_meaning":_string(raw.get("providesBinaryFilesMeaning"),120),
          "provides_binary_files_false_allows_external_acquisition":(
            raw.get("providesBinaryFilesFalseDoesNotDisableExternalAcquisition") is True),
          "external_acquisition_requires_selected_preflight":(
            raw.get("externalAcquisitionRequiresSelectedPreflight") is True),
          "external_acquisition_action":_string(raw.get("externalAcquisitionAction"),100),
          "permission_separate_from_payload_and_runtime_verification":(
            raw.get("permissionIsNotPayloadOrRuntimeVerification") is True),
          "local_validation_required":raw.get("localValidationRequired") is True,
          "starts_downloads":raw.get("startsDownloads") is True}

    def games(self, query="", platform="", region="", language="", sort="title",
              available_only=False, limit=24, offset=0, source="", genre="", catalog_revision="",
              has_candidates=False, bootstrap: dict | None = None):
        canonical=canonical_system_id(platform)
        # Visual pass 21/11/2026: « All consoles » showed nothing for a title search, while
        # GameSourceHub searches its whole catalogue. Without a console, a title of at least
        # two characters searches everywhere; cards of unsupported consoles are left out.
        # Owner, test console 25/11/2026 (« je vois pas les jeux là »): « Toutes consoles » with no title now lists the whole
        # catalogue by title too; only a single character still asks for a console or a longer title.
        typed=len(" ".join(str(query or "").split()))
        everywhere=not platform and (typed==0 or typed>=GLOBAL_SEARCH_MIN)
        if not everywhere and (not canonical or canonical in STORE_EXCLUDED_SYSTEMS):
            raise ValueError("Select a supported console before browsing the ROM store")
        bootstrap = bootstrap if isinstance(bootstrap,dict) else self.bootstrap()
        advertised_filters={_string(value,40) for value in bootstrap.get("filters",[]) if isinstance(value,str)}
        for name,value in (("platform",platform),("region",region),("language",language),
                           ("source",source),("genre",genre),
                           ("available_only",available_only is True),
                           ("has_candidates",has_candidates is True)):
            if value and name not in advertised_filters:
                raise ValueError(f"GameSourceHub does not advertise the {name} filter")
        advertised_sorts={_string(value,40) for value in bootstrap.get("sorts",[]) if isinstance(value,str)}
        if sort not in ("title", "title_desc", "variants"):
            sort="title"
        if sort != "title" and sort not in advertised_sorts:
            # Console review, 12/12/2026, point 13: « variants » is Discover's default now; a server that does not offer
            # it lists by title rather than refusing the page.
            sort="title"
        limit = max(1, min(int(limit), min(int(bootstrap.get("maxPageSize") or 60), 60)))
        offset = max(0, min(int(offset), 200_000))
        revision_parameter=""
        if (int(bootstrap.get("snapshotContextVersion") or 0)==1
                and bootstrap.get("snapshotContextParameter")=="catalog_revision"):
            revision_parameter=_string(catalog_revision or bootstrap.get("catalogRevision"),120)
            if revision_parameter and not re.fullmatch(r"[A-Za-z0-9._:-]{1,120}",revision_parameter):
                raise ValueError("Invalid GameSourceHub catalog revision")
        path = _string(bootstrap.get("gamesPath"), 300) or "/api/rom-discovery/games"
        try: query_max=max(1,min(500,int(bootstrap.get("queryMaxLength") or STORE_QUERY_MAX)))
        except (TypeError,ValueError): query_max=STORE_QUERY_MAX
        params={"q": " ".join(str(query or "").split())[:query_max], "platform": provider_platform_id(platform)[:96],
                                       "region": region[:64], "language": language[:32],
                                       "source": source[:160], "genre": genre[:160],
                                       "sort": sort if sort in ("title", "title_desc", "variants") else "title",
                                       "available_only": "true" if available_only is True else "false",
                                       "content_type": "game", "limit": limit, "offset": offset}
        # GameSourceHub 0.1.342: « acquirable_only » keeps the games with at least one
        # direct or qualified-resolution artifact; « has_candidates » also counts hoster
        # pages ROMDeck cannot fetch (1 260 Switch games, none acquirable).
        acquirable="acquirable_only" in advertised_filters
        if "has_candidates" in advertised_filters:
            params["has_candidates"]="true" if has_candidates is True and not acquirable else "false"
        if acquirable:
            params["acquirable_only"]="true" if has_candidates is True else "false"
        if revision_parameter:
            params["catalog_revision"]=revision_parameter
        flag=FLAGGED_CONSOLES.get(canonical,('',''))[1]
        if flag:
            if "flag" not in advertised_filters:
                raise ValueError("GameSourceHub does not advertise the flag filter")
            params["flag"]=flag
        payload = self._request(path, params)
        self._validate_page(payload)
        echoed=payload.get("filters") if isinstance(payload.get("filters"),dict) else {}
        if flag and echoed.get("flag")!=flag:
            raise ValueError("GameSourceHub did not apply the requested ROM filters")
        expected=[("platform",provider_platform_id(platform) or None),("region",region or None),("language",language or None),
                  ("source",source or None),("genre",genre or None),
                  ("available_only",available_only is True)]
        if "has_candidates" in advertised_filters:
            expected.append(("has_candidates",has_candidates is True and not acquirable))
        if acquirable:
            expected.append(("acquirable_only",has_candidates is True))
        if any(echoed.get(name) != value for name,value in expected):
            raise ValueError("GameSourceHub did not apply the requested ROM filters")
        if payload.get("sort") != sort:
            raise ValueError("GameSourceHub did not apply the requested ROM sort")
        if revision_parameter and payload.get("catalogRevision")!=revision_parameter:
            raise SnapshotMismatchError("GameSourceHub returned another ROM snapshot")
        if everywhere:
            cards=[]
            for item in payload.get("items", []):
                try: card=self._card(item)
                except ValueError: continue
                cards.append({**card,"system":canonical_system_id(card["system"])})
            return {**payload, "items": cards, "searched_everywhere": True}
        cards=[self._card(item) for item in payload.get("items", [])]
        if flag:
            # The cards carry the console that was browsed: acquisitions land in its folder.
            cards=[{**card,"system":canonical} for card in cards]
        return {**payload, "items": cards}

    def system_assets(self, platform="", content_type="bios", limit=24, offset=0, emulator=""):
        """Browse classified system assets without making them installable."""
        if content_type not in SYSTEM_ASSET_TYPES:
            raise ValueError("Unsupported system asset type")
        emulator=emulator if isinstance(emulator,str) and re.fullmatch(r"[a-z0-9:._-]{1,96}",emulator or "") else ""
        key=(platform,content_type,int(limit),int(offset),emulator)
        cached=self._asset_pages.get(key)
        if cached is not None: return cached
        page=self._system_assets_page(platform,content_type,limit,offset,emulator)
        if not page.get("offline_cached") and len(self._asset_pages)<256: self._asset_pages[key]=page
        return page

    def _system_assets_page(self, platform="", content_type="bios", limit=24, offset=0, emulator=""):
        bootstrap=self.bootstrap()
        catalog_contract=self._system_asset_catalog_contract(bootstrap)
        if catalog_contract["accepted"] and content_type not in catalog_contract["accepted"]:
            raise ValueError("GameSourceHub does not advertise this system asset type")
        requirement_path=_string(bootstrap.get("systemAssetRequirementsPath"),300)
        if requirement_path and int(bootstrap.get("systemAssetContractVersion") or 0)==1:
            params={"platform":provider_platform_id(platform)[:96],"content_type":content_type,
                    "limit":max(1,min(int(limit),60)),"offset":max(0,min(int(offset),200_000))}
            # GSH 0.1.306: narrow to one emulator context (PS2: 191 mixed references).
            if emulator: params["emulator"]=emulator
            payload=self._request(requirement_path,params)
            if (payload.get("schema")!=SYSTEM_ASSET_SCHEMA or payload.get("domain")!="rom-system"
                    or not isinstance(payload.get("items"),list)):
                raise ValueError("Invalid GameSourceHub system asset contract")
            delivery=self._system_asset_delivery(payload) or self._system_asset_delivery(bootstrap)
            return {**payload,"items":[self._system_requirement(item,payload) for item in payload["items"]],
                    "system_asset_content_types":catalog_contract["effective"],
                    "system_asset_accepted_content_type_filters":catalog_contract["accepted"],
                    "system_asset_legacy_empty_content_type_filters":catalog_contract["legacy_empty"],
                    "system_asset_delivery":delivery}
        path=_string(bootstrap.get("gamesPath"),300) or "/api/rom-discovery/games"
        payload=self._request(path,{"platform":provider_platform_id(platform)[:96],"content_type":content_type,
                                   "limit":max(1,min(int(limit),60)),"offset":max(0,min(int(offset),200_000))})
        self._validate_page(payload)
        return {**payload,"items":[self._system_asset(item,content_type) for item in payload.get("items",[])]}

    def core_components(self, system="", architecture="x86_64", limit=60, offset=0):
        """Browse the bounded, separately certified Libretro component catalog."""
        bootstrap=self.bootstrap()
        path=_string(bootstrap.get("libretroCoreComponentsPath"),300)
        if int(bootstrap.get("libretroCoreComponentContractVersion") or 0)!=1 or not path:
            raise ValueError("GameSourceHub does not expose the Libretro core contract")
        params={"architecture":_string(architecture,32),"limit":max(1,min(int(limit),60)),
                "offset":max(0,min(int(offset),200_000))}
        if system:
            canonical=canonical_system_id(system)
            params["system"]=CORE_PROVIDER_SYSTEM_ALIASES.get(canonical,canonical or _string(system,96))
        payload=self._request(path,params)
        if (payload.get("schema")!=CORE_COMPONENT_SCHEMA
                or int(payload.get("contractVersion") or 0)!=1
                or payload.get("startsDownload") is not False
                or payload.get("startsInstallation") is not False
                or not isinstance(payload.get("items"),list)):
            raise ValueError("Invalid GameSourceHub Libretro component catalog")
        items=[]
        for raw in payload["items"][:60]:
            if not isinstance(raw,dict): continue
            identity=_string(raw.get("id"),240);core_id=_string(raw.get("coreId"),80)
            filename=_string(raw.get("filename"),160);systems=[]
            for value in _strings(raw.get("systems"),32,96):
                canonical=canonical_system_id(value)
                if canonical and canonical not in systems: systems.append(canonical)
            preflight=_string(raw.get("preflightPath"),400)
            if (not identity.startswith("core:") or not re.fullmatch(r"[a-z0-9_+-]{1,80}",core_id)
                    or filename!=core_id+"_libretro.so" or not systems
                    or not preflight.startswith("/api/rom-store-downloads/core-components/")):
                continue
            items.append({"id":identity,"core_id":core_id,"filename":filename,"systems":systems,
              "name":_string(raw.get("name") or core_id,200),"version":_string(raw.get("version"),80),
              "license":_string(raw.get("license"),120),"architecture":_string(raw.get("architecture"),32),
              "abi":_string(raw.get("abi"),32),"archive_size":int(raw.get("archiveSizeBytes") or 0),
              "payload_verified":raw.get("payloadVerified") is True,
              "elf_verified":raw.get("elfStructureVerified") is True,
              "runtime_verified":raw.get("runtimeCompatibilityVerified") is True,
              "preflight_path":preflight})
        return {"schema":CORE_COMPONENT_SCHEMA,"revision":_string(payload.get("componentCatalogRevision"),120),
                "items":items,"total":int(payload.get("total") or len(items)),
                "next_offset":payload.get("nextOffset")}

    def core_component_preflight(self, component_id: str, system: str, architecture: str,
                                 abi="glibc", packaging="flatpak"):
        """Resolve one core from the current catalog and request a fresh non-downloading plan."""
        if (not isinstance(component_id,str) or not component_id.startswith("core:")
                or len(component_id)>240 or not system or len(system)>96):
            raise ValueError("Invalid Libretro component identity")
        found=None;offset=0
        for _ in range(8):
            page=self.core_components(system,architecture,60,offset)
            found=next((item for item in page["items"] if item["id"]==component_id),None)
            if found or page.get("next_offset") is None: break
            offset=max(offset+1,int(page["next_offset"]));
        if not found or system not in found["systems"]:
            raise ValueError("Libretro component is absent from the current catalog")
        provider_system=CORE_PROVIDER_SYSTEM_ALIASES.get(canonical_system_id(system),_string(system,96))
        payload=self._request(found["preflight_path"],{"architecture":_string(architecture,32),
          "abi":_string(abi,32),"packaging":_string(packaging,40),"system":provider_system},
          allow_cache=False)
        if (payload.get("schema")!=CORE_PREFLIGHT_SCHEMA or int(payload.get("contractVersion") or 0)!=1
                or payload.get("id")!=component_id or payload.get("coreId")!=found["core_id"]
                or payload.get("startsDownload") is not False or payload.get("startsInstallation") is not False):
            raise ValueError("Invalid GameSourceHub Libretro core preflight")
        return payload

    def system_asset_by_id(self, requirement_id: str):
        """GSH 0.1.307 direct lookup. Returns the projected item, False when the provider
        says it is absent from this revision (404), or None when the lookup is unavailable
        (older provider) so callers can fall back to walking the pages."""
        if (not isinstance(requirement_id,str) or not re.fullmatch(r"sys:[A-Za-z0-9_-]{1,200}",requirement_id)):
            raise ValueError("Invalid system asset requirement identity")
        key=("id",requirement_id)
        if key in self._asset_pages: return self._asset_pages[key]
        bootstrap=self.bootstrap()
        base=_string(bootstrap.get("systemAssetRequirementsPath"),300)
        if not base or int(bootstrap.get("systemAssetContractVersion") or 0)!=1: return None
        try:
            payload=self._request(base.rstrip("/")+"/"+quote(requirement_id,safe=":"),allow_cache=False)
        except ProviderHTTPError as error:
            if error.status==404:
                self._asset_pages[key]=False;return False
            return None
        except Exception:
            return None
        item=payload.get("item") if isinstance(payload,dict) else None
        if (payload.get("schema")!=SYSTEM_ASSET_SCHEMA or not isinstance(item,dict)
                or item.get("id")!=requirement_id):
            return None
        found={**self._system_requirement(item,payload),"catalog_revision":_string(
            payload.get("systemCatalogRevision") or payload.get("catalogRevision"),120)}
        self._asset_pages[key]=found
        return found

    def system_asset_requirement(self, requirement_id: str, platform: str, content_type: str):
        """Resolve one requirement from the paginated contract; never trust a UI copy."""
        if (not isinstance(requirement_id,str) or not requirement_id.startswith("sys:")
                or len(requirement_id)>240 or not isinstance(platform,str) or not platform
                or len(platform)>96 or content_type not in SYSTEM_ASSET_TYPES):
            raise ValueError("Invalid system asset requirement identity")
        direct=self.system_asset_by_id(requirement_id)
        if direct is False:
            raise ValueError("System asset requirement is absent from the current catalog revision")
        if direct: return direct
        offset=0
        for _ in range(40):
            page=self.system_assets(platform,content_type,60,offset)
            found=next((item for item in page.get("items",[]) if item.get("id")==requirement_id),None)
            if found is not None:
                return {**found,"catalog_revision":_string(
                    page.get("systemCatalogRevision") or page.get("catalogRevision"),120)}
            next_offset=page.get("nextOffset")
            if next_offset is None: break
            next_offset=max(offset+1,int(next_offset))
            if next_offset>200_000: break
            offset=next_offset
        raise ValueError("System asset requirement is absent from the current catalog revision")

    def _facets_cache_path(self, revision: str, platform: str = "") -> Path:
        key=hashlib.sha256(f"{self.origin}|{self.path_prefix}|{revision}|{platform}".encode()).hexdigest()[:32]
        return self.cache_dir/f"facets-{key}.json"

    def _cached_facets(self, revision: str, platform: str = ""):
        """Projected facets of this exact catalog revision, if saved recently."""
        if not revision or not re.fullmatch(r"[A-Za-z0-9._:-]{1,120}",revision): return None
        path=self._facets_cache_path(revision,platform)
        try:
            if path.stat().st_size>MAX_JSON_BYTES: return None
            saved=json.loads(path.read_text(encoding="utf-8"))
        except (OSError,ValueError): return None
        if (not isinstance(saved,dict) or saved.get("revision")!=revision
                or not isinstance(saved.get("facets"),dict)): return None
        try: age=time.time()-float(saved.get("savedAt"))
        except (TypeError,ValueError): return None
        if not 0<=age<=FACETS_CACHE_SECONDS: return None
        return {**saved["facets"],"facetsCached":True}

    def _save_facets(self, revision: str, facets: dict, platform: str = ""):
        if not revision or facets.get("offline_cached") or not facets.get("items"): return
        if not re.fullmatch(r"[A-Za-z0-9._:-]{1,120}",revision): return
        clean={key:value for key,value in facets.items() if not key.startswith("_")}
        raw=json.dumps({"revision":revision,"savedAt":time.time(),"facets":clean}).encode()
        if len(raw)>MAX_JSON_BYTES: return
        path=self._facets_cache_path(revision,platform);tmp=path.with_suffix(".tmp")
        try:
            fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
            with os.fdopen(fd,"wb") as stream: stream.write(raw)
            os.replace(tmp,path)
        except OSError:
            try: tmp.unlink()
            except OSError: pass

    def facets(self, bootstrap: dict | None = None, platform: str = ""):
        """Store facets; with a console and GSH >= 0.1.314, regions/languages/sources/genres
        are those of that console only (facetCountScope: platform)."""
        bootstrap = bootstrap if isinstance(bootstrap,dict) else self.bootstrap()
        canonical=canonical_system_id(platform) if platform else ""
        if canonical and bootstrap.get("facetsPlatformScoped") is not True: canonical=""
        revision=_string(bootstrap.get("catalogRevision"),120)
        if not bootstrap.get("offline_cached"):
            cached=self._cached_facets(revision,canonical)
            if cached is not None: return _registry_console_labels(cached)
        result=self._fetch_facets(bootstrap,canonical)
        if not bootstrap.get("offline_cached"): self._save_facets(revision,result,canonical)
        return _registry_console_labels(result)

    def _fetch_facets(self, bootstrap: dict, platform: str = ""):
        params={"content_type": "game"}
        if platform:
            params[_string(bootstrap.get("facetsPlatformParameter"),40) or "platform"]=provider_platform_id(platform)
        payload = self._request(_string(bootstrap.get("facetsPath"), 300) or "/api/rom-discovery/facets", params)
        self._validate_page(payload, items_required=False)
        maximum=max(1,min(int(bootstrap.get("facetMaxValues") or 200),200))
        advertised={_string(value,40) for value in bootstrap.get("filters",[]) if isinstance(value,str)}
        def project(values):
            result=[]
            for raw in (values if isinstance(values,list) else [])[:maximum]:
                if not isinstance(raw,dict): continue
                identity=_string(raw.get("id"),160).strip();label=_string(raw.get("label"),200).strip()
                try: count=int(raw.get("count") or 0)
                except (TypeError,ValueError): continue
                if identity and label and 0<=count<=10_000_000:
                    result.append({"id":identity,"label":label,"count":count})
            return result
        items=[]
        for item in payload.get("items",[]):
            if not isinstance(item,dict): continue
            canonical=canonical_system_id(item.get("id"))
            if not canonical or canonical in STORE_EXCLUDED_SYSTEMS: continue
            projected=project([item])
            if projected: items.extend(projected)
        # The console list stays global when a console is chosen (only regions, languages,
        # sources and genres are scoped): test machine 19/11/2026, the « Amiga 1200 » chip vanished from
        # Discover as soon as any console was selected.
        if "flag" in advertised:
            items=self._flagged_console_facets(bootstrap,items)
        return {**payload,"items":items,"total":len(items),
                "regions":project(payload.get("regions")),
                "languages":project(payload.get("languages")),
                "sources":project(payload.get("sources")) if "source" in advertised else [],
                "genres":project(payload.get("genres")) if "genre" in advertised else [],
                "scope":"romdeck-supported-consoles",
                "facetPlatform":platform,
                "facetCountScope":_string(payload.get("facetCountScope"),40)}

    def _flagged_console_facets(self, bootstrap: dict, items: list) -> list:
        """Amiga 1200 next to Amiga, counted by one `flag=aga` page (cached with the facets)."""
        result=[]
        for item in items:
            result.append(item)
            for console,(parent,flag) in FLAGGED_CONSOLES.items():
                if canonical_system_id(item.get("id"))!=parent: continue
                try:
                    page=self._request(_string(bootstrap.get("gamesPath"),300) or "/api/rom-discovery/games",
                                       {"q":"","platform":provider_platform_id(parent),"flag":flag,
                                        "content_type":"game","limit":1,"offset":0})
                    total=int(page.get("total") or 0)
                    if (page.get("filters") or {}).get("flag")!=flag: continue
                except Exception:
                    continue
                if 0<total<=10_000_000: result.append({"id":console,"label":console,"count":total})
        return result

    def detail(self, game_id: str, lang: str = ""):
        """``lang`` (« fr », « en », the player's language): GameSourceHub 0.1.393 adds the description in that language
        when it has one (``localizedDescription``, Wikipedia's introduction of the game); without it, the catalogue's
        own description, as before."""
        if not game_id or len(game_id) > 240:
            raise ValueError("Invalid game identity")
        from urllib.parse import quote
        lang = lang if lang in DESCRIPTION_LANGUAGES else ""
        payload = self._request("/api/rom-discovery/games/" + quote(game_id, safe=""),
                                {"content_type": "game", **({"lang": lang} if lang else {})})
        if payload.get("schema") != SCHEMA or not isinstance(payload.get("card"), dict):
            raise ValueError("Invalid GameSourceHub game detail")
        result = dict(payload)
        result["card"] = self._card(payload["card"])
        result["metadata"] = self._game_metadata(payload, payload["card"], lang=lang)
        result["description"] = result["metadata"].get("description") or None
        releases = payload.get("releases") if isinstance(payload.get("releases"), dict) else {}
        result["releases"] = {**releases, "items": [self._release(x) for x in releases.get("items", []) if isinstance(x, dict)]}
        return result

    def releases(self, game_id: str, limit=24, offset=0):
        from urllib.parse import quote
        payload = self._request("/api/rom-discovery/games/" + quote(game_id, safe="") + "/releases",
                                {"content_type": "game", "limit": max(1, min(int(limit), 60)),
                                 "offset": max(0, min(int(offset), 200_000))})
        self._validate_page(payload)
        return {**payload, "items": [self._release(x) for x in payload.get("items", [])]}

    @staticmethod
    def _supplement_context(game_id: str, catalog_revision: str, source: str = "") -> dict:
        game_id=_string(game_id,240);catalog_revision=_string(catalog_revision,120)
        source=_string(source,160)
        if (not game_id or not catalog_revision
                or not re.fullmatch(r"[A-Za-z0-9._:-]{1,120}",catalog_revision)):
            raise ValueError("Supplement selection requires its exact game and catalog revision")
        if source and not source.startswith("source:"):
            raise ValueError("Supplement selection requires a published source identity")
        result={"canonical_game_id":game_id,"catalog_revision":catalog_revision}
        if source:result["source"]=source
        return result

    def supplements(self, release_id: str, game_id: str, catalog_revision: str,
                    source="", kind="all", limit=24, offset=0) -> dict:
        """List update/DLC references separately from base-game artifacts."""
        if not isinstance(release_id,str) or not release_id or len(release_id)>240:
            raise ValueError("Invalid base release identity")
        bootstrap=self.bootstrap()
        template=_string(bootstrap.get("romSupplementalListPathTemplate"),400)
        if (int(bootstrap.get("romSupplementalDownloadContractVersion") or 0) not in SUPPLEMENT_CONTRACTS
                or bootstrap.get("romSupplementalAcquisitionSupported") is not True
                or not template or "{release_id}" not in template):
            raise ValueError("GameSourceHub does not expose the supplement discovery contract")
        path=template.replace("{release_id}",quote(release_id,safe=""))
        expected="/api/rom-discovery/releases/"+quote(release_id,safe="")+"/supplements"
        if urlsplit(path).path!=expected or urlsplit(path).query or urlsplit(path).fragment:
            raise ValueError("Unsafe GameSourceHub supplement list path")
        kind=kind if kind in ("all","update","dlc") else "all"
        params={**self._supplement_context(game_id,catalog_revision,source),"kind":kind,
                "limit":max(1,min(int(limit),60)),"offset":max(0,min(int(offset),200_000))}
        payload=self._request(path,params,allow_cache=False)
        if payload.get("schema")!=SUPPLEMENTS_SCHEMA or not isinstance(payload.get("items"),list):
            raise ValueError("Invalid GameSourceHub supplement list")
        items=[]
        for raw in payload["items"][:60]:
            if not isinstance(raw,dict):continue
            identity=_string(raw.get("supplement_id") or raw.get("supplementId") or raw.get("id"),240)
            item_kind=_string(raw.get("package_type") or raw.get("kind") or raw.get("artifactKind"),16).lower()
            title=_string(raw.get("title") or raw.get("label") or raw.get("filename"),300)
            download_path=_string(raw.get("downloadsPath") or raw.get("downloadPath"),600)
            expected_path=("/api/rom-store-downloads/releases/"+quote(release_id,safe="")
                           +"/supplements/"+quote(identity,safe=""))
            parsed=urlsplit(download_path)
            if (not identity.startswith("sup:") or item_kind not in ("update","dlc") or not title):
                continue
            ambiguous=raw.get("ambiguous") is True or raw.get("identityAmbiguous") is True
            if parsed.scheme or parsed.netloc or parsed.fragment or parsed.path!=expected_path:
                download_path=""
            if ambiguous:download_path=""
            raw_size=raw.get("size_bytes") if "size_bytes" in raw else raw.get("sizeBytes")
            size=raw_size if isinstance(raw_size,int) and not isinstance(raw_size,bool) else None
            size_exact=(raw.get("size_verified") is True or raw.get("sizeExact") is True
                        or raw.get("sizeVerified") is True)
            source_label=_string(raw.get("source"),160)
            source_id=_string(raw.get("source_id") or raw.get("sourceId"),160)
            items.append({"id":identity,"kind":item_kind,"title":title,
              "filename":Path(_string(raw.get("filename"),240)).name,
              "declared_size":size,"size_exact":size_exact,"source":source_label,
              "source_id":source_id,
              "ambiguous":ambiguous,"duplicate_reference_count":max(1,min(1000,int(
                raw.get("duplicateReferenceCount") or 1))),
              "provenance":_string(raw.get("provenanceStatus") or raw.get("provenance")
                or raw.get("identityScope"),80),
              "preflight_available":bool(download_path),"downloads_path":download_path,
              **_supplement_identity(raw)})
        return {"schema":SUPPLEMENTS_SCHEMA,"items":items,
                "total":max(0,int(payload.get("total") or len(items))),
                "next_offset":payload.get("nextOffset"),"kind":kind,
                "release_id":release_id,"game_id":game_id,
                "catalog_revision":catalog_revision,
                "provider_diagnostic":public_diagnostic(payload.get("_gsh_diagnostic"))}

    def game_supplements(self, game_id: str, catalog_revision: str, source="", kind="all", limit=24, offset=0) -> dict:
        """Every update and DLC of a game whatever release carries it (contract 2, GameSourceHub 0.1.367): updates from
        the newest, then DLC. Each line keeps its carrier release, through which it is downloaded."""
        bootstrap=self.bootstrap()
        template=_string(bootstrap.get("romSupplementalGameListPathTemplate"),400)
        if (int(bootstrap.get("romSupplementalDownloadContractVersion") or 0)<2
                or bootstrap.get("romSupplementalAcquisitionSupported") is not True
                or not template or "{canonical_game_id}" not in template):
            raise ValueError("GameSourceHub does not expose the per-game supplement list")
        path=template.replace("{canonical_game_id}",quote(_string(game_id,240),safe=""))
        expected="/api/rom-discovery/games/"+quote(_string(game_id,240),safe="")+"/supplements"
        if urlsplit(path).path!=expected or urlsplit(path).query or urlsplit(path).fragment:
            raise ValueError("Unsafe GameSourceHub supplement list path")
        kind=kind if kind in ("all","update","dlc") else "all"
        params={**self._supplement_context(game_id,catalog_revision,source),"kind":kind,
                "limit":max(1,min(int(limit),60)),"offset":max(0,min(int(offset),200_000))}
        payload=self._request(path,params,allow_cache=False)
        if payload.get("schema")!=GAME_SUPPLEMENTS_SCHEMA or not isinstance(payload.get("items"),list):
            raise ValueError("Invalid GameSourceHub supplement list")
        items=[]
        for raw in payload["items"][:60]:
            if not isinstance(raw,dict):continue
            identity=_string(raw.get("supplement_id") or raw.get("supplementId"),240)
            carrier=_string(raw.get("carrierReleaseId") or raw.get("base_release_id"),240)
            item_kind=_string(raw.get("package_type"),16).lower()
            if not identity.startswith("sup:") or item_kind not in ("update","dlc") or not carrier:continue
            download_path=_string(raw.get("downloadsPath"),600)
            expected_path=("/api/rom-store-downloads/releases/"+quote(carrier,safe="")+"/supplements/"+quote(identity,safe=""))
            parsed=urlsplit(download_path)
            if parsed.scheme or parsed.netloc or parsed.fragment or parsed.path!=expected_path:download_path=""
            if raw.get("ambiguous") is True:download_path=""
            filename=Path(_string(raw.get("filename"),240)).name
            items.append({"id":identity,"kind":item_kind,"carrier_release_id":carrier,
              "carrier_has_base_file":raw.get("carrierHasBaseFile") is not False,
              "carrier_supplement_only":raw.get("carrierSupplementOnly") is True,
              "title":_string(raw.get("sourceLabel"),200) or filename or identity,"filename":filename,
              "source":_string(raw.get("source"),160),"source_id":_string(raw.get("source_id"),160),
              "automatic_install":raw.get("automaticInstallSupported") is True,
              "preflight_available":bool(download_path),**_supplement_identity(raw)})
        counts=payload.get("counts") if isinstance(payload.get("counts"),dict) else {}
        return {"schema":GAME_SUPPLEMENTS_SCHEMA,"items":items,"game_id":game_id,"kind":kind,
                "catalog_revision":catalog_revision,"total":max(0,int(payload.get("total") or len(items))),
                "next_offset":payload.get("nextOffset"),
                "counts":{"update":max(0,int(counts.get("update") or 0)),"dlc":max(0,int(counts.get("dlc") or 0))},
                "latest_update_version":_string(payload.get("latestUpdateVersion"),40),
                "provider_diagnostic":public_diagnostic(payload.get("_gsh_diagnostic"))}

    def supplement_unit(self, release_id: str, supplement_id: str, game_id: str,
                        catalog_revision: str, source="") -> dict:
        """The raw download unit of one supplement, checked against the selection (contract 1 and 2)."""
        if (not isinstance(release_id,str) or not release_id or len(release_id)>240
                or not isinstance(supplement_id,str) or not supplement_id.startswith("sup:")
                or len(supplement_id)>240):
            raise ValueError("Invalid supplement selection")
        bootstrap=self._download_bootstrap()
        template=_string(bootstrap.get("romSupplementalDownloadsPathTemplate"),500)
        if (int(bootstrap.get("romSupplementalDownloadContractVersion") or 0) not in SUPPLEMENT_CONTRACTS
                or not template or "{release_id}" not in template
                or "{supplement_id}" not in template):
            raise ValueError("GameSourceHub does not expose the supplement preflight contract")
        path=template.replace("{release_id}",quote(release_id,safe="")).replace(
          "{supplement_id}",quote(supplement_id,safe=""))
        expected=("/api/rom-store-downloads/releases/"+quote(release_id,safe="")
                  +"/supplements/"+quote(supplement_id,safe=""))
        parsed=urlsplit(path)
        if parsed.scheme or parsed.netloc or parsed.fragment or parsed.path!=expected or parsed.query:
            raise ValueError("Unsafe GameSourceHub supplement preflight path")
        params=self._supplement_context(game_id,catalog_revision,source)
        payload=self._request(path,params,allow_cache=False)
        if (payload.get("schema")!=SUPPLEMENT_DOWNLOAD_SCHEMA
                or payload.get("startsDownload") is not False
                or not isinstance(payload.get("automaticInstallSupported"),bool)):
            raise ValueError("Invalid GameSourceHub supplement preflight")
        echoed_release=_string(payload.get("base_release_id") or payload.get("baseReleaseId"),240)
        echoed_supplement=_string(payload.get("supplement_id") or payload.get("supplementId"),240)
        echoed_game=_string(payload.get("canonical_game_id") or payload.get("canonicalGameId"),240)
        if ((echoed_release and echoed_release!=release_id)
                or (echoed_supplement and echoed_supplement!=supplement_id)
                or (echoed_game and echoed_game!=game_id)):
            raise ValueError("GameSourceHub supplement selection changed")
        return payload

    def supplement_preflight(self, release_id: str, supplement_id: str, game_id: str,
                             catalog_revision: str, source="") -> dict:
        """Inspect one selected supplement without downloading or installing it."""
        payload=self.supplement_unit(release_id,supplement_id,game_id,catalog_revision,source)
        automatic_install=payload.get("automaticInstallSupported") is True
        if automatic_install and (payload.get("supplementalInstallContractVersion")!=1
                or payload.get("artifactKind")!="update"
                or payload.get("installAdapter")!="whole_file_replace_v1"
                or not isinstance(payload.get("baseRequirement"),dict)
                or not _string(payload.get("resultVersion"),80)):
            raise ValueError("Invalid GameSourceHub supplement install manifest")
        def source_identity(raw,expected_scope):
            raw=raw if isinstance(raw,dict) else {}
            state=_string(raw.get("state"),16).lower()
            if state not in ("known","multiple","unknown"):state="unknown"
            identity=_string(raw.get("id"),160) if state=="known" else ""
            if identity and not identity.startswith("source:"):
                raise ValueError("Invalid GameSourceHub source identity")
            scope=_string(raw.get("scope"),48)
            if scope and scope!=expected_scope:
                raise ValueError("Invalid GameSourceHub source identity scope")
            return {"id":identity,"label":_string(raw.get("label"),200),"state":state,
                    "scope":scope,"requires_selection":raw.get("requiresSelection") is True,
                    "payload_verified":raw.get("payloadVerified") is True}
        artifact_source_identity=source_identity(payload.get("sourceIdentity"),
                                                   "artifact_source_metadata")
        base_source_identity=source_identity(payload.get("baseSourceIdentity"),
                                              "published_release_origin")
        if (source and base_source_identity["state"]=="known"
                and base_source_identity["id"]!=source):
            raise ValueError("GameSourceHub base source selection changed")
        artifacts=payload.get("artifacts") if isinstance(payload.get("artifacts"),list) else []
        if isinstance(payload.get("artifact"),dict):artifacts=[payload["artifact"]]
        artifact=artifacts[0] if len(artifacts)==1 and isinstance(artifacts[0],dict) else {}
        checksums=[]
        for raw in (artifact.get("checksums") if isinstance(artifact.get("checksums"),list) else [])[:8]:
            if not isinstance(raw,dict):continue
            algorithm=_string(raw.get("algorithm"),16).lower().replace("-","")
            value=_string(raw.get("value"),128).lower()
            expected_length={"crc32":8,"md5":32,"sha1":40,"sha256":64}.get(algorithm,0)
            if expected_length and len(value)==expected_length and all(c in "0123456789abcdef" for c in value):
                checksums.append({"algorithm":algorithm,"value":value,
                                  "verified":raw.get("verified") is True})
        integrity=artifact.get("integrity") if isinstance(artifact.get("integrity"),dict) else {}
        sha256=_string(integrity.get("sha256"),64).lower()
        if len(sha256)==64 and all(c in "0123456789abcdef" for c in sha256):
            checksums.append({"algorithm":"sha256","value":sha256,
                              "verified":integrity.get("payloadVerified") is True})
        blockers=[]
        for raw in (payload.get("blockers") if isinstance(payload.get("blockers"),list) else [])[:16]:
            if not isinstance(raw,dict):continue
            code=_string(raw.get("code"),80);detail=_string(raw.get("detail"),500)
            if code or detail:blockers.append({"code":code,"detail":detail,
                                                "retryable":raw.get("retryable") is True})
        install_contract={}
        if automatic_install:
            # Keep the provider contract private.  It is consumed immediately by
            # store_install.plan, whose normal SHA/size/source/base checks remain
            # authoritative; URLs never cross the RPC boundary.
            install_contract=dict(payload)
            install_contract["canonical_game_id"]=_string(payload.get("canonical_game_id") or payload.get("canonicalGameId"),240) or game_id
            install_contract["platform"]=_string(payload.get("platform"),96)
            install_contract["content_type"]="game"
            install_contract["artifactKind"]=_string(payload.get("artifactKind")
              or payload.get("package_type") or payload.get("kind"),16).lower()
            if base_source_identity["state"]=="known":
                install_contract["sourceIdentity"]={"state":"known",
                  "id":base_source_identity["id"],"label":base_source_identity["label"]}
            install_contract["_gsh_diagnostic"]=payload.get("_gsh_diagnostic",{})
        return {"schema":SUPPLEMENT_DOWNLOAD_SCHEMA,"release_id":release_id,
          "supplement_id":supplement_id,"game_id":game_id,
          "kind":_string(payload.get("package_type") or payload.get("kind")
            or payload.get("artifactKind"),16).lower(),
          "provider_authorized":payload.get("providerAuthorized") is True,
          "acquisition_allowed":payload.get("acquisitionAllowed") is True,
          "consent_required":payload.get("downloadConsentRequired") is True,
          "download_ready":payload.get("downloadReady") is True,
          "automatic_install_supported":automatic_install,
          "install_adapter":_string(payload.get("installAdapter"),80),
          "install_reason":_string((payload.get("installability") or {}).get("reason")
            if isinstance(payload.get("installability"),dict) else "",120)
            or _string(payload.get("automaticInstallReason") or payload.get("installReason")
              or ("" if automatic_install else "supplement_install_manifest_unavailable"),120),
          "base_version":_string(payload.get("requiredBaseVersion")
            or ((payload.get("baseRequirement") or {}).get("installedVersion")
                if isinstance(payload.get("baseRequirement"),dict) else ""),80),
          "result_version":_string(payload.get("resultVersion"),80),
          "content_verified":payload.get("content_verified") is True
            or payload.get("contentVerified") is True,
          "source_identity":artifact_source_identity,
          "base_source_identity":base_source_identity,
          "artifact":{"id":_string(artifact.get("id") or artifact.get("artifactId"),240),
            "filename":Path(_string(artifact.get("filename"),240)).name,
            "declared_size":((artifact.get("size_bytes") if "size_bytes" in artifact
              else artifact.get("sizeBytes")) if isinstance((artifact.get("size_bytes")
              if "size_bytes" in artifact else artifact.get("sizeBytes")),int) else None),
            "size_exact":artifact.get("size_verified") is True or artifact.get("sizeExact") is True,
            "representation":_string(artifact.get("representation") or artifact.get("package_type")
              or artifact.get("kind"),40),
            "source":_string(artifact.get("source") or artifact.get("sourceId"),160),
            "requires_resolution":(artifact.get("requiresResolution") is True
                                   or artifact.get("requires_resolution") is True),
            "checksums":checksums},
          "blockers":blockers,
          "provider_diagnostic":public_diagnostic(payload.get("_gsh_diagnostic")),
          "starts_download":False,"install_allowed":False,
          "_install_contract":install_contract}

    def preflight(self, release_id: str, context: dict | None = None):
        if not release_id or len(release_id) > 240:
            raise ValueError("Invalid release identity")
        from urllib.parse import quote
        bootstrap=self._download_bootstrap();params={}
        if int(bootstrap.get("romDownloadContractVersion") or 1)>=2:
            advertised={_string(value,80) for value in bootstrap.get("downloadContextParameters",[])
                        if isinstance(value,str)}
            raw=context if isinstance(context,dict) else {}
            raw={**raw,"catalog_revision":raw.get("catalog_revision") or bootstrap.get("catalogRevision")}
            limits={"canonical_game_id":240,"catalog_revision":120,"source":160,"emulator":96,
                    "emulator_version":80,"adapter_id":96,"packaging":40,"system_revision":80}
            for name,limit in limits.items():
                value=_string(raw.get(name),limit)
                if value and name in advertised: params[name]=value
        payload = self._request("/api/rom-store-downloads/releases/" + quote(release_id, safe=""),
                                params or None,allow_cache=False)
        if payload.get("schema") != DOWNLOAD_SCHEMA or payload.get("domain") != "rom":
            raise ValueError("Invalid GameSourceHub ROM download preflight")
        if payload.get("startsDownload") is not False or payload.get("content_type") != "game":
            raise ValueError("GameSourceHub release is not an installable game")
        return payload

    def inspect_artifact(self, path: str, release_id: str, artifact_id: str,
                         game_id: str, catalog_revision: str) -> dict:
        """Read one contextual, bounded payload inspection without payload bytes."""
        if not all(isinstance(value,str) and 0<len(value)<=240
                   for value in (release_id,artifact_id,game_id)):
            raise ValueError("Invalid payload inspection identity")
        if not isinstance(catalog_revision,str) or not 0<len(catalog_revision)<=120:
            raise ValueError("Invalid payload inspection revision")
        if not isinstance(path,str) or not 0<len(path)<=1200:
            raise ValueError("Invalid payload inspection path")
        parsed=urlsplit(path)
        expected=("/api/rom-store-downloads/releases/"+quote(release_id,safe="")
                  +"/artifacts/"+quote(artifact_id,safe="")+"/inspection")
        if parsed.scheme or parsed.netloc or parsed.fragment or parsed.path!=expected:
            raise ValueError("Payload inspection path is not bound to the selected artifact")
        try:
            query=parse_qs(parsed.query,keep_blank_values=True,strict_parsing=True)
        except ValueError as exc:
            raise ValueError("Invalid payload inspection context") from exc
        if (set(query)-{"canonical_game_id","catalog_revision","source"}
                or query.get("canonical_game_id")!=[game_id]
                or query.get("catalog_revision")!=[catalog_revision]
                or any(len(values)!=1 for values in query.values())):
            raise ValueError("Payload inspection context does not match the selected game")
        # GameSourceHub reads the archive at its host to inspect it: RomsPedia's NAOMI ZIPs took more than the 15 s
        # of other requests, on every try (test machine, 23/11/2026, a PSP archive).
        payload=self._request(path,allow_cache=False,timeout=self.INSPECTION_TIMEOUT)
        inspection=payload.get("inspection") if isinstance(payload.get("inspection"),dict) else {}
        if (payload.get("contractVersion")!=1 or payload.get("releaseId")!=release_id
                or payload.get("artifactId")!=artifact_id
                or payload.get("canonicalGameId")!=game_id
                or payload.get("catalogRevision")!=catalog_revision
                or payload.get("startsPayloadDownload") is not False
                or inspection.get("startsPayloadDownload") is True
                # GSH 0.1.326 omits the inner flag when it read nothing
                # (`inspection_unavailable`, metadataBytesRead 0, test machine 17/11/2026: SCV).
                or (inspection.get("startsPayloadDownload") is not False
                    and not (inspection.get("kind") in ("inspection_unavailable","inspection_busy")
                             and inspection.get("metadataBytesRead") in (0,None)))):
            raise ValueError("Invalid GameSourceHub payload inspection contract")
        extensions=[]
        for value in (inspection.get("memberExtensions")
                      if isinstance(inspection.get("memberExtensions"),list) else [])[:64]:
            value=_string(value,24).lower()
            if re.fullmatch(r"\.[a-z0-9][a-z0-9._+-]{0,22}",value) and value not in extensions:
                extensions.append(value)
        members=[]
        for raw in (inspection.get("members")
                    if isinstance(inspection.get("members"),list) else [])[:64]:
            if not isinstance(raw,dict): continue
            name=_string(raw.get("name"),500).replace("\\","/")
            parts=name.split("/")
            size=raw.get("size") if isinstance(raw.get("size"),int) and not isinstance(raw.get("size"),bool) else None
            if (not name or name.startswith("/") or "\0" in name or ".." in parts
                    or any(not part for part in parts) or size is None or size<0
                    or size>16*1024**4):
                continue
            members.append({"name":name,"size":size})
        kind=_string(inspection.get("kind"),40)
        reason=_string(inspection.get("reason"),80)
        requires_resolution=(inspection.get("requiresResolution") is True
                             or inspection.get("requires_resolution") is True)
        raw_metadata_bytes=inspection.get("metadataBytesRead")
        metadata_bytes=(0 if isinstance(raw_metadata_bytes,int)
                        and not isinstance(raw_metadata_bytes,bool) and raw_metadata_bytes==0
                        else _bounded_int(raw_metadata_bytes,135168))
        if kind=="inspection_unavailable" and reason=="container_requires_resolution":
            if not requires_resolution or metadata_bytes!=0:
                raise ValueError("Invalid unresolved-container inspection contract")
            extensions=[];members=[]
        return {"kind":kind,
                "reason":reason,
                "retryable":inspection.get("retryable") is True,
                "requires_resolution":requires_resolution,
                "format_version":(_bounded_int(inspection.get("formatVersion"),5)
                                  if inspection.get("formatVersion") in (4,5,"4","5") else None),
                "member_count":_bounded_int(inspection.get("memberCount"),4096),
                "member_extensions":extensions,
                "members":members,
                "members_truncated":inspection.get("membersTruncated") is True,
                "member_inspection_required":inspection.get("memberInspectionRequired") is True,
                "inspection_scope":_string(inspection.get("inspectionScope"),80),
                "content_type":_string(inspection.get("contentType"),120).lower(),
                "http_status":_bounded_int(inspection.get("status"),599),
                "metadata_bytes":metadata_bytes,
                "payload_verified":payload.get("payloadVerified") is True,
                "provider_diagnostic":public_diagnostic(payload.get("_gsh_diagnostic")),
                # GameSourceHub 0.1.316 evidence, also present in the inspection itself
                # (a first preview of a never-inspected artifact sees it only here).
                **_inspection_evidence(inspection),
                "starts_payload_download":False}

    def system_asset_item(self, requirement_id: str) -> dict:
        """One system-asset catalogue entry (`archiveMemberReference` included, GSH 0.1.348)."""
        if not isinstance(requirement_id,str) or not requirement_id.startswith("sys:") or len(requirement_id)>240:
            raise ValueError("Invalid system asset identity")
        from urllib.parse import quote
        payload=self._request("/api/rom-discovery/system-assets/"+quote(requirement_id,safe=""),None,allow_cache=False)
        item=payload.get("item") if isinstance(payload,dict) else None
        return item if isinstance(item,dict) and item.get("id")==requirement_id else {}

    def system_asset_preflight(self, requirement_id: str, context: dict | None = None):
        """Return one bounded system-asset install plan without starting a download."""
        if not isinstance(requirement_id,str) or not requirement_id.startswith("sys:") or len(requirement_id)>240:
            raise ValueError("Invalid system asset identity")
        bootstrap=self._download_bootstrap()
        template=_string(bootstrap.get("systemAssetDownloadsPathTemplate"),300)
        if not template or "{requirement_id}" not in template:
            raise ValueError("GameSourceHub does not expose the system asset preflight contract")
        from urllib.parse import quote
        path=template.replace("{requirement_id}",quote(requirement_id,safe=""))
        params={};context_data=context if isinstance(context,dict) else {}
        advertised={_string(value,80) for value in bootstrap.get("systemAssetDependenciesContextParameters",[])
                    if isinstance(value,str)}
        limits={"platform":96,"emulator":96,"emulator_version":80,"adapter_id":96,
                "packaging":40,"system_revision":120}
        for name,limit in limits.items():
            value=_string(context_data.get(name),limit)
            if name=="platform": value=provider_platform_id(value)
            if value and name in advertised: params[name]=value
        try:
            payload=self._request(path,params or None,allow_cache=False)
        except PreflightContextError as error:
            payload=error.provider_payload
            if payload.get("allowed") is not False:raise
            payload=dict(payload);payload["_gsh_diagnostic"]=error.diagnostic
        if (payload.get("schema")!="gamesourcehub-rom-system-download-v1"
                or payload.get("domain")!="rom-system"
                or payload.get("requirementId")!=requirement_id
                or not (payload.get("startsDownloads") is False or payload.get("allowed") is False)):
            raise ValueError("Invalid GameSourceHub system asset download preflight")
        platform=_string(payload.get("platform") or context_data.get("platform"),96)
        content_type=_string(payload.get("contentType") or context_data.get("content_type"),32)
        catalog_contract=self._system_asset_catalog_contract(bootstrap)
        effective_types=catalog_contract["effective"]
        content_types=([content_type] if content_type in effective_types
                       else effective_types or list(SYSTEM_ASSET_TYPE_ORDER))
        if not platform:
            raise ValueError("System asset preflight requires its console context")
        requirement=None
        direct=self.system_asset_by_id(requirement_id)
        if direct is False:
            raise ValueError("System asset requirement is absent from the current catalog revision")
        if direct:
            requirement=direct
            if direct.get("content_type") in SYSTEM_ASSET_TYPES: content_type=direct["content_type"]
            content_types=[]
        for candidate_type in content_types:
            offset=0
            for _ in range(20):
                page=self.system_assets(platform,candidate_type,60,offset)
                requirement=next((item for item in page.get("items",[]) if item.get("id")==requirement_id),None)
                if requirement is not None:
                    content_type=candidate_type;break
                next_offset=page.get("nextOffset")
                if next_offset is None: break
                offset=max(offset+1,int(next_offset))
            if requirement is not None: break
        if requirement is None:
            raise ValueError("System asset requirement is absent from the current catalog revision")
        candidates=[]
        for item in (payload.get("candidates") if isinstance(payload.get("candidates"),list) else [])[:16]:
            if not isinstance(item,dict): continue
            url=_string(item.get("url"),2000)
            parsed=urlsplit(url)
            if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password:
                url=""
            hashes=[]
            for raw in (item.get("expectedFileHashes") if isinstance(item.get("expectedFileHashes"),list) else [])[:8]:
                if not isinstance(raw,dict): continue
                algorithm=_string(raw.get("algorithm"),16).lower().replace("-","")
                value=_string(raw.get("value"),128).lower()
                if algorithm=="sha256" and len(value)==64 and all(c in "0123456789abcdef" for c in value):
                    hashes.append({"algorithm":"sha256","value":value,
                                   "verified":raw.get("verified") is True,
                                   "scope":_string(raw.get("scope"),32)})
            policy=item.get("redirectPolicy") if isinstance(item.get("redirectPolicy"),dict) else {}
            hosts=[]
            for host in (policy.get("allowedHosts") if isinstance(policy.get("allowedHosts"),list) else [])[:16]:
                host=_string(host,253).strip(".").lower()
                if host and "/" not in host and host not in hosts: hosts.append(host)
            candidates.append({"id":_string(item.get("id"),240),"url":url,
                "filename":Path(_string(item.get("filename"),240)).name,
                "size":_bounded_int(item.get("sizeBytes"),128*1024**3),
                "representation":_string(item.get("representation"),40),
                "hash_scope":_string(item.get("payloadHashScope"),32),
                "archive_policy":{
                  "preserve_container":(item.get("archivePolicy",{}).get("preserveContainer") is True
                    if isinstance(item.get("archivePolicy"),dict) else False),
                  "client_inspection_required":(item.get("archivePolicy",{}).get("clientInspectionRequired") is True
                    if isinstance(item.get("archivePolicy"),dict) else False),
                  "contents_verified":(item.get("archivePolicy",{}).get("contentsVerified") is True
                    if isinstance(item.get("archivePolicy"),dict) else False),
                  "reject_traversal_and_links":(item.get("archivePolicy",{}).get("rejectTraversalAndLinks") is True
                    if isinstance(item.get("archivePolicy"),dict) else False),
                  "maximum_archive_bytes":(_bounded_int(
                    item.get("archivePolicy",{}).get("maximumArchiveBytes"),128*1024**3)
                    if isinstance(item.get("archivePolicy"),dict) else 0),
                },
                "version":_string(item.get("version"),80),"hashes":hashes,
                "verified":item.get("verified") is True,
                "automatic_install_supported":item.get("automaticInstallSupported") is True,
                "emulator_compatibility_verified":item.get("emulatorCompatibilityVerified") is True,
                "payload_verification_required":item.get("payloadVerificationRequired") is True,
                "allowed_hosts":hosts,"https_only":policy.get("httpsOnly") is True,
                "forward_credentials":policy.get("forwardCredentials") is True})
        upstream_blockers=[]
        for raw in (payload.get("blockers") if isinstance(payload.get("blockers"),list) else [])[:16]:
            if not isinstance(raw,dict): continue
            code=_string(raw.get("code"),80);detail=_string(raw.get("detail"),500)
            if code or detail:
                upstream_blockers.append({"code":code,"owner":_string(raw.get("owner"),40),
                                          "detail":detail,"retryable":raw.get("retryable") is True})
        import_contract=self._system_import_contract(payload,requirement_id)
        preparation_raw=payload.get("preparation") if isinstance(payload.get("preparation"),dict) else {}
        preparation={
          "contract_version":_bounded_int(preparation_raw.get("contractVersion"),10),
          "execution_owner":_string(preparation_raw.get("executionOwner"),40),
          "action":_string(preparation_raw.get("action"),100),
          "provider_authorized":preparation_raw.get("providerAuthorized") is True,
          "acquisition_allowed":preparation_raw.get("acquisitionAllowed") is True,
          "client_payload_verification_required":preparation_raw.get("clientPayloadVerificationRequired") is True,
          "client_runtime_validation_required":preparation_raw.get("clientRuntimeValidationRequired") is True,
          "preserve_existing_files":preparation_raw.get("preserveExistingFiles") is True,
          "ready_must_be_computed_locally":preparation_raw.get("readyMustBeComputedLocally") is True,
          "steps":_strings(preparation_raw.get("steps"),16,100),
          "import_contract":import_contract,
        }
        return {"schema":payload["schema"],"requirement":requirement,
                "system_catalog_revision":_string(payload.get("systemCatalogRevision"),120),
                "download_consent_required":payload.get("downloadConsentRequired") is True,
                "payload_verification_required":payload.get("payloadVerificationRequired") is True,
                "provides_binary_files":payload.get("providesBinaryFiles") is True,
                "supports_install":payload.get("supportsSystemAssetInstall") is True,
                "supports_readiness":payload.get("supportsReadinessCertification") is True,
                "acquisition_allowed":payload.get("acquisitionAllowed") is True,
                "acquisition_plan_available":payload.get("acquisitionPlanAvailable") is True,
                "provider_acquisition_authorized":payload.get("providerAcquisitionAuthorized") is True,
                "system_asset_delivery":self._system_asset_delivery(payload)
                  or self._system_asset_delivery(bootstrap),
                "_gsh_diagnostic":payload.get("_gsh_diagnostic") if isinstance(payload.get("_gsh_diagnostic"),dict) else {},
                "preparation":preparation,
                "blockers":upstream_blockers,
                "candidates":candidates}

    @staticmethod
    def _system_import_contract(payload: dict, requirement_id: str) -> dict:
        raw=payload.get("importContract")
        if not isinstance(raw,dict):
            preparation=payload.get("preparation") if isinstance(payload.get("preparation"),dict) else {}
            raw=preparation.get("importContract")
        if (not isinstance(raw,dict) or raw.get("schema")!="gamesourcehub-system-import-v1"
                or int(raw.get("contractVersion") or 0)!=1
                or raw.get("requirementId")!=requirement_id):
            return {}
        destination=raw.get("destination") if isinstance(raw.get("destination"),dict) else {}
        validation=raw.get("validation") if isinstance(raw.get("validation"),dict) else {}
        hashes=[]
        for item in (validation.get("fileHashes") if isinstance(validation.get("fileHashes"),list) else [])[:16]:
            if not isinstance(item,dict): continue
            algorithm=_string(item.get("algorithm"),16).lower().replace("-","")
            value=_string(item.get("value"),128).lower()
            expected={"md5":32,"sha1":40,"sha256":64,"crc32":8}.get(algorithm,0)
            if expected and len(value)==expected and all(char in "0123456789abcdef" for char in value):
                hashes.append({"algorithm":algorithm,"value":value,
                               "verified":item.get("verified") is True,
                               "scope":_string(item.get("scope"),32)})
        filename=Path(_string(destination.get("filename"),240)).name
        source_relative=_string(destination.get("sourceRelativePath"),240)
        if source_relative.startswith("/") or ".." in Path(source_relative).parts: source_relative=""
        return {
          "schema":"gamesourcehub-system-import-v1","contract_version":1,
          "protocol":_string(raw.get("protocol"),100),
          "execution_owner":_string(raw.get("executionOwner"),40),
          "status":_string(raw.get("status"),100),
          "automatic_execution_supported":raw.get("automaticExecutionSupported") is True,
          "starts_import":raw.get("startsImport") is True,
          "client_import_authorized":raw.get("clientImportAuthorized") is True,
          "client_adapter_required":raw.get("clientAdapterRequired") is True,
          "client_payload_verification_required":raw.get("clientPayloadVerificationRequired") is True,
          "client_runtime_validation_required":raw.get("clientRuntimeValidationRequired") is True,
          "platform":_string(raw.get("platform"),96),"emulator":_string(raw.get("emulator"),96),
          "adapter_id":_string(raw.get("adapterId"),96),"packaging":_string(raw.get("packaging"),40),
          "profiled_version":_string(raw.get("profiledVersion"),80),
          "required_by_source":raw.get("requiredBySource") is True,
          "optional":raw.get("optional") is True,
          "destination":{"logical_base":_string(destination.get("logicalBase"),80),
                         "filename":filename,"source_relative_path":source_relative,
                         "packaging_resolution_required":destination.get("packagingResolutionRequired") is True,
                         "absolute_path_provided":destination.get("absolutePathProvided") is True,
                         "writable":destination.get("writable") is True},
          "validation":{"file_hashes":hashes,
                        "size":_bounded_int(validation.get("sizeBytes"),128*1024**3),
                        "format":_string(validation.get("format"),80),
                        "hash_scope":_string(validation.get("hashScope"),32),
                        "preserve_container":validation.get("preserveContainer") is True,
                        "archive_paths_must_be_safe":validation.get("archivePathsMustBeSafe") is True,
                        "archive_contents_verified":validation.get("archiveContentsVerified") is True,
                        "client_archive_inspection_required":validation.get("clientArchiveInspectionRequired") is True,
                        "reject_unexpected_paths":validation.get("rejectUnexpectedPaths") is True,
                        "preserve_existing_files":validation.get("preserveExistingFiles") is True,
                        "client_runtime_verification_required":validation.get("clientRuntimeVerificationRequired") is True,
                        "contents_in_logs_allowed":validation.get("contentsInLogsAllowed") is True},
          "workflow":_strings(raw.get("workflow"),16,100),
          "firmware_requires_keys_first":raw.get("firmwareRequiresKeysFirst") is True,
          "keys_must_cover_firmware_generation":raw.get("keysMustCoverFirmwareGeneration") is True,
          "content_verified":raw.get("contentVerified") is True,
          "runtime_compatibility_verified":raw.get("runtimeCompatibilityVerified") is True,
        }

    def absolute_media(self, value) -> str:
        if not isinstance(value, str) or not value:
            return ""
        if self.path_prefix and urlsplit(value).path.startswith("/api/"):
            value = self.path_prefix + value
        url = urljoin(self.origin + "/", value)
        try:
            return url if _origin(url) == self.origin and urlsplit(url).path.startswith(self.path_prefix+"/api/media/") else ""
        except ValueError:
            return ""

    def _card(self, item: dict) -> dict:
        if not isinstance(item, dict):
            raise ValueError("Invalid GameSourceHub card")
        gid = _string(item.get("canonical_game_id") or item.get("id"), 240)
        title, raw_title, title_tags, title_source = _display_title(item)
        platform = _string(item.get("platform"), 96)
        canonical=canonical_system_id(platform)
        if (not gid or not title or item.get("domain") != "rom"
                or item.get("content_type", "game") != "game"
                or not canonical or canonical in STORE_EXCLUDED_SYSTEMS):
            raise ValueError("Invalid GameSourceHub ROM card")
        artwork = self._artwork(item)
        metadata = self._game_metadata(item)
        return {"id": gid, "title": title, "raw_title": raw_title,
                "title_tags": title_tags, "title_source": title_source,
                "source_title": _source_title(item, title), "system": platform,
                "platform_label": _string(item.get("platformLabel"), 200),
                "cover_url": artwork.get("cover", ""), "artwork": artwork,
                "artwork_meta": self._artwork_meta(item, artwork),
                "release_count": int(item.get("release_count") or 0),
                "available_release_count": int(item.get("available_release_count") or 0),
                "regions": item.get("regions") if isinstance(item.get("regions"), list) else [],
                "languages": item.get("languages") if isinstance(item.get("languages"), list) else [],
                "source_id": "gamesourcehub", "description": metadata.get("description", ""),
                "igdb_id": metadata.get("igdb_id", ""),
                # 24/12/2026: short texts by language for the merged store's `details.about` (only a language said).
                "about": metadata.get("about", {}),
                "genres": metadata.get("genres", []),
                "game_modes": metadata.get("game_modes", []),
                "max_local_players": metadata.get("max_local_players"),
                "themes": metadata.get("themes", []), "adult": metadata.get("adult") is True,
                # 26/12/2026 (search, the known games first): IGDB's rating and its number of ratings, when the catalogue gives them.
                "rating": _rating(item.get("rating"), 100), "rating_count": _rating(item.get("rating_count"), 10_000_000),
                # Merged store, contract nova.stores revision 4 (23/12/2026): the facts the listing already carries, for the
                # store's `year` and `details` (nothing more is asked of the catalogue for them).
                "release_year": metadata.get("release_year"),
                "release_date": metadata.get("release_date", ""),
                "developer": metadata.get("developer", ""), "publisher": metadata.get("publisher", ""),
                "multiplayer_details": metadata.get("multiplayer_details", {}),
                "screenshots": metadata.get("screenshots", [])[:4],
                "availability": item.get("availability") if isinstance(item.get("availability"), dict) else {}}

    def _game_metadata(self, *sources: dict, lang: str = "") -> dict:
        """Project rich GSH metadata without ever contacting IGDB directly. ``lang``: the description shown is the one in
        that language when the catalogue has it, else the catalogue's own (24/12/2026)."""
        # 24/12/2026 (sheets with three lines): the detail is projected from the payload, then its card. The card repeats
        # some keys empty (`genres: []`, `developer: null`…): an empty value never replaces one already given.
        merged = {}
        empty = lambda value: value is None or value == "" or value == [] or value == {}
        for source in sources:
            if not isinstance(source, dict):
                continue
            nested = source.get("metadata")
            for layer in ((nested,) if isinstance(nested, dict) else ()) + (source,):
                for key, value in layer.items():
                    if key not in merged or not empty(value):
                        merged[key] = value
        external = merged.get("external_ids") if isinstance(merged.get("external_ids"), dict) else {}
        # 24/12/2026 (merged store, `keys.igdb`): the IGDB id under each name the catalogue gives it, and in an identity
        # it builds from it (« rom-family:igdb:1234 », « pc:igdb:924 »).
        nested_igdb = merged.get("igdb") if isinstance(merged.get("igdb"), dict) else {}
        raw_igdb = (external.get("igdb_id") or external.get("igdb") or merged.get("igdb_id") or merged.get("igdbId")
                    or merged.get("igdb_game_id") or nested_igdb.get("id"))
        igdb_id = _string(raw_igdb, 12).strip() if not isinstance(raw_igdb, (bool, dict, list)) else ""
        if not igdb_id.isdigit() or igdb_id.startswith("0"):
            igdb_id = ""
        if not igdb_id:
            for key in ("family_id", "canonical_game_id", "id"):
                found = re.search(r"(?:^|:)igdb:([1-9]\d{0,11})$", _string(merged.get(key), 240).strip())
                if found:
                    igdb_id = found.group(1)
                    break
        details = merged.get("multiplayer_details") if isinstance(merged.get("multiplayer_details"), dict) else {}
        safe_details = {}
        for key in ("offlinecoop", "splitscreen", "lancoop", "onlinecoop"):
            if isinstance(details.get(key), bool):
                safe_details[key] = details[key]
        for key in ("offlinecoopmax", "offlinemax", "onlinecoopmax", "onlinemax"):
            value = _bounded_int(details.get(key))
            if value is not None:
                safe_details[key] = value
        explicit = _bounded_int(merged.get("max_local_players") or merged.get("local_players_max"))
        local_limits = [value for value in (explicit, safe_details.get("offlinemax"), safe_details.get("offlinecoopmax"))
                        if isinstance(value, int)]
        screenshots = []
        for raw in (merged.get("screenshots") if isinstance(merged.get("screenshots"), list) else [])[:12]:
            if isinstance(raw, dict):
                raw = raw.get("path") or raw.get("url") or raw.get("href")
            url = self.absolute_media(raw)
            if url and url not in screenshots:
                screenshots.append(url)
        description, description_language, credit, about = _descriptions(merged, lang)
        return {
            "description": description,
            # 24/12/2026: the language of `description` ('' when the catalogue does not say it), who wrote it (Wikipedia's
            # text is shown with its licence), and short texts by language for the merged store's `details.about`.
            "description_language": description_language,
            "description_credit": credit,
            "about": about,
            "release_date": _string(merged.get("release_date"), 40).strip(),
            "release_year": _release_year(merged.get("release_year")),
            "developer": _credit(merged.get("developer")),
            "publisher": _credit(merged.get("publisher")),
            "genres": _strings(merged.get("genres")),
            "game_modes": _strings(merged.get("game_modes")),
            "external_ids": {"igdb_id": igdb_id} if igdb_id else {},
            "igdb_id": igdb_id,
            "multiplayer_details": safe_details,
            "max_local_players": max(local_limits) if local_limits else None,
            "screenshots": screenshots,
            "metadata_source": _string(merged.get("metadata_source"), 40).strip(),
            # Design review (20/12/2026, nova.stores revision 3): adult content, as the catalogue marks it or as IGDB's
            # « Erotic » theme says; the merged store leaves it out of its shelves unless the player chose to see it.
            "themes": _strings(merged.get("themes")),
            "adult": merged.get("adult") is True or merged.get("nsfw") is True
                     or any(str(theme).strip().casefold() == "erotic" for theme in _strings(merged.get("themes"))),
        }

    @staticmethod
    def _system_asset(item:dict, expected_type:str) -> dict:
        if not isinstance(item,dict) or item.get("domain")!="rom" or item.get("content_type")!=expected_type:
            raise ValueError("Invalid GameSourceHub system asset")
        identity=_string(item.get("canonical_game_id") or item.get("id"),240)
        title=_string(item.get("title"),500).strip()
        if not identity or not title or item.get("is_system_asset") is not True:
            raise ValueError("Invalid GameSourceHub system asset")
        return {"id":identity,"title":title,"system":_string(item.get("platform"),96),
                "content_type":expected_type,"content_label":_string(item.get("content_label"),80),
                "content_verified":item.get("content_verified") is True,
                "install_supported":item.get("gameInstallSupported") is True,
                "regions":item.get("regions") if isinstance(item.get("regions"),list) else [],
                "availability":item.get("availability") if isinstance(item.get("availability"),dict) else {}}

    @staticmethod
    def _assembly(raw, expected_path: str) -> dict:
        """GameSourceHub 0.1.332 `assembly`: one combined dump split into
        the files of a MAME set directory (RCA Studio II). Any other shape is reported as
        unsupported so the installer refuses it instead of writing the raw dump."""
        if raw is None: return {}
        if not isinstance(raw,dict): return {"supported":False}
        directory=_string(raw.get("directory"),64)
        parts=[];offset=0;names=set()
        valid=(raw.get("contractVersion")==1 and raw.get("kind")=="split_combined_dump"
               and raw.get("target")=="mame_rompath_set_directory"
               and directory==expected_path and re.fullmatch(r"[a-z0-9_]{1,32}",directory) is not None)
        items=raw.get("parts") if isinstance(raw.get("parts"),list) else []
        if not 1<=len(items)<=16: valid=False
        for item in items[:16]:
            if not isinstance(item,dict): valid=False;break
            name=_string(item.get("name"),64);sha1=_string(item.get("sha1"),40).lower()
            size=item.get("sizeBytes")
            if (not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}",name) or name.lower() in names
                    or item.get("offset")!=offset or not isinstance(size,int) or not 0<size<=16*1024*1024
                    or not re.fullmatch(r"[0-9a-f]{40}",sha1)):
                valid=False;break
            names.add(name.lower());parts.append({"name":name,"offset":offset,"size":size,"sha1":sha1})
            offset+=size
        if not valid: return {"supported":False}
        return {"supported":True,"kind":"split_combined_dump","directory":directory,
                "parts":parts,"total_size":offset}

    @staticmethod
    def _system_requirement(item:dict, envelope:dict) -> dict:
        if not isinstance(item,dict):
            raise ValueError("Invalid GameSourceHub system requirement")
        identity=_string(item.get("id"),240)
        title=_string(item.get("title"),500).strip()
        content_type=_string(item.get("contentType"),32)
        if not identity.startswith("sys:") or not title or content_type not in SYSTEM_ASSET_TYPES:
            raise ValueError("Invalid GameSourceHub system requirement")
        hashes=[]
        for raw in (item.get("fileHashes") if isinstance(item.get("fileHashes"),list) else [])[:16]:
            if not isinstance(raw,dict): continue
            algorithm=_string(raw.get("algorithm"),16).lower();value=_string(raw.get("value"),128).lower()
            expected=32 if algorithm=="md5" else 64 if algorithm in ("sha256","sha-256") else 0
            if expected and len(value)==expected and all(c in "0123456789abcdef" for c in value):
                hashes.append({"algorithm":"sha256" if algorithm=="sha-256" else algorithm,
                               "value":value,"verified":raw.get("verified") is True})
        path=_string(item.get("expectedPath"),240)
        if path.startswith("/") or ".." in Path(path).parts: path=""
        install_supported=(envelope.get("supportsSystemAssetInstall") is True
                           and item.get("automaticInstallSupported") is True
                           and item.get("contentVerified") is True)
        return {"id":identity,"title":title,"system":_string(item.get("platform"),96),
                "source_id":_string(item.get("sourceId"),96),
                "emulator":_string(item.get("clientEmulatorId") or item.get("emulator"),96),
                "content_type":content_type,"content_label":content_type.upper(),
                "content_verified":item.get("contentVerified") is True,
                "install_supported":install_supported,
                "regions":_strings(item.get("regions"),16,40),
                "availability":{},"expected_path":path,
                "expected_path_base":_string(item.get("expectedPathBase"),80),
                "assembly":StoreClient._assembly(item.get("assembly"),path),
                "size":_bounded_int(item.get("sizeBytes"),128*1024**3),
                "version":_string(item.get("version"),80),
                "asset_version":_asset_version(item.get("assetVersion")),
                "asset_dates":_asset_dates(item.get("assetDates")),
                "profiled_version":_string(item.get("profiledVersion"),80),
                "file_hashes":hashes,"acquisition":_string(item.get("acquisition"),40),
                "redistribution":_string(item.get("redistribution"),40),
                "required":item.get("required") if isinstance(item.get("required"),bool) else None,
                "optional":item.get("optional") if isinstance(item.get("optional"),bool) else None,
                "requirement_logic":_string(item.get("requirementLogic"),100),
                "note":_string(item.get("note"),500),
                "note_language":_string(item.get("noteLanguage"),8),
                "user_summary":_string(item.get("userSummary"),300),
                "candidate_count":max(0,min(1000,int(item.get("acquisitionCandidateCount") or 0))),
                "download_available":bool(item.get("downloadUnitPath")),
                "automatic_ready_evaluation":item.get("automaticReadyEvaluationSupported") is True}

    def _artwork(self, item: dict) -> dict:
        """Project only explicit media roles proxied by this GameSourceHub origin."""
        aliases = {"portrait":"cover", "grid":"cover", "poster":"cover", "cover":"cover",
                   "background":"hero", "backdrop":"hero", "wide":"hero", "hero":"hero",
                   "banner":"header", "header":"header", "logo":"logo", "icon":"icon"}
        out = {}
        def put(role, raw):
            if isinstance(raw, dict):
                role = raw.get("role") or raw.get("kind") or role
                raw = raw.get("path") or raw.get("url") or raw.get("href")
            slot = aliases.get(str(role or "").lower())
            url = self.absolute_media(raw)
            if slot and url and slot not in out:
                out[slot] = url
        image = item.get("image")
        if isinstance(image, dict): put(image.get("role") or "cover", image)
        for container_name in ("artwork", "media", "images"):
            container = item.get(container_name)
            if isinstance(container, dict):
                for role, raw in list(container.items())[:16]: put(role, raw)
            elif isinstance(container, list):
                for raw in container[:16]:
                    if isinstance(raw, dict): put(raw.get("role") or raw.get("kind"), raw)
        for field, role in (("media_cover_path","cover"),("cover","cover"),
                            ("media_background_path","hero"),("background","hero"),
                            ("hero","hero"),("header","header"),("logo","logo"),("icon","icon")):
            put(role, item.get(field))
        return out

    @staticmethod
    def _artwork_meta(item: dict, artwork: dict) -> dict:
        image = item.get("image") if isinstance(item.get("image"), dict) else {}
        out = {}
        if artwork.get("cover"):
            out["cover"] = {"role":"cover", "provider":_string(image.get("provider"), 80) or "gamesourcehub"}
            for key in ("width", "height"):
                value = image.get(key)
                if isinstance(value, int) and not isinstance(value, bool) and 0 < value <= 100000:
                    out["cover"][key] = value
        container = item.get("artwork") if isinstance(item.get("artwork"), dict) else {}
        declared = container.get("roles") if isinstance(container.get("roles"), dict) else {}
        for kind in artwork:
            out.setdefault(kind, {"role":kind, "provider":"gamesourcehub"})
            source_kind = _string(declared.get(kind), 60).strip().lower()
            if source_kind:
                out[kind]["kind"] = source_kind
            if kind in ("hero", "header"):
                out[kind]["illustration"] = is_illustration(source_kind, artwork[kind])
        return out

    @staticmethod
    def _release(item: dict) -> dict:
        if not isinstance(item, dict) or item.get("content_type", "game") != "game":
            raise ValueError("Invalid GameSourceHub release")
        display_title, raw_title, title_tags, _ = _display_title(item)
        revision=_string(item.get("revision"),80).strip()
        if not revision:
            revision=next((tag for tag in title_tags if re.fullmatch(r"v(?:er(?:sion)?)?\s*[0-9][0-9A-Z._-]*",tag,re.I)),"")
        regions=item.get("regions") if isinstance(item.get("regions"),list) else []
        languages=item.get("languages") if isinstance(item.get("languages"),list) else []
        redundant={str(value).casefold() for value in [*regions,*languages,revision] if value}
        edition_tags=[tag for tag in title_tags if tag.casefold() not in redundant]
        origins=[_string(x,100) for x in item.get("origins",[])[:16] if _string(x,100)]
        identities=[]
        for raw in (item.get("sourceIdentities") if isinstance(item.get("sourceIdentities"),list) else [])[:16]:
            if not isinstance(raw,dict): continue
            identity=_string(raw.get("id"),160).strip();label=_string(raw.get("label"),200).strip()
            if identity.startswith("source:") and label and identity not in {entry["id"] for entry in identities}:
                identities.append({"id":identity,"label":label})
        declared=item.get("sourceIdentity") if isinstance(item.get("sourceIdentity"),dict) else {}
        state=_string(declared.get("state"),16).lower()
        if state not in ("known","multiple","unknown"):
            state="known" if len(identities)==1 else "multiple" if len(identities)>1 else "unknown"
        declared_id=_string(item.get("source_id") or declared.get("id"),160).strip()
        known=next((entry for entry in identities if entry["id"]==declared_id),None)
        source_id=(known["id"] if state=="known" and known else
                   identities[0]["id"] if state=="known" and len(identities)==1 else "")
        source_label=(known["label"] if known else
                      identities[0]["label"] if source_id and len(identities)==1 else
                      ", ".join(re.sub(r"[|_:-]+"," ",origin).strip().title()
                                for origin in origins[:4]))
        selection_required=(state=="multiple" or declared.get("requiresSelection") is True)
        if selection_required:
            source_id=""
        artifact_kind=_string(item.get("artifactKind") or item.get("artifact_kind"),16).lower()
        if artifact_kind not in ("update","dlc") or item.get("supplementalInstallContractVersion")!=1:
            artifact_kind="base"
        labels={"base":"Jeu de base","update":"Mise à jour","dlc":"DLC"}
        return {"id": _string(item.get("release_id"), 240), "kind": artifact_kind,
                "version": revision,"label":labels[artifact_kind],"display_title":display_title,
                "raw_title":raw_title,"edition_tags":edition_tags,
                "source_id":source_id,"source_label":source_label,
                "source_identities":identities,"source_state":state,
                "source_selection_required":selection_required,
                "size": item.get("size_bytes") if isinstance(item.get("size_bytes"), int) else None,
                "url": "", "sha256": "", "regions": regions,
                "languages": languages, "disc": item.get("disc"),
                "disc_number": _release_disc_number(item),
                "disc_set_key": disc_set_key(_string(item.get("title"),300)) if _release_disc_number(item) else "",
                "artifact_count": int(item.get("artifact_count") or 0),
                "direct_artifact_count": int(item.get("direct_artifact_count") or 0),
                "supplemental_artifact_count": max(0,min(1000,int(item.get("supplemental_artifact_count") or 0))),
                "representation": _string(item.get("representation"),80),
                "source_filename_label": _string(item.get("source_filename_label"),240),
                "downloads_path": _string(item.get("downloadsPath"), 400),
                "supplements_path": _string(item.get("supplementsPath"),400),
                "availability": item.get("availability") if isinstance(item.get("availability"), dict) else {}}

    @staticmethod
    def _validate_page(payload: dict, items_required=True):
        if payload.get("schema") != SCHEMA or payload.get("domain") != "rom":
            raise ValueError("Invalid GameSourceHub ROM page")
        if items_required and not isinstance(payload.get("items"), list):
            raise ValueError("Invalid GameSourceHub item list")
