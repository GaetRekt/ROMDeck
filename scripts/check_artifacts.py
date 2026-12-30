"""Verify packaging checksums and expected entrypoints, without installing anything."""
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
output = ROOT/'release'
manifest = json.loads((output/'manifest.json').read_text())
assert len(manifest['assets']) == 2, 'Source and built Decky archives required'
for item in manifest['assets']:
    path = output/item['name']
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == item['sha256']
    assert (output/(path.name+'.sha256')).read_text() == f'{digest}  {path.name}\n'
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        names = set(archive.namelist())
        assert {'ROMDeck/main.py', 'ROMDeck/py_modules/romdeck/update.py', 'ROMDeck/plugin.json', 'ROMDeck/romdeck/service.py',
                'ROMDeck/py_modules/romdeck/service.py', 'ROMDeck/assets/romdeck-logo.png',
                'ROMDeck/py_modules/romdeck/data/arcade_titles.json.gz'} <= names
        # the arcade title table is read from the installed plugin: present and readable (30/12/2026).
        import gzip
        assert gzip.decompress(archive.read('ROMDeck/py_modules/romdeck/data/arcade_titles.json.gz')).startswith(b'{'), 'arcade title table unreadable'
        assert not any(set(Path(n).parts) & {'.env', 'node_modules', '__pycache__'} for n in names)
        assert not [n for n in names if any(part.startswith('.') and part not in ('.gitignore', '.publicignore') for part in Path(n).parts)], 'Hidden settings folder in archive'
        if path.name.endswith('-source.zip'):
            # Working notes stay local: editor settings, work journals,
            # prompts, inter-project feedback, audits.
            import sys
            sys.path.insert(0, str(ROOT/'scripts'))
            from package import mentions_tool, public, test_support
            def support(name: str) -> bool:
                return test_support(Path(*Path(name).parts[1:]))
            def private(name: str) -> bool:
                relative = Path(*Path(name).parts[1:])
                return not name.endswith('/') and not public(relative) and not test_support(relative)
            leaked = sorted(n for n in names if private(n))
            assert not leaked, f'Private working files in the source archive: {leaked[:5]}'
            # The upload archive also carries the test suite (run by the release build); the
            # published one, packaged without --with-tests, carries only public files.
            print(f'{path.name}: ' + ('upload archive, with the test suite' if any(support(n) for n in names) else 'public archive, without tests'))
            mentions = sorted(n for n in names if not n.endswith(('.png', '.jpg', '.gif', '.zip')) and not support(n)
                              and mentions_tool(archive.read(n)))
            assert not mentions, f'Assistant tool names in the source archive (the README notice names none): {mentions[:5]}'
        if path.name.endswith('-decky.zip'):
            assert archive.read('ROMDeck/dist/index.js') == (ROOT/'dist/index.js').read_bytes()
            assert b'.romdeck-root' in archive.read('ROMDeck/dist/index.js'), 'CSS missing from bundle'
            assert {'ROMDeck/LICENSE', 'ROMDeck/THIRD_PARTY_NOTICES.md'} <= names, 'licence or third-party notices missing'
            assert archive.read('ROMDeck/dist/index.js').startswith(b'/*!'), 'third-party notice banner missing'
            assert not [n for n in names if n.endswith('.map')], 'Source map in the installable archive'
print('Artifacts: source + Decky bundle, ZIP integrity, checksums, entrypoints and CSS verified')
