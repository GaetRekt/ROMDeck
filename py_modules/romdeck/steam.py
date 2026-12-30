"""Steam shortcut contract state; actual Steam mutation stays in the frontend API bridge."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
import time

from .emulators import readiness, emulator_choice, oric_disk_arguments, mame_media_arguments
from .emulators import readiness, emulator_choice
from .controllers import launch_arguments as controller_launch_arguments, merge_launch_arguments

MIN_SHORTCUT_APP_ID = 0x80000000
MAX_APP_ID = 0xFFFFFFFF


_TAGS=re.compile(r'\s*(\[[^\]]*\]?|\([^)]*\))')


def shortcut_title(db: Database, rom) -> str:
    """The game's name in Steam: the catalogue's title, else the file's, as a player says it (23/11/2026: shortcuts
    were « Mario Kart 8 Deluxe [USA] », « $1,000,000 Pyramid, The (USA) »; design review, 20/12/2026: the same rule as the
    interface's tiles and the merged store, titles.readable_title)."""
    from .titles import readable_title
    game=str(rom.get('catalog_game_id') or '')
    if game:
        rows=db.query('SELECT title FROM catalog_games WHERE id=?',(game,))
        title=str(rows[0]['title'] or '').strip() if rows else ''
        if title: return readable_title(title)
    # 30/12/2026: an arcade game still titled with its set name (scanned before the table existed) is named by the table.
    from .arcade_titles import title_for
    return readable_title(title_for(rom.get('system'),rom.get('title') or '',str(rom.get('title') or '')))


def _payload(db: Database, rom_id: str, bios_roots=(), launcher: Path | None = None):
    rows=db.query('SELECT * FROM roms WHERE id=?',(rom_id,))
    if not rows:
        state={'ready':False,'launchable':False,'state':'blocked','reason':'ROM inconnue',
               'checks':[{'id':'rom','label':'ROM locale','status':'missing',
                          'blocking':True,'detail':'ROM inconnue'}]}
        return {'ok':False,'allowed':False,'reason':'ROM inconnue','readiness':state}
    rom=rows[0]
    state=readiness(db,rom['system'],Path(rom['path']),bios_roots)
    if not state['launchable']:
        return {'ok':False,'allowed':False,'reason':state['reason'],'readiness':state}
    choice=emulator_choice(db,rom['system'],rom_id)
    if not choice: raise RuntimeError('Profil émulateur absent après readiness')
    try: configured=json.loads(choice['args_json'])
    except (TypeError,ValueError): configured=[]
    rom_path=str(Path(rom['path']).resolve())
    controller_args=controller_launch_arguments(db,rom_id)
    args=merge_launch_arguments(configured,controller_args,rom_path)
    # Shown as the launcher runs it: an Oric disk boots through the Microdisc (0.1.358).
    args=oric_disk_arguments(args,rom_path)
    args=mame_media_arguments(args,rom['system'],rom_path)
    executable=str(Path(choice['executable']).resolve())
    steam_executable=str(Path(launcher or executable).resolve())
    steam_args=[rom_id] if launcher else args
    payload={'title':shortcut_title(db,rom)[:200],'executable':steam_executable,
             'start_dir':str(Path(steam_executable).parent),'args':steam_args,
             'emulator_executable':executable,'emulator_args':args,
             'rom_id':rom_id,'system':rom['system']}
    encoded=json.dumps(payload,sort_keys=True,separators=(',',':')).encode()
    payload['payload_sha256']=hashlib.sha256(encoded).hexdigest()
    return payload | {'ok':True,'allowed':True,'readiness':state}


def preview(db: Database, rom_id: str, bios_roots=(), launcher: Path | None = None):
    result=_payload(db,rom_id,bios_roots,launcher)
    links=db.query('SELECT app_id,ownership,payload_sha256,updated_at FROM steam_shortcuts WHERE rom_id=?',(rom_id,))
    result['mapping']=links[0] if links else None
    return result


def commit_mapping(db: Database, rom_id: str, app_id, ownership: str,
                   payload_sha256: str, bios_roots=(), launcher: Path | None = None):
    if ownership not in ('managed','linked'): raise ValueError('Type de lien Steam invalide')
    try: app_id=int(app_id)
    except (TypeError,ValueError) as error: raise ValueError('AppID Steam invalide') from error
    if not MIN_SHORTCUT_APP_ID <= app_id <= MAX_APP_ID:
        raise ValueError('Seuls les raccourcis non-Steam peuvent être liés')
    current=_payload(db,rom_id,bios_roots,launcher)
    if not current.get('allowed'): raise RuntimeError(current['reason'])
    if payload_sha256 != current['payload_sha256']:
        raise RuntimeError('La commande de lancement a changé ; refaire la prévisualisation')
    db.execute('''INSERT INTO steam_shortcuts(rom_id,app_id,ownership,payload_sha256,updated_at)
      VALUES(?,?,?,?,?) ON CONFLICT(rom_id) DO UPDATE SET app_id=excluded.app_id,
      ownership=excluded.ownership,payload_sha256=excluded.payload_sha256,
      updated_at=excluded.updated_at''',(rom_id,app_id,ownership,payload_sha256,time.time()))
    return {'ok':True,'rom_id':rom_id,'app_id':app_id,'ownership':ownership}


def forget(db: Database, rom_id: str):
    # This only forgets ROMDeck's association. It never removes a Steam shortcut.
    present=bool(db.query('SELECT 1 FROM steam_shortcuts WHERE rom_id=?',(rom_id,)))
    db.execute('DELETE FROM steam_shortcuts WHERE rom_id=?',(rom_id,))
    return {'ok':True,'forgotten':present,'rom_id':rom_id}


def confirm_managed_removed(db: Database, rom_id: str, app_id):
    """Forget only the exact managed shortcut Steam just confirmed absent."""
    try: app_id=int(app_id)
    except (TypeError,ValueError) as error: raise ValueError('AppID Steam invalide') from error
    if not MIN_SHORTCUT_APP_ID <= app_id <= MAX_APP_ID:
        raise ValueError('AppID de raccourci non-Steam invalide')
    rows=db.query('SELECT app_id,ownership FROM steam_shortcuts WHERE rom_id=?',(rom_id,))
    if not rows: return {'ok':True,'removed':False,'rom_id':rom_id,'app_id':app_id}
    current=rows[0]
    if current['ownership']!='managed':
        raise RuntimeError('Le raccourci externe lié ne peut pas être retiré par ROMDeck')
    if int(current['app_id'])!=app_id:
        raise RuntimeError('Le mapping Steam a changé ; actualisez la fiche')
    db.execute('DELETE FROM steam_shortcuts WHERE rom_id=? AND app_id=? AND ownership=?',
               (rom_id,app_id,'managed'))
    return {'ok':True,'removed':True,'rom_id':rom_id,'app_id':app_id}
