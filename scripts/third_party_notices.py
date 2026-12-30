#!/usr/bin/env python3
"""Third-party notices for the code bundled into dist/index.js (full pass, lot 3, 19/11/2026).

The installable package carried no notice for the libraries compiled into the interface.
This script writes THIRD_PARTY_NOTICES.md from node_modules (name, version, licence and the
licence text each package ships); the build copies that file as a comment at the top of
dist/index.js, so the notice travels with the bundle whatever the archive contains.

  python3 scripts/third_party_notices.py          write the file
  python3 scripts/third_party_notices.py --check  fail when it is missing a bundled package
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTICES = ROOT/'THIRD_PARTY_NOTICES.md'
LICENCE_FILES = ('LICENSE', 'LICENSE.md', 'LICENSE.txt', 'LICENCE', 'COPYING', 'COPYING.LESSER')
FONT_AWESOME = ('Font Awesome Free icons (Fonticons, Inc.), used through react-icons/fa: '
                'CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ — https://fontawesome.com/license/free')


def package_dir(name: str) -> Path | None:
    direct = ROOT/'node_modules'/name
    if (direct/'package.json').is_file(): return direct
    for candidate in sorted((ROOT/'node_modules/.pnpm').glob(name.replace('/', '+') + '@*/node_modules/' + name)):
        if (candidate/'package.json').is_file(): return candidate
    return None


def bundled_packages() -> list[str]:
    """Packages whose files are in the source map of the built bundle."""
    try: sources = json.loads((ROOT/'dist/index.js.map').read_text(encoding='utf-8')).get('sources', [])
    except (OSError, ValueError): return []
    found = set()
    for source in sources:
        match = re.search(r'node_modules/(?:\.pnpm/[^/]+/node_modules/)?((?:@[^/]+/)?[^/]+)', source)
        if match: found.add(match.group(1))
    return sorted(found)


def entry(name: str) -> str:
    folder = package_dir(name)
    if folder is None: raise SystemExit(f'{name}: not installed, run the package manager first')
    meta = json.loads((folder/'package.json').read_text(encoding='utf-8'))
    licence = meta.get('license') or 'see licence text'
    text = next(((folder/file).read_text(encoding='utf-8', errors='replace').strip()
                 for file in LICENCE_FILES if (folder/file).is_file()), '')
    repository = meta.get('repository')
    repository = repository.get('url', '') if isinstance(repository, dict) else str(repository or '')
    homepage = str(meta.get('homepage') or repository).removeprefix('git+')
    lines = [f'## {name} {meta.get("version", "")}', '', f'Licence: {licence}' + (f' — {homepage}' if homepage else ''), '']
    if name == 'react-icons': lines += [FONT_AWESOME, '']
    if text: lines += ['```', text.replace('*/', '* /'), '```', '']
    return '\n'.join(lines)


# Source files copied unchanged from other projects (not node packages): name, licence line, notice.
COPIED_FILES = (
    ('src/novaStores.ts (nova.stores contract, revision 4)',
     'MIT — the same file in NovaHome (src/ui/novaStores.ts) and GameDeck (src/core/novaStores.ts), sent to ROMDeck on 19/12/2026, revision 3 on 20/12/2026, revision 4 on 23/12/2026',
     'Copied unchanged so that the copies can be compared. src/steamInternals.ts follows the idea of the MIT module of the '
     'same name in ConsoleDeck, NovaHome, MediaDeck and GameDeck; it is ROMDeck\'s own code.'),
)


# Data derived from other projects' published listings: name, licence line, notice.
DATA_FILES = (
    ('py_modules/romdeck/data/arcade_titles.json.gz (arcade set names and titles)',
     'MAME 0.289 (-listxml output, mame0289lx.zip, https://github.com/mamedev/mame/releases/tag/mame0289; MAME is '
     'distributed under GPL-2.0-or-later, most of its files under BSD-3-Clause) and FinalBurn Neo 1.0.0.03 '
     '(« FinalBurn Neo (ClrMame Pro XML, Arcade only).dat », https://github.com/libretro/FBNeo, dats/, commit c80a9ca5fec6 '
     'of 29/12/2026; FinalBurn Neo licence: https://github.com/finalburnneo/FBNeo/blob/master/src/license.txt)',
     'Only each set\'s name and its game title (the description) are kept: factual data, no code and no ROM data. '
     'scripts/arcade_titles.py rebuilds the file from these listings.'),
)


def copied_entries() -> str:
    lines = []
    for name, licence, notice in COPIED_FILES + DATA_FILES:
        lines += [f'## {name}', '', f'Licence: {licence}', '', notice, '']
    return '\n'.join(lines)


def render(packages: list[str]) -> str:
    project = json.loads((ROOT/'plugin.json').read_text(encoding='utf-8'))['name']
    head = [f'# Third-party notices — {project}', '',
            f'{project} is distributed under its own licence (LICENSE). Its interface bundle '
            '(dist/index.js) includes the following third-party code.', '']
    return '\n'.join(head) + '\n' + '\n'.join(entry(name) for name in packages) + '\n' + copied_entries()


def check() -> None:
    text = NOTICES.read_text(encoding='utf-8') if NOTICES.is_file() else ''
    packages = bundled_packages()
    assert packages, 'no source map: build first'
    for name in packages:
        folder = package_dir(name)
        version = json.loads((folder/'package.json').read_text(encoding='utf-8'))['version'] if folder else '?'
        assert f'## {name} {version}' in text, f'THIRD_PARTY_NOTICES.md lacks {name} {version}: run scripts/third_party_notices.py'
    assert render(packages) == text, 'THIRD_PARTY_NOTICES.md is out of date: run scripts/third_party_notices.py'
    bundle = (ROOT/'dist/index.js').read_text(encoding='utf-8')
    assert bundle.startswith('/*!') and f'# Third-party notices' in bundle[:400], 'notice banner missing from dist/index.js'


if __name__ == '__main__':
    if '--check' in sys.argv: check(); print('third-party notices: ok')
    else:
        NOTICES.write_text(render(bundled_packages()), encoding='utf-8'); print(f'written {NOTICES.name}')
