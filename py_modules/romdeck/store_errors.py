"""Readable French messages for GameSourceHub failures shown in the Store.

Only network trouble is "temporarily unavailable"; configuration, compatibility,
catalogue changes and stale selections each get their own instruction, so the
user does not wait for a provider that will never answer differently.
"""
from __future__ import annotations

import re
import socket
from urllib.error import URLError

from .gsh_store import (INDEX_PREPARING_CODES, PreflightContextError, ProviderHTTPError, ProviderPermissionError,
                        ProviderTemporaryError, SnapshotMismatchError)

CATALOG_CHANGED='Le catalogue GameSourceHub a changé depuis l’ouverture de cette fiche : la rouvrir puis recommencer.'
UNAVAILABLE='GameSourceHub est temporairement indisponible{detail}. La bibliothèque locale reste accessible.'
REBUILDING='GameSourceHub reconstruit son catalogue ; réessayez dans quelques secondes. La bibliothèque locale reste accessible.'

_RULES: tuple[tuple[re.Pattern, str], ...] = tuple((re.compile(pattern, re.I), message) for pattern, message in (
    (r'Configure the GameSourceHub URL first',
     'Aucune adresse GameSourceHub n’est configurée : la renseigner dans Paramètres › Store.'),
    (r'must use an HTTPS origin|Use the GameSourceHub origin or ROM Discovery bootstrap URL',
     'Adresse GameSourceHub invalide : indiquer l’adresse HTTPS du serveur dans Paramètres › Store.'),
    (r'not a compatible ROM Discovery store|ROM Discovery contract is incomplete',
     'Le serveur configuré n’est pas un Store ROM GameSourceHub compatible.'),
    (r'does not (advertise|expose)',
     'Cette version de GameSourceHub ne propose pas cette fonction ; rien n’a été modifié.'),
    (r'Select a supported console',
     'Choisir une console avant de parcourir le Store.'),
    (r'snapshot changed|selection changed|source selection changed|absent from the current catalog|Invalid GameSourceHub catalog revision|not bound to the selected artifact|does not match the selected game',
     CATALOG_CHANGED),
    (r'did not apply the requested ROM (filters|sort)',
     'GameSourceHub n’a pas appliqué le filtre ou le tri demandé : réessayer sans ce filtre.'),
    (r'left the configured origin|redirect|Unsafe GameSourceHub|exceeds the safety limit',
     'Réponse GameSourceHub refusée par sécurité (redirection hors du serveur ou taille excessive).'),
    (r'Invalid (game|release|base release|source|selected \w+|supplement|system asset|system asset requirement|Libretro component|payload inspection) (identity|selection|identity scope|revision|path|context)|operation id must be a UUID|requires its exact game|requires a published source|requires its console context',
     'Référence invalide pour GameSourceHub : rouvrir la fiche depuis le Store.'),
    (r'not an installable game',
     'Cette version n’est pas un jeu installable.'),
    (r'Libretro component is absent',
     'Ce core RetroArch n’est plus dans le catalogue GameSourceHub actuel.'),
    (r'Invalid |must be an object|JSONDecodeError|Expecting value',
     'Réponse GameSourceHub illisible ou incompatible avec cette version de ROMDeck.'),
))


def store_error_message(exc: BaseException) -> str:
    if isinstance(exc, (ProviderTemporaryError, ProviderHTTPError)) and getattr(exc, 'provider_code', '') in INDEX_PREPARING_CODES:
        return REBUILDING
    if isinstance(exc, SnapshotMismatchError):
        return CATALOG_CHANGED
    if isinstance(exc, ProviderPermissionError):
        return 'GameSourceHub refuse l’accès à cette ressource ; rien n’a été téléchargé.'
    if isinstance(exc, ProviderHTTPError):
        if exc.status == 404:
            return 'Introuvable dans GameSourceHub (HTTP 404) : l’élément a peut-être été retiré du catalogue.'
        if exc.status in (401, 403):
            return 'GameSourceHub refuse l’accès à cette ressource ; rien n’a été téléchargé.'
        if 400 <= exc.status < 500 and exc.status not in (408, 429):
            return f'GameSourceHub a refusé la requête (HTTP {exc.status}) : rouvrir la fiche puis recommencer.'
        return UNAVAILABLE.format(detail=f' (HTTP {exc.status})')
    if isinstance(exc, (ProviderTemporaryError, PreflightContextError, URLError, socket.timeout,
                        TimeoutError, ConnectionError, OSError)):
        return UNAVAILABLE.format(detail=_http_detail(exc))
    text = str(exc)
    for pattern, message in _RULES:
        if pattern.search(text):
            return message
    return UNAVAILABLE.format(detail=_http_detail(exc))


def _http_detail(exc: BaseException) -> str:
    code = getattr(exc, 'code', None)
    return f' (HTTP {int(code)})' if isinstance(code, int) and 400 <= code <= 599 else ''
