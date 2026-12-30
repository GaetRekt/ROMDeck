"""Emulator settings managed from ROMDeck, entirely with the controller (24/11/2026: « faudrait pouvoir
configurer / gérer les conf des émulateurs depuis romdeck, 100 % à la manette »).

Each emulator has a short schema: its own settings file, and for each setting the section, the key and the values
the player cycles through with A. Nothing is typed. A change is previewed (old → new), confirmed, written only while
the emulator is closed, after a copy of the file in ROMDeck's data (« emulator-settings-backups »); every other line
of the file is kept as it is. « Rétablir » puts back the copy taken before ROMDeck's first change.

Keys and values were read from the files of the emulators installed on the test machine (24/11/2026): PCSX2 2.x
(PCSX2.ini), Dolphin 2509 (GFX.ini, created empty by Dolphin), PPSSPP 1.20 (ppsspp.ini), DuckStation (settings.ini),
Azahar 2123 (qt-config.ini, Qt « key\\default » pairs).
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import time
from pathlib import Path

ON_OFF = (('false', 'Non'), ('true', 'Oui'))
ON_OFF_CAP = (('False', 'Non'), ('True', 'Oui'))

# Console review, 12/12/2026, point 18: « 2× (960p) » for Dolphin pushed 2× on a 1080p television, where Dolphin itself
# advises 3×. Each emulator's own native height: Dolphin's 528-line picture (EFB 640 × 528), PCSX2's 448 lines (most NTSC
# PS2 games), PPSSPP's 272. The page marks the first scale that reaches the screen's height (NATIVE_HEIGHTS, nativeHeight).
NATIVE_HEIGHTS = {'pcsx2': 448, 'dolphin-emu': 528, 'ppsspp': 272}


def _scales(native: int):
    return tuple((str(n), f'{n}× ({n * native}p)' if n > 1 else f'1× (native, {native}p)') for n in (1, 2, 3, 4, 5, 6))


# (id, label, file key, section, key, choices) — choices: (value written, label shown).
SCHEMAS = {
    'pcsx2': {
        'label': 'PCSX2', 'files': {'main': '.var/app/net.pcsx2.PCSX2/config/PCSX2/inis/PCSX2.ini'}, 'style': 'ini',
        'settings': (
            ('resolution', 'Résolution interne', 'main', 'EmuCore/GS', 'upscale_multiplier', _scales(NATIVE_HEIGHTS['pcsx2'])),
            ('aspect', 'Forme de l’image', 'main', 'EmuCore/GS', 'AspectRatio',
             (('Auto 4:3/3:2', 'Automatique'), ('4:3', '4:3'), ('16:9', '16:9'), ('Stretch', 'Étirée'))),
            ('fps', 'Images par seconde à l’écran', 'main', 'EmuCore/GS', 'OsdShowFPS', ON_OFF),
            ('vsync', 'Synchronisation verticale', 'main', 'EmuCore/GS', 'VsyncEnable', ON_OFF),
            ('fullscreen', 'Démarrer en plein écran', 'main', 'UI', 'StartFullscreen', ON_OFF),
            # Review (24/11/2026): widescreen correction and renderer; keys read in the test machine's PCSX2.ini.
            ('widescreen', 'Correctifs grand écran (16:9)', 'main', 'EmuCore', 'EnableWideScreenPatches', ON_OFF),
            ('renderer', 'Moteur de rendu', 'main', 'EmuCore/GS', 'Renderer',
             (('-1', 'Automatique'), ('14', 'Vulkan'), ('12', 'OpenGL'), ('13', 'Logiciel'))),
        )},
    'dolphin-emu': {
        'label': 'Dolphin', 'files': {'gfx': '.var/app/org.DolphinEmu.dolphin-emu/config/dolphin-emu/GFX.ini'}, 'style': 'ini',
        'settings': (
            ('resolution', 'Résolution interne', 'gfx', 'Settings', 'InternalResolution', _scales(NATIVE_HEIGHTS['dolphin-emu'])),
            ('aspect', 'Forme de l’image', 'gfx', 'Settings', 'AspectRatio',
             (('0', 'Automatique'), ('2', '4:3'), ('1', '16:9'), ('3', 'Étirée'))),
            ('fps', 'Images par seconde à l’écran', 'gfx', 'Settings', 'ShowFPS', ON_OFF_CAP),
        )},
    'ppsspp': {
        'label': 'PPSSPP', 'files': {'main': '.var/app/org.ppsspp.PPSSPP/config/ppsspp/PSP/SYSTEM/ppsspp.ini'}, 'style': 'ini',
        'settings': (
            ('resolution', 'Résolution interne', 'main', 'Graphics', 'InternalResolution',
             (('0', 'Automatique'),) + tuple((str(n), f'{n}× ({n * NATIVE_HEIGHTS["ppsspp"]}p)') for n in (1, 2, 3, 4, 5, 6))),
            ('filter', 'Filtrage des textures', 'main', 'Graphics', 'TextureFiltering',
             (('1', 'Automatique'), ('2', 'Plus proche'), ('3', 'Linéaire'))),
            ('frameskip', 'Saut d’images', 'main', 'Graphics', 'FrameSkip', tuple((str(n), str(n) if n else 'Aucun') for n in range(0, 4))),
            ('fps', 'Images par seconde à l’écran', 'main', 'Graphics', 'iShowStatusFlags', (('0', 'Non'), ('2', 'Oui'))),
            ('fullscreen', 'Plein écran', 'main', 'Graphics', 'FullScreen', ON_OFF_CAP),
        )},
    'duckstation': {
        'label': 'DuckStation', 'files': {'main': '.local/share/duckstation/settings.ini'}, 'style': 'ini',
        'settings': (
            ('resolution', 'Résolution interne', 'main', 'GPU', 'ResolutionScale',
             tuple((str(n), f'{n}× ({n * 240}p)' if n > 1 else '1× (native)') for n in (1, 2, 3, 4, 5, 6, 8))),
            ('aspect', 'Forme de l’image', 'main', 'Display', 'AspectRatio',
             (('Auto (Game Native)', 'Automatique'), ('4:3', '4:3'), ('16:9', '16:9'))),
            ('pgxp', 'Géométrie précise (PGXP)', 'main', 'GPU', 'PGXPEnable', ON_OFF),
            ('filter', 'Filtrage des textures', 'main', 'GPU', 'TextureFilter', (('Nearest', 'Plus proche'), ('Bilinear', 'Bilinéaire'))),
            ('fps', 'Images par seconde à l’écran', 'main', 'Display', 'ShowFPS', ON_OFF),
            ('widescreen', 'Correctif grand écran (16:9)', 'main', 'GPU', 'WidescreenHack', ON_OFF),
            ('vsync', 'Synchronisation verticale', 'main', 'Display', 'VSync', ON_OFF),
            ('renderer', 'Moteur de rendu', 'main', 'GPU', 'Renderer',
             (('Automatic', 'Automatique'), ('Vulkan', 'Vulkan'), ('OpenGL', 'OpenGL'), ('Software', 'Logiciel'))),
        )},
    # Eden v0.2.1, src/common/settings_enums.h (read on 24/11/2026): ResolutionSetup starts at
    # 0.25× — 1× is 3, not 2 as in yuzu; test machine's qt-config.ini holds 3 as its default. Only the scale is exposed (the
    # other enums were not re-read at v0.2.1).
    'eden': {
        'label': 'Eden', 'files': {'main': '.config/eden/qt-config.ini'}, 'style': 'qt',
        'settings': (
            ('resolution', 'Résolution interne', 'main', 'Renderer', 'resolution_setup',
             (('3', '1× (720p/1080p)'), ('5', '1,5×'), ('6', '2×'), ('7', '3×'), ('8', '4×'), ('1', '0,5×'), ('2', '0,75×'))),
            # Review: handheld / docked; [System] use_docked_mode (1 = docked, Eden's default on the test machine).
            ('docked', 'Mode de la console', 'main', 'System', 'use_docked_mode', (('1', 'Salon (dock)'), ('0', 'Portable'))),
        )},
    # Flycast 2.x emu.cfg: keys read in the installed binary (rend.Resolution, rend.WideScreen, rend.ShowFPS…, test machine
    # 24/11/2026); booleans are written « yes » / « no », as in its [window] section.
    'flycast': {
        'label': 'Flycast', 'files': {'main': '.var/app/org.flycast.Flycast/config/flycast/emu.cfg'}, 'style': 'ini',
        'settings': (
            ('resolution', 'Résolution interne', 'main', 'config', 'rend.Resolution',
             (('480', '1× (480p)'), ('720', '1,5× (720p)'), ('960', '2× (960p)'), ('1440', '3× (1440p)'), ('1920', '4× (1920p)'))),
            ('widescreen', 'Écran large (16:9)', 'main', 'config', 'rend.WideScreen', (('no', 'Non'), ('yes', 'Oui'))),
            ('integer', 'Mise à l’échelle entière', 'main', 'config', 'rend.IntegerScale', (('no', 'Non'), ('yes', 'Oui'))),
            ('fps', 'Images par seconde à l’écran', 'main', 'config', 'rend.ShowFPS', (('no', 'Non'), ('yes', 'Oui'))),
        )},
    # melonDS 1.x melonDS.toml: window keys read in the installed binary (ScreenLayout, ScreenSizing, ScreenSwap,
    # IntegerScaling); values from melonDS's own enums (layout: natural, vertical, horizontal, hybrid).
    'melonDS': {
        'label': 'melonDS', 'files': {'main': '.var/app/net.kuribo64.melonDS/config/melonDS/melonDS.toml'}, 'style': 'ini',
        'settings': (
            ('layout', 'Disposition des écrans', 'main', 'Instance0.Window0', 'ScreenLayout',
             (('0', 'Naturelle'), ('1', 'Verticale'), ('2', 'Côte à côte'), ('3', 'Hybride'))),
            ('sizing', 'Taille des écrans', 'main', 'Instance0.Window0', 'ScreenSizing',
             (('0', 'Égale'), ('1', 'Écran du haut en grand'), ('2', 'Écran du bas en grand'), ('3', 'Automatique'),
              ('4', 'Écran du haut seul'), ('5', 'Écran du bas seul'))),
            ('swap', 'Inverser les écrans', 'main', 'Instance0.Window0', 'ScreenSwap', ON_OFF),
            ('integer', 'Mise à l’échelle entière', 'main', 'Instance0.Window0', 'IntegerScaling', ON_OFF),
        )},
    'azahar': {
        'label': 'Azahar', 'files': {'main': '.var/app/org.azahar_emu.Azahar/config/azahar-emu/qt-config.ini'}, 'style': 'qt',
        'settings': (
            ('resolution', 'Résolution interne', 'main', 'Renderer', 'resolution_factor',
             tuple((str(n), f'{n}× ({n * 240}p)' if n > 1 else '1× (native)') for n in (1, 2, 3, 4, 5, 6))),
            ('layout', 'Disposition des écrans', 'main', 'Layout', 'layout_option',
             (('0', 'Par défaut'), ('1', 'Un seul écran'), ('2', 'Grand écran'), ('3', 'Côte à côte'))),
            ('filter', 'Filtrage des textures', 'main', 'Renderer', 'texture_filter',
             (('0', 'Aucun'), ('1', 'Anime4K'), ('2', 'Bicubique'), ('5', 'xBRZ'))),
        )},
}
# RetroArch core options (« .opt », one file per core, `key = "value"`, no section): test machine keeps per-core files
# (global_core_options = false). Keys and current values read from the test machine's files (24/11/2026). A block is shown for a
# console only once the core has written its file (the core ran at least once).
RA_CORES = '.var/app/org.libretro.RetroArch/config/retroarch/config'
SCHEMAS.update({
    'retroarch:Mupen64Plus-Next': {
        'label': 'Mupen64Plus-Next (RetroArch)', 'systems': ('n64',), 'running': 'retroarch',
        'files': {'main': f'{RA_CORES}/Mupen64Plus-Next/Mupen64Plus-Next.opt'}, 'style': 'opt',
        'settings': (
            ('renderer', 'Moteur de rendu', 'main', '', 'mupen64plus-rdp-plugin', (('gliden64', 'GLideN64'), ('parallel', 'ParaLLEl-RDP'))),
            ('resolution', 'Résolution (GLideN64)', 'main', '', 'mupen64plus-43screensize',
             (('640x480', '640×480'), ('960x720', '960×720'), ('1280x960', '1280×960'), ('1600x1200', '1600×1200'), ('1920x1440', '1920×1440'))),
            ('upscaling', 'Résolution (ParaLLEl-RDP)', 'main', '', 'mupen64plus-parallel-rdp-upscaling',
             (('1x', '1×'), ('2x', '2×'), ('4x', '4×'))),
        )},
    'retroarch:PCSX-ReARMed': {
        'label': 'PCSX-ReARMed (RetroArch)', 'systems': ('psx',), 'running': 'retroarch',
        'files': {'main': f'{RA_CORES}/PCSX-ReARMed/PCSX-ReARMed.opt'}, 'style': 'opt',
        'settings': (
            ('enhancement', 'Résolution doublée', 'main', '', 'pcsx_rearmed_neon_enhancement_enable', (('disabled', 'Non'), ('enabled', 'Oui'))),
            ('dithering', 'Tramage', 'main', '', 'pcsx_rearmed_dithering', (('enabled', 'Oui'), ('disabled', 'Non'))),
        )},
})

# What a process line looks like when the emulator runs (a file is never written under a running emulator).
RUNNING = {'pcsx2': ('pcsx2',), 'dolphin-emu': ('dolphin-emu',), 'ppsspp': ('ppsspp',), 'duckstation': ('duckstation',),
           'azahar': ('azahar',), 'eden': ('eden',), 'flycast': ('flycast',), 'melonDS': ('melonds',),
           'retroarch:Mupen64Plus-Next': ('retroarch',), 'retroarch:PCSX-ReARMed': ('retroarch',)}
MAX_FILE = 4 * 1024 * 1024
_LINE = re.compile(r'^\s*([^=;#\[]+?)\s*=\s*(.*?)\s*$')


def _path(home: Path, adapter: str, name: str) -> Path:
    return Path(home) / SCHEMAS[adapter]['files'][name]


def _read_lines(path: Path) -> list[str]:
    if path.is_symlink(): raise ValueError('Le fichier de réglages est un lien symbolique : ROMDeck n’y touche pas')
    if not path.is_file(): return []
    if path.stat().st_size > MAX_FILE: raise ValueError('Fichier de réglages trop grand')
    return path.read_text(encoding='utf-8', errors='replace').splitlines()


def _sections(lines: list[str]) -> dict:
    """{(section, key): (line index, value)} — the first occurrence wins, as the emulators read them."""
    found = {}; section = ''
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith('[') and stripped.endswith(']'): section = stripped[1:-1]; continue
        match = _LINE.match(line)
        if match: found.setdefault((section, match.group(1).strip()), (index, match.group(2)))
    return found


def _style_line(style: str, key: str, value: str) -> str:
    return f'{key}={value}' if style == 'qt' else f'{key} = "{value}"' if style == 'opt' else f'{key} = {value}'


def _unquote(style: str, value):
    return value[1:-1] if style == 'opt' and isinstance(value, str) and len(value) >= 2 and value[0] == value[-1] == '"' else value


def describe(home: Path, adapter: str, base: Path | None = None) -> dict:
    """The settings of one emulator as the page shows them: current value, its label, the choices."""
    if adapter not in SCHEMAS: raise ValueError('Aucun réglage géré pour cet émulateur')
    schema = SCHEMAS[adapter]; files = {}; rows = []
    for name in schema['files']:
        path = _path(home, adapter, name)
        try: files[name] = _sections(_read_lines(path)); present = path.is_file()
        except (OSError, ValueError): files[name] = None; present = False
        files[name + ':present'] = present
    for sid, label, name, section, key, choices in schema['settings']:
        table = files.get(name)
        current = _unquote(schema['style'], table.get((section, key), (None, None))[1] if table is not None else None)
        # A key absent from the file holds the emulator's default, which is each schema's first choice (Flycast's
        # rend.Resolution 480, Dolphin's InternalResolution 1…): shown as such, and cycling starts from it.
        absent = current is None
        if absent: current = choices[0][0]
        known = next((choice for choice in choices if choice[0] == current), None)
        rows.append({'id': sid, 'label': label, 'value': current,
                     'valueLabel': (known[1] + (' (par défaut)' if absent else '')) if known else current,
                     'choices': [{'value': value, 'label': text} for value, text in choices], 'known': known is not None,
                     **({'nativeHeight': NATIVE_HEIGHTS[adapter]} if sid == 'resolution' and adapter in NATIVE_HEIGHTS else {})})
    present = any(files.get(name + ':present') for name in schema['files'])
    return {'adapter': adapter, 'label': schema['label'], 'available': present, 'settings': rows,
            'reason': '' if present else f'Lancer {schema["label"]} une fois : son fichier de réglages n’existe pas encore',
            'backup': has_backup(base, adapter) if base is not None else False}


def _fingerprint(lines: list[str]) -> str:
    return hashlib.sha256('\n'.join(lines).encode('utf-8', 'replace')).hexdigest()[:16]


def plan(home: Path, adapter: str, changes: dict) -> dict:
    """Old → new for each change asked; values outside the schema are refused."""
    if adapter not in SCHEMAS: raise ValueError('Aucun réglage géré pour cet émulateur')
    if not isinstance(changes, dict) or not 1 <= len(changes) <= 32: raise ValueError('Aucun changement demandé')
    schema = SCHEMAS[adapter]; by_id = {row[0]: row for row in schema['settings']}
    current = describe(home, adapter)
    if not current['available']: raise ValueError(current['reason'])
    now = {row['id']: row for row in current['settings']}
    items = []
    for sid, value in changes.items():
        if sid not in by_id: raise ValueError('Réglage inconnu')
        choice = next((choice for choice in by_id[sid][5] if choice[0] == value), None)
        if choice is None: raise ValueError(f'Valeur refusée pour « {by_id[sid][1]} »')
        if now[sid]['value'] == value: continue
        items.append({'id': sid, 'label': by_id[sid][1], 'from': now[sid]['valueLabel'], 'to': choice[1], 'value': value})
    files = {name: _fingerprint(_read_lines(_path(home, adapter, name))) for name in schema['files']}
    return {'adapter': adapter, 'label': schema['label'], 'changes': items, 'files': files}


def apply(home: Path, base: Path, adapter: str, planned: dict, running=lambda adapter: False) -> dict:
    """Write the planned changes: refused while the emulator runs or when its file changed since the preview."""
    if running(adapter): raise ValueError(f'Fermer {SCHEMAS[adapter]["label"]} avant de changer ses réglages')
    schema = SCHEMAS[adapter]; by_id = {row[0]: row for row in schema['settings']}
    written = []
    for name in schema['files']:
        path = _path(home, adapter, name)
        lines = _read_lines(path)
        if _fingerprint(lines) != planned['files'].get(name):
            raise ValueError('Le fichier de réglages a changé depuis l’aperçu : revérifie')
        mine = [item for item in planned['changes'] if by_id[item['id']][2] == name]
        if not mine: continue
        _backup(Path(base), adapter, name, path)
        for item in mine:
            _set(lines, schema['style'], by_id[item['id']][3], by_id[item['id']][4], item['value'])
        staging = path.with_name(f'.{path.name}.romdeck.tmp')
        staging.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        try: shutil.copymode(path, staging)
        except OSError: os.chmod(staging, 0o644)
        os.replace(staging, path); written.append(str(path.name))
    return {'adapter': adapter, 'written': written, 'changed': len(planned['changes'])}


def _set(lines: list[str], style: str, section: str, key: str, value: str) -> None:
    table = _sections(lines)
    if (section, key) in table:
        lines[table[(section, key)][0]] = _style_line(style, key, value)
    elif not section:
        lines.append(_style_line(style, key, value))
    else:
        start = next((index for index, line in enumerate(lines) if line.strip() == f'[{section}]'), None)
        if start is None:
            if lines and lines[-1].strip(): lines.append('')
            lines.extend([f'[{section}]', _style_line(style, key, value)])
        else:
            lines.insert(start + 1, _style_line(style, key, value))
    if style == 'qt':
        # Qt settings: a value marked « \default=true » is replaced by the emulator's own default on load.
        table = _sections(lines); marker = f'{key}\\default'
        if (section, marker) in table: lines[table[(section, marker)][0]] = f'{marker}=false'


def _backup_dir(base: Path, adapter: str) -> Path:
    return Path(base) / 'emulator-settings-backups' / adapter


def _backup(base: Path, adapter: str, name: str, path: Path) -> None:
    """The copy taken before ROMDeck's first change is kept for « Rétablir »; later changes add dated copies."""
    folder = _backup_dir(base, adapter); folder.mkdir(parents=True, exist_ok=True)
    first = folder / f'{name}.before-romdeck'
    if not path.is_file(): content = b''
    else: content = path.read_bytes()
    if not first.exists(): first.write_bytes(content)
    (folder / f'{name}.{time.strftime("%Y%m%d-%H%M%S")}').write_bytes(content)
    dated = sorted(item for item in folder.iterdir() if item.name.startswith(name + '.2'))
    for old in dated[:-10]: old.unlink(missing_ok=True)


def has_backup(base: Path, adapter: str) -> bool:
    """A copy taken before ROMDeck's first change exists: « Rétablir » is offered."""
    folder = _backup_dir(base, adapter)
    return folder.is_dir() and any(item.name.endswith('.before-romdeck') for item in folder.iterdir())


def restore_plan(home: Path, base: Path, adapter: str) -> dict:
    if adapter not in SCHEMAS: raise ValueError('Aucun réglage géré pour cet émulateur')
    files = []
    for name in SCHEMAS[adapter]['files']:
        copy = _backup_dir(base, adapter) / f'{name}.before-romdeck'
        if copy.is_file(): files.append({'name': name, 'file': _path(home, adapter, name).name, 'bytes': copy.stat().st_size,
                                         'current': _fingerprint(_read_lines(_path(home, adapter, name)))})
    return {'adapter': adapter, 'label': SCHEMAS[adapter]['label'], 'files': files, 'allowed': bool(files),
            'reason': '' if files else 'ROMDeck n’a encore changé aucun réglage de cet émulateur'}


def restore(home: Path, base: Path, adapter: str, planned: dict, running=lambda adapter: False) -> dict:
    if running(adapter): raise ValueError(f'Fermer {SCHEMAS[adapter]["label"]} avant de rétablir ses réglages')
    restored = []
    for item in planned['files']:
        path = _path(home, adapter, item['name']); copy = _backup_dir(base, adapter) / f'{item["name"]}.before-romdeck'
        if _fingerprint(_read_lines(path)) != item['current']: raise ValueError('Le fichier de réglages a changé depuis l’aperçu : revérifie')
        _backup(Path(base), adapter, item['name'], path)
        staging = path.with_name(f'.{path.name}.romdeck.tmp'); staging.write_bytes(copy.read_bytes())
        os.replace(staging, path); copy.unlink(); restored.append(path.name)
    return {'adapter': adapter, 'restored': restored}


def running_emulator(adapter: str, table) -> bool:
    """table: decklink.process_table() rows (resolved executable, basename, arguments)."""
    needles = RUNNING.get(adapter, ())
    for executable, name, args in table:
        probe = ' '.join([executable.lower(), name, *[str(value).lower() for value in args[:6]]])
        if any(needle in probe for needle in needles) and 'romdeck' not in name: return True
    return False

