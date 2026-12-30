"""Emulators kept up to date by themselves (30/11/2026).

Two kinds of emulators are ROMDeck's to update, nothing else:

- the official portable builds ROMDeck installed (emulator_install.FLATPAK_ALTERNATIVES, an AppDir carrying ROMDeck's
  marker): the newest *stable* release of the project on GitHub (``/releases/latest``, pre-releases excluded), taken only
  when GitHub publishes the asset's SHA-256 (``digest``). The image is downloaded, checked against that digest, unpacked
  next to the old one, which is kept as a backup and put back if anything fails (emulator_install.install);
- the allowlisted Flathub applications of the user installation (``flatpak --user``), when Flathub's commit differs.

EmuDeck's emulators are EmuDeck's (its own updater); system packages are the system's. RetroArch (libretro buildbot),
Dolphin (dolphin-emu.org) and Ryubing (git.ryujinx.app) publish no digest: since 02/12/2026 (owner) their newer stable
release is still installed, taken from the project's own host over HTTPS, its digest measured (prefetch_unsigned).

Audit (08/12/2026: keep them automatic): the automatic path goes through emulator_safety (previous
version kept until the new one has started once, rollback, 48 h before taking a release without a published digest,
history « Dolphin 2509 → 2512 »); settings « emulators_auto_update » and « emulators_update_frequency ».

Never during a game: the caller (src/emulatorUpdater.ts) waits for no game to run, each emulator is skipped while one
of its processes is alive, and the job itself (Service.emulators_update_all, audit, 07/12/2026) waits before
each emulator while any emulator or ROMDeck game runs, so a game started during the job is never touched. Saves are copied first (emulator_snapshot), as for a manual update."""
from __future__ import annotations

import json
import os
import re
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import unquote
from urllib.request import Request

from .emulator_install import (FLATPAK_ALTERNATIVES, FLATPAK_APPS, PORTABLE_APPS, _app_installed, _flatpak_binary,
                               _flathub_exists, _run_cancelable, _value, _flatpak_version, flatpak_update_command, install,
                               romdeck_appdir_sha)

# Where each portable emulator publishes its stable Linux build (read on GitHub, 30/11/2026).
GITHUB_SOURCES = {
    'ppsspp': ('hrydgard/ppsspp', r'PPSSPP-v[0-9.]+-anylinux-x86_64\.AppImage'),
    'pcsx2': ('PCSX2/pcsx2', r'pcsx2-v[0-9.]+-linux-appimage-x64-Qt\.AppImage'),
    'azahar': ('azahar-emu/azahar', r'azahar\.AppImage'),
    'mgba': ('mgba-emu/mgba', r'mGBA-[0-9.]+-appimage-x64\.appimage'),
    'cemu': ('cemu-project/Cemu', r'Cemu-[0-9.]+-x86_64\.AppImage'),
    'xemu': ('xemu-project/xemu', r'xemu-[0-9.]+-x86_64\.AppImage'),
    'flycast': ('flyinghead/flycast', r'flycast-x86_64(?:-[0-9.]+)?\.AppImage'),
    'melonDS': ('melonDS-emu/melonDS', r'melonDS-[0-9.]+-appimage-x86_64\.zip'),
    'gopher64': ('gopher64/gopher64', r'gopher64-linux-x86_64'),
    # 01/12/2026: installed from their latest release (emulator_install « latest »), or updated when pinned before.
    'duckstation': ('stenzek/duckstation', r'DuckStation-x64\.AppImage'),
    'rpcs3': ('RPCS3/rpcs3-binaries-linux', r'rpcs3-v[0-9.]+-[0-9]+-[0-9a-f]+_linux64\.AppImage'),
    'rmg': ('Rosalie241/RMG', r'RMG-Portable-Linux64-v[0-9.]+\.AppImage'),
    'amiberry': ('BlitterStudio/amiberry', r'Amiberry-[0-9.]+-x86_64\.AppImage'),
    # test machine, 01/12/2026: Mesen 2.1.1 (SourMesen) crashed on every NES game (« std::bad_cast »); Mesen Community Edition,
    # the build EmuDeck ships, runs them. Same asset name, published with its SHA-256 by nesdev-org.
    'mesen': ('nesdev-org/MesenCE', r'Mesen_[0-9.]+_Linux_x64\.zip'),
    'vita3k': ('Vita3K/Vita3K-builds', r'Vita3K-x86_64\.AppImage'),
    'xenia': ('xenia-canary/xenia-canary-releases', r'xenia_canary_linux\.tar_?\.xz'),
    'dosbox-staging': ('dosbox-staging/dosbox-staging', r'dosbox-staging-linux-x86_64-v[0-9.]+\.tar\.xz'),
    # Lichii BC-250 publishes its digest; puNES 0.111 has none (uploaded before GitHub published digests), its next
    # release will: until then the check says so and keeps ROMDeck's pinned 0.111.
    # openMSX: data folder and home told by ROMDeck's AppRun (test machine, 01/12/2026, its launch log).
    'openmsx': ('openMSX/openMSX', r'openmsx-[0-9.]+-linux-x86_64-bin\.zip'),
    'lichii': ('lethevimlet/lichii-bc250', r'lichii-bc250-v[0-9]+-linux-x86_64\.tar\.gz'),
    'punes': ('punesemu/puNES', r'puNES-[0-9.]+-x86_64\.AppImage'),
    'atari800': ('atari800/atari800', r'Atari800-[0-9.]+-x86_64\.AppImage'),
}
# Sources without a published digest: their newest stable version is only shown, ROMDeck brings it (01/12/2026).
NOTICE_SOURCES = {
    'dolphin-emu': 'https://dolphin-emu.org/update/latest/beta',
    'retroarch': 'https://buildbot.libretro.com/stable/',
    'ryujinx': 'https://git.ryujinx.app/api/v1/repos/projects/Ryubing/releases?limit=1',
    # 02/12/2026: Eden's stable releases (its forge publishes no digest); only one published after the installed build
    # is taken, never an older stable over a newer nightly (portable_plan).
    'eden': 'https://git.eden-emu.dev/api/v1/repos/eden-emu/eden/releases?limit=5',
}
# RPCS3 publishes a build nearly every day (~84 MB): updated at most once a week.
SLOW_UPDATES = {'rpcs3': 7 * 86400}
# Releases whose tag moves (DuckStation's « latest »): the version shown is the publication date.
MOVING_TAGS = {'latest', 'nightly', 'continuous', 'preview'}
API = 'https://api.github.com/repos/{repo}/releases/latest'
DOWNLOAD = re.compile(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/releases/download/[^/\s]{1,80}/[^/\s]{1,160}')
MAX_JSON = 2 * 1024 * 1024
MAX_IMAGE = 1024 * 1024 * 1024
CACHE_SECONDS = 6 * 3600
# Free space kept before an automatic update (test machine, 30/11/2026: 4.7 GB free on a full disk). A portable image is
# downloaded, then unpacked next to the old one kept as a backup: four times its size. Flathub's download is not
# announced beforehand: 2 GiB.
MARGIN = 256 * 1024 * 1024
FLATPAK_FREE = 2 * 1024 * 1024 * 1024


def _free(home: Path) -> int:
    try:
        return shutil.disk_usage(Path(home)).free
    except OSError:
        return 0
_cache: dict[str, tuple[float, dict]] = {}
_lock = threading.Lock()
# 19/12/2026: GitHub's API allows 60 calls an hour without an account. The newest tag is read first from the web
# page's redirect (HEAD …/releases/latest → …/releases/tag/<tag>), which costs no API call; the API is asked only when the
# tag changed, with the last ETag (an unchanged answer, 304, is not counted either). Per adapter: tag, ETag, release.
_seen: dict[str, dict] = {}
LATEST_PAGE = 'https://github.com/{repo}/releases/latest'


def _latest_tag(repo: str, opener) -> str:
    """The tag GitHub's « latest release » page redirects to ('' when unreadable). No API call."""
    try:
        request = Request(LATEST_PAGE.format(repo=repo), method='HEAD', headers={'User-Agent': 'ROMDeck-emulator-updates'})
        with opener(request, timeout=15) as response:
            final = response.geturl() if hasattr(response, 'geturl') else ''
    except Exception:
        return ''
    match = re.search(r'/releases/tag/([^/?#\s]{1,80})$', str(final or ''))
    return unquote(match.group(1)) if match else ''


def latest_release(adapter: str, opener=None, clock=time.monotonic) -> dict:
    """The newest stable release's Linux image: version, url, size, sha256 ('' when GitHub publishes no digest)."""
    repo, pattern = GITHUB_SOURCES[adapter]
    with _lock:
        cached = _cache.get(adapter)
        if cached and clock() - cached[0] < CACHE_SECONDS:
            return dict(cached[1])
    if opener is None:
        from .netconnect import opener as net_opener
        opener = net_opener().open
    seen = _seen.get(adapter)
    tag_now = _latest_tag(repo, opener) if seen else ''
    if seen and tag_now and tag_now == seen.get('tag') and tag_now.lower() not in MOVING_TAGS:
        with _lock: _cache[adapter] = (clock(), dict(seen['release']))
        return dict(seen['release'])
    headers = {'User-Agent': 'ROMDeck-emulator-updates', 'Accept': 'application/vnd.github+json'}
    if seen and seen.get('etag'): headers['If-None-Match'] = seen['etag']
    request = Request(API.format(repo=repo), headers=headers)
    try:
        with opener(request, timeout=15) as response:
            raw = response.read(MAX_JSON + 1)
            etag = str((getattr(response, 'headers', None) or {}).get('ETag') or '') if hasattr(response, 'headers') else ''
    except HTTPError as error:
        if error.code == 304 and seen:
            with _lock: _cache[adapter] = (clock(), dict(seen['release']))
            return dict(seen['release'])
        raise
    if len(raw) > MAX_JSON:
        raise ValueError('Réponse GitHub trop grande')
    data = json.loads(raw.decode('utf-8', 'replace'))
    if not isinstance(data, dict) or data.get('draft') or data.get('prerelease'):
        raise ValueError('Aucune version stable publiée')
    asset = next((item for item in data.get('assets') or [] if isinstance(item, dict)
                  and re.fullmatch(pattern, str(item.get('name') or ''))), None)
    if asset is None:
        raise ValueError('Version Linux absente de la dernière version publiée')
    url = str(asset.get('browser_download_url') or '')
    size = asset.get('size')
    digest = str(asset.get('digest') or '')
    if not DOWNLOAD.fullmatch(url) or not isinstance(size, int) or not 1024 * 1024 < size <= MAX_IMAGE:
        raise ValueError('Fichier publié inattendu')
    sha = digest[7:] if re.fullmatch(r'sha256:[0-9a-f]{64}', digest) else ''
    tag = str(data.get('tag_name') or '')
    version = (str(data.get('published_at') or '')[:10] if tag.lower() in MOVING_TAGS
               else (str(data.get('name') or '') if tag.startswith('build-') and data.get('name') else tag).lstrip('vV'))
    if tag.startswith('RELEASE_'):
        version = tag[8:].replace('_', '.')
    if tag.startswith('ATARI800_'):
        version = tag[9:].replace('_', '.')
    if tag.startswith('build-'):
        found = re.search(r'v?([0-9]+\.[0-9]+\.[0-9]+-[0-9]+)', str(asset.get('name') or ''))
        version = found.group(1) if found else version
    result = {'version': version[:40], 'url': url, 'size': size, 'sha256': sha,
              'name': str(asset.get('name'))[:160]}
    with _lock:
        _cache[adapter] = (clock(), result)
        _seen[adapter] = {'tag': tag, 'etag': etag, 'release': dict(result)}
    return dict(result)


def upstream_release(adapter: str, opener=None, clock=time.monotonic) -> dict:
    """The newest stable release of a source without digests: version, url and size (0 when unknown); {} when unreadable.

    02/12/2026: « pour retroarch, dolphin et ryubing faut pouvoir les maj aussi même sans signature ». The file
    comes only from the project's own host over HTTPS (the manifest's allowed_hosts), at the address its own release
    listing gives; ROMDeck measures its digest and keeps it as that version's reference (apply)."""
    key = 'notice:' + adapter
    with _lock:
        cached = _cache.get(key)
        if cached and clock() - cached[0] < CACHE_SECONDS:
            return dict(cached[1])
    if opener is None:
        from .netconnect import opener as net_opener
        opener = net_opener().open
    request = Request(NOTICE_SOURCES[adapter], headers={'User-Agent': 'ROMDeck-emulator-updates'})
    try:
        with opener(request, timeout=15) as response:
            raw = response.read(MAX_JSON + 1)[:MAX_JSON].decode('utf-8', 'replace')
    except (OSError, ValueError):
        return {}
    release = {}
    if adapter == 'dolphin-emu':
        try:
            data = json.loads(raw)
            version = str(data.get('shortrev') or '')
            urls = [str(item.get('url') or '') for item in data.get('artifacts') or [] if isinstance(item, dict)]
        except (ValueError, AttributeError, TypeError):
            version, urls = '', []
        if re.fullmatch(r'[0-9]{4}[a-z]?', version):
            wanted = f'https://dl.dolphin-emu.org/releases/{version}/dolphin-{version}-x64.AppImage'
            release = {'version': version, 'url': wanted if wanted in urls else '', 'size': 0}
    elif adapter == 'ryujinx':
        try:
            item = next(entry for entry in json.loads(raw) if isinstance(entry, dict) and not entry.get('prerelease'))
            version = str(item.get('tag_name') or '')
            asset = next((entry for entry in item.get('assets') or [] if isinstance(entry, dict)
                          and entry.get('name') == f'ryujinx-{version}-x64.AppImage'), {})
        except (ValueError, AttributeError, TypeError, StopIteration):
            version, asset = '', {}
        if re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version):
            url = str(asset.get('browser_download_url') or '')
            wanted = f'https://git.ryujinx.app/projects/Ryubing/releases/download/{version}/ryujinx-{version}-x64.AppImage'
            size = asset.get('size') if isinstance(asset.get('size'), int) else 0
            release = {'version': version, 'url': url if url == wanted else '', 'size': size}
            try:
                # its age decides when the automatic path may take it (emulator_safety.automatic_rows).
                published = int(datetime.fromisoformat(str(item.get('published_at') or '').replace('Z', '+00:00')).timestamp())
            except (ValueError, TypeError):
                published = 0
            if published:
                release['published'] = published
    elif adapter == 'eden':
        try:
            item = next(entry for entry in json.loads(raw) if isinstance(entry, dict) and not entry.get('prerelease'))
            tag = str(item.get('tag_name') or '')
            published = int(datetime.fromisoformat(str(item.get('published_at') or '')).timestamp())
        except (ValueError, AttributeError, TypeError, StopIteration):
            tag, published = '', 0
        if re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+', tag) and published:
            name = f'Eden-Linux-{tag}-amd64-gcc-standard.AppImage'
            listed = {str(entry.get('name') or ''): str(entry.get('browser_download_url') or '')
                      for entry in item.get('assets') or [] if isinstance(entry, dict)}
            wanted = f'https://stable.eden-emu.dev/{tag}/{name}'
            release = {'version': tag[1:], 'url': wanted if listed.get(name) == wanted else '', 'size': 0,
                       'published': published}
    else:
        found = sorted({tuple(int(part) for part in value.split('.'))
                        for value in re.findall(r'/stable/([0-9]+\.[0-9]+\.[0-9]+)/', raw)})
        if found:
            version = '.'.join(str(part) for part in found[-1])
            release = {'version': version, 'size': 0,
                       'url': f'https://buildbot.libretro.com/stable/{version}/linux/x86_64/RetroArch.7z'}
    with _lock:
        _cache[key] = (clock(), release)
    return dict(release)


def upstream_version(adapter: str, opener=None, clock=time.monotonic) -> str:
    """The newest stable version published by a source without digests ('' when unreadable)."""
    return str(upstream_release(adapter, opener, clock).get('version') or '')


def clear_cache():
    with _lock:
        _cache.clear()


def _appdir(home: Path, manifest: dict) -> Path:
    return Path(home).resolve() / 'Applications' / manifest['appdir']


def _record(home: Path, manifest: dict) -> Path:
    return _appdir(home, manifest) / '.romdeck-portable.json'


def installed_version(home: Path, adapter: str) -> dict | None:
    """The ROMDeck portable build of this emulator found on the console: its image digest and version."""
    manifest = PORTABLE_APPS[adapter]
    sha = romdeck_appdir_sha(_appdir(home, manifest), manifest['frontend'])
    if not sha:
        return None
    version = manifest.get('version', '') if sha == manifest.get('sha256') else ''
    built_at = int(manifest.get('built_at') or 0) if sha == manifest.get('sha256') else 0
    at = 0
    try:
        record = json.loads(_record(home, manifest).read_text(encoding='utf-8'))
        if isinstance(record, dict) and record.get('sha256') == sha:
            version = str(record.get('version') or version)[:40]
            at = int(record.get('at') or 0)
            built_at = int(record.get('built_at') or built_at)
    except (OSError, ValueError, TypeError):
        pass
    return {'sha256': sha, 'version': version, 'at': at, 'built_at': built_at}


def write_record(home: Path, manifest: dict) -> None:
    """Which version a ROMDeck AppDir holds (its marker only has the image's digest)."""
    record = _record(home, manifest)
    temporary = record.with_name(record.name + '.tmp')
    temporary.write_text(json.dumps({'version': manifest.get('version', ''), 'sha256': manifest['sha256'],
                                     'url': manifest.get('url', ''), 'at': int(time.time()),
                                     'built_at': int(manifest.get('built_at') or 0)}), encoding='utf-8')
    os.replace(temporary, record)


def _running(path: Path, proc_root=Path('/proc')) -> bool:
    """A process whose executable lies in this AppDir (the emulator is in use)."""
    root = str(path.resolve())
    try:
        entries = list(Path(proc_root).iterdir())
    except OSError:
        return False
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            exe = os.readlink(entry / 'exe')
        except OSError:
            continue
        if exe == root or exe.startswith(root + '/'):
            return True
    return False


def dynamic_manifest(manifest: dict, latest: dict, previous: tuple = ()) -> dict:
    """The manifest of a release read on GitHub, checked like a pinned one (emulator_install.install)."""
    dynamic = {**manifest, 'version': latest['version'], 'url': latest['url'], 'size': latest['size'],
               'sha256': latest['sha256'], 'previous_sha256': tuple(previous),
               'variant': f"x86_64, {latest['version']} (dernière version publiée)"}
    dynamic.pop('latest', None)
    if manifest.get('archive') in ('zip-appimage', 'zip-binary'):
        # GitHub's digest is the ZIP's: the image inside is measured when it is taken out (emulator_install).
        dynamic.update(archive_sha256=latest['sha256'], archive_size=latest['size'], sha256=None, size=None)
    elif manifest.get('archive') not in ('binary', 'tar.xz', 'tar.xz-tree', 'zip-tree', 'tar.gz-tree'):
        dynamic.pop('archive', None)
    return dynamic


def resolve_latest(adapter: str, opener=None) -> dict:
    """For a first install of a « latest » portable emulator: the newest stable release, only with a published digest."""
    latest = latest_release(adapter, opener)
    if not latest['sha256']:
        raise ValueError('Dernière version sans empreinte publiée')
    return dynamic_manifest(PORTABLE_APPS[adapter], latest)


def portable_plan(adapter: str, home: Path, opener=None, proc_root=Path('/proc')) -> dict:
    manifest = PORTABLE_APPS[adapter]
    row = {'adapter': adapter, 'label': manifest['label'], 'kind': 'portable', 'update_available': False,
           'allowed': False, 'reason': ''}
    current = installed_version(home, adapter)
    if current is None:
        return {**row, 'installed': False}
    row.update(installed=True, installed_version=current['version'])
    if adapter not in GITHUB_SOURCES:
        if adapter not in NOTICE_SOURCES:
            return {**row, 'reason': 'Mise à jour avec ROMDeck'}
        release = upstream_release(adapter, opener)
        newer = str(release.get('version') or '')
        if not newer:
            return {**row, 'reason': 'Dernière version illisible'}
        row['latest_version'] = newer
        if newer == current['version']:
            return {**row, 'reason': 'À jour'}
        if release.get('published') and release['published'] <= current.get('built_at', 0):
            return {**row, 'reason': f'À jour (la version installée est plus récente que la {newer})'}
        row['update_available'] = True
        if not release.get('url'):
            return {**row, 'reason': f'Version {newer} publiée sans fichier Linux attendu : non installée'}
        if _running(_appdir(home, manifest), proc_root):
            return {**row, 'reason': 'Émulateur en cours d’utilisation'}
        need = 4 * max(int(release.get('size') or 0), int(manifest.get('archive_size') or manifest.get('size') or 0))
        if _free(home) < need + MARGIN:
            return {**row, 'reason': 'Espace disque insuffisant pour la mise à jour'}
        return {**row, 'allowed': True, '_unsigned': release, '_previous': current,
                'reason': 'Source sans empreinte publiée : fichier pris sur le site officiel, empreinte mesurée par ROMDeck'}
    try:
        latest = latest_release(adapter, opener)
    except (OSError, ValueError) as error:
        return {**row, 'reason': f'Dernière version illisible ({type(error).__name__})'}
    row['latest_version'] = latest['version']
    if latest['sha256'] == current['sha256'] or (latest['version'] and latest['version'] == current['version']):
        return {**row, 'reason': 'À jour'}
    pause = SLOW_UPDATES.get(adapter)
    if pause and time.time() - current.get('at', 0) < pause:
        return {**row, 'reason': 'Mise à jour hebdomadaire : la prochaine sera proposée plus tard'}
    row['update_available'] = True
    if not latest['sha256']:
        return {**row, 'reason': 'Nouvelle version sans empreinte publiée : non installée automatiquement'}
    if _running(_appdir(home, manifest), proc_root):
        return {**row, 'reason': 'Émulateur en cours d’utilisation'}
    if _free(home) < 4 * latest['size'] + MARGIN:
        return {**row, 'reason': 'Espace disque insuffisant pour la mise à jour'}
    dynamic = dynamic_manifest(manifest, latest, (current['sha256'],))
    return {**row, 'allowed': True, '_manifest': dynamic, '_previous': current}


MAGIC = {'7z-appimage': b"7z\xbc\xaf\x27\x1c"}   # RetroArch.7z; the others are AppImages (ELF)


def prefetch_unsigned(adapter: str, release: dict, previous: dict, home: Path, cancel, progress) -> dict:
    """Download a release of a source without digests from its own host, check what can be checked, and return the
    manifest that install() then verifies like any other: the measured digest stands for the published one.

    Checked: HTTPS to the manifest's allowed hosts only (download_file), the size the forge announces (Ryubing), a size
    within bounds, the file type (ELF AppImage, 7z for RetroArch). Not checkable: the bytes themselves."""
    base = PORTABLE_APPS[adapter]
    folder = Path(home).resolve() / 'Applications'
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f'.romdeck-update-{adapter}'
    if target.is_symlink():
        raise ValueError('Téléchargement de mise à jour invalide')
    from .download import download_file
    from .emulator_install import _sha256
    progress(8, 'emulator-download', 2, f"Téléchargement de {base['label']} {release['version']} (site officiel)")
    try:
        download_file(release['url'], target, list(base['allowed_hosts']), '', cancel, progress)
        size = target.stat().st_size
        if release.get('size') and size != release['size']:
            raise ValueError(f"{base['label']} : taille différente de celle annoncée par la source")
        if not 1024 * 1024 < size <= MAX_IMAGE:
            raise ValueError(f"{base['label']} : fichier téléchargé de taille inattendue")
        with target.open('rb') as stream:
            header = stream.read(6)
        expected = MAGIC.get(base.get('archive'), b'\x7fELF')
        if header[:len(expected)] != expected:
            raise ValueError(f"{base['label']} : le fichier téléchargé n’est pas du type attendu")
        digest = _sha256(target)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    manifest = {**base, 'version': release['version'], 'url': release['url'], 'previous_sha256': (previous['sha256'],),
                'variant': f"x86_64, {release['version']} (empreinte mesurée par ROMDeck)", '_prefetched': str(target),
                'built_at': int(release.get('published') or 0)}
    manifest.pop('latest', None)
    if base.get('archive') == '7z-appimage':
        # The image inside is measured when it is taken out (emulator_install.install).
        manifest.update(archive_sha256=digest, archive_size=size, sha256=None, size=None)
    else:
        manifest.update(sha256=digest, size=size)
    return manifest


def playing_emulator(table) -> str:
    """The adapter of an emulator that runs now (a game in progress), '' when none does.

    table: decklink.process_table() rows (resolved executable, basename, arguments). An emulator is recognised by its
    program name or by the AppDir it runs from (« PPSSPP.AppDir/AppRun »), matched whole against EMULATOR_ALIASES, never
    as a substring (« ares » is in many names). ROMDeck's own launcher is not a game."""
    from .emulators import EMULATOR_ALIASES
    names = {}
    for adapter, aliases in EMULATOR_ALIASES.items():
        for alias in aliases:
            names.setdefault(alias.lower(), adapter)
    for executable, name, _arguments in table or ():
        lowered = str(name or '').lower()
        if 'romdeck' in lowered:
            continue
        tokens = {lowered, lowered.split('.', 1)[0]}
        tokens.update(part.lower()[:-len('.appdir')] for part in Path(str(executable or '')).parts
                      if part.lower().endswith('.appdir'))
        for token in tokens:
            if token in names:
                return names[token]
    return ''


def flatpak_plans(home: Path, proc_running=None) -> list[dict]:
    """Allowlisted Flathub emulators of the user installation whose Flathub commit differs."""
    flatpak = _flatpak_binary()
    if not flatpak or not _flathub_exists(flatpak, Path(home)):
        return []
    if proc_running is None:
        from .runtime_process import flatpak_app_running as proc_running
    rows = []
    for adapter, app_ids in FLATPAK_APPS.items():
        for app_id in app_ids[:1]:
            if not _app_installed(flatpak, app_id, Path(home)):
                continue
            installed = _value([flatpak, '--user', 'info', '--show-commit', app_id], Path(home))
            latest = _value([flatpak, '--user', 'remote-info', '--show-commit', 'flathub', app_id], Path(home))
            row = {'adapter': adapter, 'label': app_id, 'kind': 'flatpak', 'app_id': app_id, 'installed': True,
                   'installed_version': _flatpak_version(flatpak, app_id, Path(home)),
                   'update_available': bool(installed and latest and installed != latest), 'allowed': False, 'reason': ''}
            if not row['update_available']:
                row['reason'] = 'À jour' if installed and latest else 'Commits Flathub illisibles'
            elif proc_running(app_id):
                row['reason'] = 'Émulateur en cours d’utilisation'
            elif _free(home) < FLATPAK_FREE:
                row['reason'] = 'Espace disque insuffisant pour la mise à jour'
            else:
                row.update(allowed=True, _plan={'adapter': adapter, 'app_id': app_id, 'latest_commit': latest,
                                                 'installed_commit': installed, '_flatpak': flatpak})
            rows.append(row)
    return rows


def check(home: Path, opener=None) -> list[dict]:
    """Every emulator ROMDeck keeps up to date, with what an update would do (nothing installed here)."""
    rows = [portable_plan(adapter, home, opener) for adapter in PORTABLE_APPS]
    rows = [row for row in rows if row.get('installed')]
    return rows + flatpak_plans(home)


def public(rows: list[dict]) -> list[dict]:
    return [{key: value for key, value in row.items() if not key.startswith('_')} for row in rows]


def apply(row: dict, home: Path, cancel, progress) -> dict:
    """Update one emulator from a row of check(): the portable image, or the Flatpak."""
    if row.get('kind') == 'portable' and row.get('_unsigned'):
        manifest = prefetch_unsigned(row['adapter'], row['_unsigned'], row['_previous'], home, cancel, progress)
        plan = {'backend': 'appimage', 'system': _any_system(row['adapter']), 'adapter': row['adapter'],
                'app_id': manifest['app_id'], 'url': manifest['url'], 'sha256': manifest['sha256'],
                'size': manifest['size'],
                'target': str(Path(home).resolve() / 'Applications' / manifest['filename'])}
        try:
            result = install(plan, home, cancel, progress, manifest_override=manifest)
        finally:
            Path(manifest['_prefetched']).unlink(missing_ok=True)
        write_record(home, manifest)
        return {'adapter': row['adapter'], 'version': manifest['version'], 'previous': row['_previous']['version'],
                'kind': 'portable', 'runtime': result.get('runtime'), 'unsigned': True, **_kept(row, manifest, result)}
    if row.get('kind') == 'portable':
        manifest = row['_manifest']
        plan = {'backend': 'appimage', 'system': _any_system(row['adapter']), 'adapter': row['adapter'],
                'app_id': manifest['app_id'], 'url': manifest['url'], 'sha256': manifest['sha256'],
                'size': manifest['size'],
                'target': str(Path(home).resolve() / 'Applications' / manifest['filename'])}
        result = install(plan, home, cancel, progress, manifest_override=manifest)
        write_record(home, manifest)
        return {'adapter': row['adapter'], 'version': manifest['version'], 'previous': row['_previous']['version'],
                'kind': 'portable', 'runtime': result.get('runtime'), **_kept(row, manifest, result)}
    plan = row['_plan']
    flatpak, app_id, expected = plan['_flatpak'], plan['app_id'], plan['latest_commit']
    if flatpak != _flatpak_binary() or app_id not in FLATPAK_APPS.get(plan['adapter'], ()):
        raise ValueError("Mise à jour d'émulateur invalide")
    latest = _value([flatpak, '--user', 'remote-info', '--show-commit', 'flathub', app_id], Path(home))
    if latest != expected:
        raise ValueError("Flathub a changé depuis la vérification ; revérifiez")
    progress(15, 'emulator-update-download', 5, f'Mise à jour de {app_id} depuis Flathub')
    # 25/12/2026: pinned to the commit checked above; the previous commit is recorded so that
    # emulator_safety.rollback can put it back from Flathub.
    _run_cancelable(flatpak_update_command(flatpak, app_id, expected), Path(home), cancel)
    if _value([flatpak, '--user', 'info', '--show-commit', app_id], Path(home)) != expected:
        raise RuntimeError("Flatpak n'a pas confirmé le commit attendu")
    return {'adapter': row['adapter'], 'kind': 'flatpak', 'app_id': app_id,
            'previous_commit': str(plan.get('installed_commit') or ''), 'installed_commit': expected,
            'previous': str(row.get('installed_version') or ''), 'version': _flatpak_version(flatpak, app_id, Path(home))}


def _kept(row: dict, manifest: dict, result: dict) -> dict:
    """What emulator_safety needs to keep the previous version until the new one has started once: both
    digests and the backup of the previous image (emulator_install moved it to ROMDeck's backups)."""
    return {'sha256': str(manifest.get('sha256') or ''), 'previous_sha256': str(row['_previous'].get('sha256') or ''),
            'image_backup': str(result.get('previous_source_backup') or '')}


def _any_system(adapter: str) -> str:
    from .systems import SYSTEMS
    return next(system.id for system in SYSTEMS.values() if adapter in system.emulator_candidates)
