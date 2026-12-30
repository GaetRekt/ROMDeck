#!/usr/bin/env python3
"""Regenerate py_modules/romdeck/data/arcade_titles.json.gz: arcade set name → game title (30/12/2026).

An arcade game is a ZIP named after its set (« supertnk.zip »): the library and Steam showed « supertnk » instead of
« Super Tank ». The table is built from two published listings; only the set name and its description are kept.

  * MAME: the -listxml output that MAME publishes with each release (``mameNNNNlx.zip``,
    https://github.com/mamedev/mame/releases, checked against the release's SHA256SUMS). Kept: runnable machines that
    take coins (arcade boards), neither devices, BIOS nor mechanical machines (slot and fruit machines). Parents and
    clones.
  * FinalBurn Neo: « FinalBurn Neo (ClrMame Pro XML, Arcade only).dat » from https://github.com/libretro/FBNeo
    (``dats/``). Adds the sets MAME does not name (FinalBurn Neo's own sets and hacks); BIOS sets are left out.

MAME's description wins when both name a set. An alternative title after « / » is dropped (« A / B (NGM-2420) » →
« A (NGM-2420) »); the region and version in brackets are kept: they tell the clones apart, the display drops them
like any other title (titles.rom_title).

  python3 scripts/arcade_titles.py --mame mame0289lx.zip --fbneo "FinalBurn Neo (ClrMame Pro XML, Arcade only).dat"

The output is written without a date (same input, same bytes). THIRD_PARTY_NOTICES (scripts/third_party_notices.py,
DATA_FILES) records the versions used: update it with the table.
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'py_modules/romdeck/data/arcade_titles.json.gz'
SET_NAME = re.compile(r'^[a-z0-9_]{1,24}$')
_TAIL = re.compile(r'(?:\s*\([^()]*\))*\s*$')


def primary_title(description: str) -> str:
    """The description without its alternative titles; brackets at the end are kept."""
    text = re.sub(r'\s+', ' ', str(description or '')).strip()
    tail = _TAIL.search(text)
    head, rest = text[:tail.start()], text[tail.start():]
    if ' / ' in head:
        first = head.split(' / ', 1)[0].strip()
        if len(first) >= 2: head = first
    return (head + rest).strip()


def _stream(path: Path):
    if path.suffix.lower() == '.zip':
        archive = zipfile.ZipFile(path)
        member = next(name for name in archive.namelist() if name.lower().endswith('.xml'))
        return archive.open(member)
    return path.open('rb')


def mame_titles(path: Path) -> tuple[dict[str, str], str]:
    titles, version = {}, ''
    with _stream(path) as stream:
        for event, element in ET.iterparse(stream, events=('start', 'end')):
            if event == 'start':
                if element.tag == 'mame': version = element.get('build', '').split(' ')[0]
                continue
            if element.tag != 'machine': continue
            name = element.get('name', '')
            skip = (element.get('isdevice') == 'yes' or element.get('isbios') == 'yes' or element.get('runnable') == 'no'
                    or element.get('ismechanical') == 'yes')
            inputs = element.find('input')
            coins = int(inputs.get('coins') or 0) if inputs is not None else 0
            if not skip and coins and SET_NAME.match(name):
                title = primary_title(element.findtext('description') or '')
                if title: titles[name] = title
            element.clear()
    return titles, version


def fbneo_titles(path: Path) -> tuple[dict[str, str], str]:
    titles, version = {}, ''
    with _stream(path) as stream:
        for _event, element in ET.iterparse(stream):
            if element.tag == 'version' and not version: version = (element.text or '').strip()
            if element.tag != 'game': continue
            name = element.get('name', '')
            if element.get('isbios') != 'yes' and SET_NAME.match(name):
                title = primary_title(element.findtext('description') or '')
                if title: titles[name] = title
            element.clear()
    return titles, version


def build(mame: Path | None, fbneo: Path | None) -> dict:
    titles: dict[str, str] = {}
    sources = []
    if fbneo:
        found, version = fbneo_titles(fbneo)
        titles.update(found)
        sources.append({'name': 'FinalBurn Neo', 'version': version, 'sets': len(found)})
    if mame:
        found, version = mame_titles(mame)
        titles.update(found)   # MAME's description wins
        sources.append({'name': 'MAME', 'version': version, 'sets': len(found)})
    return {'sources': sources, 'titles': dict(sorted(titles.items()))}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n', 1)[0])
    parser.add_argument('--mame', type=Path, help='MAME -listxml output (.xml or the release mameNNNNlx.zip)')
    parser.add_argument('--fbneo', type=Path, help='FinalBurn Neo arcade DAT (ClrMame Pro XML)')
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    if not args.mame and not args.fbneo: parser.error('give --mame and/or --fbneo')
    table = build(args.mame, args.fbneo)
    data = json.dumps(table, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, compresslevel=9, mtime=0) as out:
        out.write(data)
    print(json.dumps({'output': str(args.output), 'titles': len(table['titles']), 'sources': table['sources'],
                      'bytes': args.output.stat().st_size}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
