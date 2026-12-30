"""Package source (always) and installable Decky bundle (only after build)."""
from pathlib import Path
import hashlib
import json
import re
import zipfile

ROOT=Path(__file__).resolve().parents[1]
VERSION=json.loads((ROOT/'package.json').read_text())['version']
OUTPUT=ROOT/'release'
OUTPUT.mkdir(exist_ok=True)
SKIP={'.git','release','node_modules','__pycache__','.pytest_cache','.venv','dist','.env'}
# What the public source archive contains: the plugin, what builds it, the user
# documentation, the changelogs, the licence, the logo and the screenshots. Working notes,
# journals and editor settings stay local. The test suite and the documentation generators
# are added only to the upload archive (--with-tests) that the release build runs them from;
# the published source archive and repository never carry them.
PUBLIC_FILES=('README.md','README.en.md','LICENSE','THIRD_PARTY_NOTICES.md','CHANGELOG.md','CHANGELOG.en.md','plugin.json','package.json','package-lock.json','main.py','tsconfig.json','.gitignore','.publicignore')
PUBLIC_DIRS=('src','py_modules','romdeck','scripts','assets','docs')
TEST_DIRS=('tests',)
TOOLING_SCRIPTS=('audit_gsh_candidates.py','consoles_doc.py','emulators_doc.py')
PUBLIC_DOCS=('README.md','GUIDE-UTILISATEUR.md','INSTALLATION.md','CONSOLES.md','EMULATORS.md','ARCHITECTURE.md',
             'GAMESOURCEHUB.md','CONTRIBUTING.md','SECURITY.md','GALLERY.md','GALLERY.en.md','USER-GUIDE.md',
             'README.en.md','INSTALLATION.en.md','CONSOLES.en.md','EMULATORS.en.md','ARCHITECTURE.en.md','GAMESOURCEHUB.en.md',
             'CONTRIBUTING.en.md','SECURITY.en.md')

# Names of assistant tools, kept as word fingerprints so that the packaging does not publish
# them itself. The README notice names none.
TOOL_WORDS={'57de4cf40144bdf7','7d3194f79e645c42','c857d09db23e6822','60965168ce762e94',
            '053ea4804ef1bb33','487b91042c7cf27a','c70eca6b0f88f44d'}

def mentions_tool(data: bytes) -> bool:
    return any(hashlib.sha256(word).hexdigest()[:16] in TOOL_WORDS for word in set(re.findall(rb'[a-z]+', data.lower())))

# Transition (18/11/2026): the publishing tool refuses to delete more than half of the repository in
# one release. The author allowed it on 20/11/2026: the dated work reports leave the public
# repository with alpha.264 (they stay in the working copy).
LEGACY_REPORTS=False
PRIVATE_NAME=re.compile(r'AUDIT|REPRISE|RELAIS|PROMPT|FEEDBACK|ARCHIVE-JOURNAL')

def legacy_report(relative: Path) -> bool:
    return (LEGACY_REPORTS and len(relative.parts)==2 and relative.parts[0]=='docs'
            and re.match(r'[0-9]{2,3}-.+\.md$',relative.name) is not None and not PRIVATE_NAME.search(relative.name)
            and not mentions_tool((ROOT/relative).read_bytes()))

def public(relative: Path) -> bool:
    parts=relative.parts
    if any(part in SKIP for part in parts) or relative.name.endswith('.pyc'):
        return False
    if any(part.startswith('.') for part in parts[:-1]) or (relative.name.startswith('.') and relative.name not in ('.gitignore','.publicignore')):
        return False
    if parts[0]=='docs':
        return (len(parts)==2 and parts[1] in PUBLIC_DOCS) or parts[1:2]==('media',) or legacy_report(relative)
    if parts[0]=='scripts' and len(parts)==2 and parts[1] in TOOLING_SCRIPTS:
        return False
    return parts[0] in PUBLIC_DIRS or (len(parts)==1 and parts[0] in PUBLIC_FILES)

def test_support(relative: Path) -> bool:
    """Files only the upload archive carries: the test suite and the documentation generators."""
    parts=relative.parts
    if any(part in SKIP for part in parts) or relative.name.endswith('.pyc') or any(p.startswith('.') for p in parts):
        return False
    return parts[0] in TEST_DIRS or (parts[0]=='scripts' and len(parts)==2 and parts[1] in TOOLING_SCRIPTS)

def files(only_plugin=False, with_tests=False):
    if with_tests and not only_plugin:
        yield from files()
        for name in (*TEST_DIRS, 'scripts'):
            for f in (ROOT/name).rglob('*'):
                if f.is_file() and test_support(f.relative_to(ROOT)):
                    yield f
        return
    if only_plugin:
        roots=['main.py','plugin.json','package.json','LICENSE','THIRD_PARTY_NOTICES.md','romdeck','py_modules','assets/romdeck-logo.png']
    else:
        roots=[name for name in PUBLIC_FILES+PUBLIC_DIRS if (ROOT/name).exists()]
    for name in roots:
        path=ROOT/name
        if path.is_file(): yield path
        elif path.is_dir():
            for f in path.rglob('*'):
                relative=f.relative_to(ROOT)
                if f.is_file() and (public(relative) if not only_plugin else not any(part in SKIP for part in relative.parts) and not f.name.endswith('.pyc')):
                    yield f
    if only_plugin:
        if not (ROOT/'dist/index.js').is_file():raise FileNotFoundError('dist/index.js not built')
        # The source map (3 MB) is a development aid: it stays out of the installed plugin
        # (console review of 12/12/2026, point 20).
        for file in (ROOT/'dist').rglob('*'):
            if file.is_file() and not file.name.endswith('.map'): yield file

def pack(path,only_plugin=False,with_tests=False):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as out:
        for f in sorted(set(files(only_plugin,with_tests))):
            out.write(f, str(Path('ROMDeck')/f.relative_to(ROOT)))
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    (path.parent/(path.name+'.sha256')).write_text(f'{digest}  {path.name}\n')
    return {'name':path.name,'bytes':path.stat().st_size,'sha256':digest}

if __name__=='__main__':
    import sys
    # --with-tests: the archive sent to the release build, which runs the tests before it
    # packages again without them. Without the flag: the archive that is published.
    assets=[pack(OUTPUT/f'ROMDeck-v{VERSION}-source.zip',with_tests='--with-tests' in sys.argv[1:])]
    if (ROOT/'dist/index.js').is_file():
        assets.append(pack(OUTPUT/f'ROMDeck-v{VERSION}-decky.zip',True))
    (OUTPUT/'manifest.json').write_text(json.dumps({'version':VERSION,'assets':assets},indent=2)+'\n')
    print(json.dumps({'version':VERSION,'assets':assets},indent=2))
