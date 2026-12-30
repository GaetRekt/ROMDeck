"""RetroArch netplay between two consoles on the local network (20/11/2026).

Hosting: ROMDeck writes a one-shot request, then Steam starts the game's shortcut; the launcher
adds `--host` (and `--connect` for a guest) to RetroArch, with a config file that keeps the room
private (no public lobby announce, no relay, no NAT traversal). The session is published to
DeckLink only while RetroArch really listens on its port. A guest needs the same ROM file
(SHA-256) and the same RetroArch core; the address must be a private LAN IPv4 address.

Checked on the test machine with RetroArch 1.22.2: host and guest connected (« joined as player 2 »).
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
import unicodedata
import secrets
import socket
import time
from pathlib import Path

TRANSPORT = 'retroarch-netplay'
NETPLAY_PORT = 55435
# Flycast (Dreamcast, NAOMI, Atomiswave): GGPO netplay over UDP 19713, set by `-config network:…`.
# test machine, Flycast v2.7, 20/11/2026: host and guest exchanged ~34 GGPO packets per second each way.
FLYCAST_TRANSPORT = 'flycast-netplay'
FLYCAST_PORT = 19713
# Dolphin (22/11/2026): no netplay from its command line, only from its window (Tools › Start NetPlay). ROMDeck
# opens that window with the game in its list and the netplay settings filled in; the player hosts or connects
# there. The room is announced to DeckLink once Dolphin really listens (ENet, UDP 2626), and a guest joining from
# DeckLink gets Dolphin's window with the host's address already filled in.
DOLPHIN_TRANSPORT = 'dolphin-netplay'
DOLPHIN_PORT = 2626
# Eden (Switch, 22/11/2026): the host runs Eden's room server (UDP 24872), each player joins it from the game with
# « Direct Connect to Room » (fields filled by ROMDeck, keys pressed by ROMDeck once the game runs: eden_join), then
# the game's local wireless mode sees the other consoles.
EDEN_TRANSPORT = 'eden-room'
EDEN_PORT = 24872
# Azahar (3DS, 22/11/2026): the same room model as Eden (Citra's): azahar-room on UDP 24872, each player joins it
# from the game with « Direct Connect to Room », then the game's local wireless sees the other consoles.
AZAHAR_TRANSPORT = 'azahar-room'
AZAHAR_PORT = 24872
# PSP ad hoc (ppsspp_adhoc.py): the host's PPSSPP runs its own ad hoc server; guests name it in proAdhocServer.
PPSSPP_TRANSPORT = 'ppsspp-adhoc'
PPSSPP_PORT = 27312
# Ryubing LDN (01/12/2026): no room on this console; both Ryubing reach ldn.ryujinx.app with the same private group
# passphrase (ryubing_ldn.py). The port is the master server's, only kept so a session record has its usual shape.
RYUBING_TRANSPORT = 'ryujinx-ldn'
RYUBING_PORT = 30456
# PSP by Internet (23/11/2026: « finir Internet pour PSP »): ad hoc data goes from player to player, so a single
# DeckLink tunnel cannot carry it. PPSSPP's own answer is a public server with « aemu_postoffice » packet relay: socom.cc,
# PPSSPP's default server, listed with `data_mode: AemuPostoffice` in its server list, so PPSSPP relays through it.
PPSSPP_RELAY_TRANSPORT = 'ppsspp-relay'
PPSSPP_RELAY_SERVER = 'socom.cc'
ADAPTERS = {'retroarch': (TRANSPORT, NETPLAY_PORT, 'tcp'), 'flycast': (FLYCAST_TRANSPORT, FLYCAST_PORT, 'udp'),
            'dolphin-emu': (DOLPHIN_TRANSPORT, DOLPHIN_PORT, 'udp'), 'eden': (EDEN_TRANSPORT, EDEN_PORT, 'udp'),
            'azahar': (AZAHAR_TRANSPORT, AZAHAR_PORT, 'udp'), 'ppsspp': (PPSSPP_TRANSPORT, PPSSPP_PORT, 'tcp'),
            'ryujinx': (RYUBING_TRANSPORT, RYUBING_PORT, 'tcp')}
ROOM_ADAPTERS = ('eden', 'azahar')
WINDOW_ADAPTERS = {'dolphin-emu': DOLPHIN_PORT}
REQUEST_TTL = 120
# The guest end of DeckLink's Internet tunnel (21/11/2026): RetroArch connects there.
LOOPBACK = '127.0.0.1'
SESSION_TTL = 6 * 3600
REQUEST_FILE = 'netplay-request.json'
SESSION_FILE = 'netplay-session.json'
CONFIG_FILE = 'retroarch-netplay.cfg'
CONFIG = ('netplay_public_announce = "false"\n'
          'netplay_use_mitm_server = "false"\n'
          'netplay_nat_traversal = "false"\n')
_COMPATIBILITY = re.compile(r'sha256:([0-9a-f]{64}):([a-z0-9_.-]{1,48})')


def private_lan(ip: str) -> bool:
    try:
        address = ipaddress.ip_address(str(ip))
    except ValueError:
        return False
    return address.version == 4 and any(address in ipaddress.ip_network(net)
                                        for net in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'))


def _public_address(host: str) -> bool:
    from .public_lobbies import public_host
    return bool(public_host(host))


def lan_ip() -> str:
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(('192.0.2.1', 9))
        ip = probe.getsockname()[0]
    except OSError:
        return ''
    finally:
        probe.close()
    return ip if private_lan(ip) else ''


def retroarch_core(executable: str, args) -> str:
    """Core file stem of a RetroArch profile (`-L …/genesis_plus_gx_libretro.so`), else ''."""
    probe = ' '.join([str(executable).lower(), *[str(value).lower() for value in list(args)[:4]]])
    if 'retroarch' not in probe or '-L' not in args:
        return ''
    index = list(args).index('-L') + 1
    if index >= len(args):
        return ''
    stem = Path(str(args[index])).name
    stem = stem[:-3] if stem.endswith('.so') else stem
    return stem.lower() if re.fullmatch(r'[a-z0-9_.-]{1,48}', stem.lower()) else ''


def netplay_engine(adapter: str, executable: str, args) -> str:
    """What the guest must run too: the RetroArch core, or Flycast itself; '' if no netplay."""
    if adapter == 'retroarch':
        return retroarch_core(executable, args)
    if adapter == 'flycast':
        probe = ' '.join([str(executable).lower(), *[str(value).lower() for value in list(args)[:4]]])
        return 'flycast' if 'flycast' in probe else ''
    if adapter == 'eden':
        probe = ' '.join([str(executable).lower(), *[str(value).lower() for value in list(args)[:4]]])
        return 'eden' if 'eden' in probe else ''
    if adapter == 'dolphin-emu':
        probe = ' '.join([str(executable).lower(), *[str(value).lower() for value in list(args)[:4]]])
        return 'dolphin' if 'dolphin' in probe else ''
    if adapter == 'azahar':
        probe = ' '.join([str(executable).lower(), *[str(value).lower() for value in list(args)[:4]]])
        return 'azahar' if 'azahar' in probe else ''
    if adapter == 'ppsspp':
        probe = ' '.join([str(executable).lower(), *[str(value).lower() for value in list(args)[:4]]])
        return 'ppsspp' if 'ppsspp' in probe else ''
    if adapter == 'ryujinx':
        probe = ' '.join([str(executable).lower(), *[str(value).lower() for value in list(args)[:4]]])
        return 'ryubing' if 'ryujinx' in probe or 'ryubing' in probe else ''
    return ''


# Cores RetroArch refuses to host with (test machine, 23/11/2026, 1941 and A.P.B.: « [Netplay] Core does not support netplay »).
NETPLAY_UNSUPPORTED_CORES = {'mame2003_plus_libretro': 'MAME 2003-Plus', 'handy_libretro': 'Handy'}


# RetroArch 1.15+ opens a netplay session only for a core whose info file says « savestate_features = "deterministic" »
# (test machine, 23/11/2026: GoldenEye with Mupen64Plus-Next, « Core does not support netplay »; ParaLLEl N64, Handy and Flycast
# are « serialized », MAME 2003-Plus « basic »). The info files RetroArch itself reads, Flatpak first.
CORE_INFO_DIRS = ('.local/share/flatpak/app/org.libretro.RetroArch/current/active/files/share/libretro/info',
                  '/var/lib/flatpak/app/org.libretro.RetroArch/current/active/files/share/libretro/info',
                  '.var/app/org.libretro.RetroArch/config/retroarch/info', '.config/retroarch/info', '/usr/share/libretro/info')


def core_info(core: str, home=None, dirs=CORE_INFO_DIRS) -> dict:
    """`display_name` and `savestate_features` of a libretro core, from the first info file found; {} if none."""
    name = str(core or '')
    if not re.fullmatch(r'[A-Za-z0-9_]{1,80}', name):
        return {}
    base = Path(home) if home else Path.home()
    for folder in dirs:
        path = (base / folder if not folder.startswith('/') else Path(folder)) / f'{name}.info'
        try:
            if not path.is_file() or path.stat().st_size > 256 * 1024:
                continue
            text = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        found = {}
        for key in ('display_name', 'corename', 'savestate_features'):
            match = re.search(rf'^\s*{key}\s*=\s*"([^"\n]{{0,120}})"', text, re.M)
            if match:
                found[key] = match.group(1).strip()
        return found
    return {}


def netplay_core_refusal(core: str, home=None, dirs=CORE_INFO_DIRS) -> str:
    name = NETPLAY_UNSUPPORTED_CORES.get(str(core or ''))
    if not name:
        info = core_info(core, home, dirs)
        features = info.get('savestate_features', '').lower()
        if features and features != 'deterministic':
            name = info.get('corename') or info.get('display_name') or str(core)
    return (f'Le cœur {name} n’a pas de jeu en réseau dans RetroArch : choisir un autre cœur pour ce jeu '
            '(« Émulateur de ce jeu »)') if name else ''


def switch_title_id(path) -> str:
    """The title ID in a Switch file name (« … [010019401051C000][v0].xci »), else read in an NSP's header, or ''."""
    match = re.search(r'\[(0100[0-9A-Fa-f]{12})\]', Path(str(path)).name)
    if match:
        return match.group(1).upper()
    from .switch_nsp import nsp_identity
    return nsp_identity(path)['title_id']


def compatibility_id(sha256: str, core: str) -> str:
    value = f'sha256:{str(sha256).lower()}:{core}'
    return value if _COMPATIBILITY.fullmatch(value) else ''


# Switch rooms (Eden): local wireless needs the same game and version, not the same file. A host's « .nsp » and a guest's
# « .xci » of Mario Kart 8 Deluxe are the same game (two test consoles, 23/11/2026: « Rejoindre » was refused on the SHA-256).
_SWITCH_COMPATIBILITY = re.compile(r'switch:(0100[0-9A-F]{12}):(v\d{1,10}|vx):([a-z0-9_.-]{1,48})')


def switch_compatibility_id(title_id: str, version, core: str) -> str:
    value = f"switch:{str(title_id).upper()}:v{'x' if version is None else int(version)}:{core}"
    return value if _SWITCH_COMPATIBILITY.fullmatch(value) else ''


def parse_switch_compatibility(value) -> tuple[str, int | None, str] | None:
    match = _SWITCH_COMPATIBILITY.fullmatch(str(value or ''))
    if not match:
        return None
    version = None if match.group(2) == 'vx' else int(match.group(2)[1:])
    return match.group(1), version, match.group(3)


# two test consoles, 08/12/2026 (Mega Drive « Tourmaline »): both consoles ran PicoDrive, same name, but no longer the same
# file (the join worked that morning with identical files), and the guest's RetroArch closed one second after its
# start without a word. The core's name is in the compatibility id; the file's own fingerprint travels in the session
# id, after the record's 24 hex characters (« <session>.c<16 hex> »): DeckLink keeps that id as it is (letters,
# digits, « . », up to 128 characters) and compares it whole, and an older guest ignores it.
_CORE_FINGERPRINTS: dict = {}
_SESSION_CORE = re.compile(r'[a-f0-9]{24}\.c([a-f0-9]{16})')
CORE_FILE_LIMIT = 256 * 1024 * 1024


def retroarch_core_file(args) -> str:
    """Path of the core a RetroArch profile loads (`-L …/x_libretro.so`, `--libretro=…`), else ''."""
    values = [str(value) for value in (args or [])]
    for index, value in enumerate(values):
        core = ''
        if value in ('-L', '--libretro') and index + 1 < len(values):
            core = values[index + 1]
        elif value.startswith('--libretro='):
            core = value.partition('=')[2]
        if core.endswith('_libretro.so'):
            return core
    return ''


def core_fingerprint(path) -> str:
    """First 16 hex characters of the core file's SHA-256 (cached by size and date), '' when unreadable."""
    import hashlib
    try:
        candidate = Path(str(path or ''))
        if not str(path or '') or not candidate.is_absolute():
            return ''
        resolved = candidate.resolve(strict=True)
        stat = resolved.stat()
        if not resolved.is_file() or not 0 < stat.st_size <= CORE_FILE_LIMIT:
            return ''
        key = (str(resolved), stat.st_size, stat.st_mtime_ns)
        if key in _CORE_FINGERPRINTS:
            return _CORE_FINGERPRINTS[key]
        digest = hashlib.sha256()
        with resolved.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
    except OSError:
        return ''
    value = digest.hexdigest()[:16]
    if len(_CORE_FINGERPRINTS) > 64:
        _CORE_FINGERPRINTS.clear()
    _CORE_FINGERPRINTS[key] = value
    return value


def session_core_fingerprint(session_id) -> str:
    """The host's core fingerprint carried by its session id, '' for a session without one (older host)."""
    match = _SESSION_CORE.fullmatch(str(session_id or ''))
    return match.group(1) if match else ''


def retroarch_join_warnings(core: str, host_session_id, host_info, guest_core_file: str, guest_version: dict) -> list[str]:
    """What differs between the host's RetroArch and this console's, said before the guest's RetroArch starts.

    RetroArch itself only notes a different core version in its log, then may quit or desync without a message on
    screen (08/12/2026). Each item is told to the player; the join goes on (the same RetroArch and core on both sides
    is what was verified)."""
    warnings = []
    theirs = session_core_fingerprint(host_session_id)
    mine = core_fingerprint(guest_core_file) if theirs else ''
    if theirs and mine and theirs != mine:
        warnings.append(f'Cœur {core} différent de celui de l’hôte (autre version du fichier {core}.so) : '
                        'RetroArch peut se fermer aussitôt ou se désynchroniser. Mettez le même cœur des deux côtés')
    info = host_info if isinstance(host_info, dict) else {}
    their_revision = str(info.get('emulatorRevision') or '').strip().lower()
    my_revision = str((guest_version or {}).get('revision') or '').strip().lower()
    their_version = str(info.get('emulatorVersion') or '').strip()[:40]
    my_version = str((guest_version or {}).get('version') or '').strip()[:40]
    different = (their_revision != my_revision) if (their_revision and my_revision) else (
        bool(their_version and my_version) and their_version != my_version)
    if different:
        shown_theirs = their_version if their_version and not their_version.startswith('commit:') else their_revision[:12]
        shown_mine = my_version if my_version and not my_version.startswith('commit:') else my_revision[:12]
        if shown_theirs == shown_mine:
            shown_theirs, shown_mine = their_revision[:12] or shown_theirs, my_revision[:12] or shown_mine
        warnings.append(f'Versions de RetroArch différentes (hôte {shown_theirs}, cette console {shown_mine}) : '
                        'la partie peut être refusée ou se couper. La même version des deux côtés est la plus sûre')
    return warnings


def parse_compatibility(value) -> tuple[str, str] | None:
    match = _COMPATIBILITY.fullmatch(str(value or ''))
    return (match.group(1), match.group(2)) if match else None


def _write_json(path: Path, payload: dict) -> None:
    temporary = path.with_name('.' + path.name + '.tmp')
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
        json.dump(payload, stream)
    os.replace(temporary, path)


def config_text(port: int = NETPLAY_PORT, local_players: int = 1, first_device: int = 1) -> str:
    # test machine, 21/11/2026: with --appendconfig, RetroArch 1.22 drops the --port given on the
    # command line and connects to 55435; the port goes in the appended file too (a DeckLink
    # tunnel listens elsewhere on the guest's loopback).
    text = CONFIG + f'netplay_ip_port = "{int(port)}"\n'
    # two test consoles, 22/11/2026: RetroArch shares one device per console unless the others are requested; each
    # controller prepared for this game on this console (« Configurer les joueurs ») asks for a place of its own.
    # The request names the host's places (ports), not this console's controllers (RetroArch
    # netplay_frontend.c, NETPLAY_CMD_PLAY): a place already taken refuses the whole request, so a guest asks for the
    # places after the host's own (two test consoles, 22/11/2026: asking 1 and 2 left the guest a single place).
    # test machine, 24/11/2026: RetroArch saves its whole configuration on exit (config_save_on_exit), the appended requests
    # included: a guest's « p2 = true » stayed in the player's retroarch.cfg and the next game this console hosted put
    # the host on place 2 (its Start no longer reached player 1). Every place is therefore stated, the unrequested ones
    # « false », so a value left in the global file never moves anyone; the player's retroarch.cfg itself is not touched.
    players = max(1, min(8, int(local_players or 1)))
    first = max(1, min(16, int(first_device or 1)))
    wanted = set(range(first, min(16, first + players - 1) + 1)) if players > 1 or first > 1 else set()
    text += ''.join(f'netplay_request_device_p{index} = "{"true" if index in wanted else "false"}"\n' for index in range(1, 17))
    return text


def write_config(base: Path, port: int = NETPLAY_PORT, local_players: int = 1, first_device: int = 1) -> Path:
    path = Path(base) / CONFIG_FILE
    wanted = config_text(port, local_players, first_device)
    if not path.is_file() or path.read_text(encoding='utf-8') != wanted:
        temporary = path.with_name('.' + CONFIG_FILE + '.tmp')
        temporary.write_text(wanted, encoding='utf-8')
        os.replace(temporary, path)
    return path


# The player's own network name (Settings › « Pseudo en réseau », 23/11/2026), set by the service; wins over Steam's.
NICKNAME_OVERRIDE = ''


def steam_persona_name(home: Path | None = None) -> str:
    """The player's Steam name, read from Steam's own loginusers.vdf (most recent account): the name shown
    to the other console in a netplay lobby instead of « ROMDeck » (two test consoles, Dolphin, 22/11/2026).
    The network name chosen in ROMDeck's settings comes first."""
    if NICKNAME_OVERRIDE.strip():
        return NICKNAME_OVERRIDE.strip()[:24]
    base = Path(home or Path.home())
    for folder in ('.local/share/Steam', '.steam/steam', '.var/app/com.valvesoftware.Steam/.local/share/Steam'):
        path = base / folder / 'config' / 'loginusers.vdf'
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 262144:
                continue
            text = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        best = ''
        for block in re.findall(r'"\d{17}"\s*\{([^{}]*)\}', text):
            name = re.search(r'"PersonaName"\s+"([^"]{1,64})"', block)
            if not name:
                continue
            if re.search(r'"MostRecent"\s+"1"', block):
                return name.group(1)
            best = best or name.group(1)
        if best:
            return best
    return ''


def write_request(base: Path, rom_id: str, mode: str, host: str = '', port: int = NETPLAY_PORT,
                  nick: str = 'ROMDeck', now: float | None = None, adapter: str = 'retroarch',
                  tunnel: bool = False, local_players: int = 1, user_dir: str = '', first_device: int = 1,
                  public: bool = False, relay: bool = False, mitm_session: str = '', host_code: str = '') -> dict:
    """One-shot: the launcher reads it once, for this game only, within two minutes."""
    if mode not in ('host', 'join') or not re.fullmatch(r'[a-f0-9]{32}', str(rom_id)):
        raise ValueError('Demande netplay invalide')
    if not 1024 <= int(port) <= 65535:
        raise ValueError('Port netplay invalide')
    if mode == 'join' and tunnel and not (host == LOOPBACK and adapter in ('retroarch', 'flycast', 'eden', 'azahar')):
        raise ValueError('Tunnel DeckLink invalide')
    # A public room chosen in the emulator's own public list (public_lobbies.py): its address comes from that list,
    # read again by the backend, never from the page.
    # A public Dolphin session found by its traversal host code has no address: Dolphin's traversal server finds it.
    if host_code and not (mode == 'join' and public and adapter == 'dolphin-emu' and not host
                          and re.fullmatch(r'[0-9A-Za-z]{8}', str(host_code))):
        raise ValueError('Code de session Dolphin invalide')
    if mode == 'join' and public and not host_code and not (adapter in ('retroarch', 'eden', 'ppsspp', 'dolphin-emu')
                                                            and _public_address(host)):
        raise ValueError('Salon public invalide')
    if mitm_session and not (mode == 'join' and public and adapter == 'retroarch'
                             and re.fullmatch(r'[A-Za-z0-9+/=]{8,64}', str(mitm_session))):
        raise ValueError('Session de relais RetroArch invalide')
    if mode == 'join' and not tunnel and not public and not private_lan(host) and adapter != 'ryujinx':
        raise ValueError('Adresse de l’hôte hors du réseau local : seule une partie en réseau local est prise en charge')
    now = time.time() if now is None else now
    if adapter not in ADAPTERS and adapter not in WINDOW_ADAPTERS:
        raise ValueError('Émulateur sans partie en réseau prise en charge')
    payload = {'rom_id': rom_id, 'mode': mode, 'adapter': adapter, 'host': host if mode == 'join' else '', 'port': int(port),
               'nick': re.sub(r'[^A-Za-z0-9 _.-]', '', unicodedata.normalize('NFKD', str(nick)).encode('ascii', 'ignore').decode('ascii'))[:24] or 'ROMDeck',
               'config': str(write_config(base, port, local_players, first_device)), 'expires': now + REQUEST_TTL,
               'players': max(1, min(8, int(local_players or 1))),
               'session_id': secrets.token_hex(12) if mode == 'host' else '',
               **({'tunnel': True} if tunnel else {}),
               **({'public': True} if public else {}),
               **({'relay': True} if relay and adapter == 'ppsspp' else {}),
               **({'mitm_session': str(mitm_session)} if mitm_session else {}),
               **({'host_code': str(host_code)} if host_code else {}),
               **({'user_dir': str(user_dir)} if user_dir else {})}
    _write_json(Path(base) / REQUEST_FILE, payload)
    return payload


def read_session(base: Path) -> dict | None:
    path = Path(base) / SESSION_FILE
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 4096:
            return None
        value = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def clear_session(base: Path) -> None:
    try:
        (Path(base) / SESSION_FILE).unlink()
    except OSError:
        pass


def port_listening(port: int, proc_root: Path = Path('/proc'), protocol: str = 'tcp') -> bool:
    """A socket listening on this port (IPv4 or IPv6), read from the kernel table: TCP in LISTEN,
    UDP bound and unconnected (Flycast's GGPO)."""
    wanted = f'{int(port):04X}'
    state = '0A' if protocol == 'tcp' else '07'
    for name in (f'net/{protocol}', f'net/{protocol}6'):
        try:
            lines = (Path(proc_root) / name).read_text(encoding='ascii', errors='replace').splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            fields = line.split()
            if len(fields) > 3 and fields[1].rsplit(':', 1)[-1] == wanted and fields[3] == state:
                return True
    return False


def hosted_session(base: Path, rom_id: str, sha256: str, core: str, running: bool,
                   proc_root: Path = Path('/proc'), host: str | None = None, now: float | None = None,
                   adapter: str = 'retroarch', switch_title: tuple | None = None, core_file: str = '') -> dict | None:
    """The session DeckLink may publish: only while the game runs and RetroArch listens."""
    record = read_session(base)
    if not record or record.get('rom_id') != rom_id:
        return None
    now = time.time() if now is None else now
    if not running or now - float(record.get('started') or 0) > SESSION_TTL:
        clear_session(base)
        return None
    port = int(record.get('port') or 0)
    address = lan_ip() if host is None else host
    compatibility = compatibility_id(sha256, core)
    if adapter in ('eden', 'ryujinx') and switch_title and switch_title[0]:
        compatibility = switch_compatibility_id(switch_title[0], switch_title[1], core) or compatibility
    session_id = str(record.get('session_id') or '')
    if not (address and private_lan(address) and compatibility and re.fullmatch(r'[a-f0-9]{24}', session_id)
            and 1024 <= port <= 65535):
        return None
    transport, _, protocol = ADAPTERS.get(adapter, ADAPTERS['retroarch'])
    # 08/12/2026 (alpha.455, test console): the core file's fingerprint was appended to the session id (« <id>.c<tag> »); DeckLink
    # names its tunnel channel after that id and accepts exactly 24 hexadecimal characters, so every join through the
    # Internet failed with « Canal direct indisponible ». The session id stays the bare 24-character id; the fingerprint
    # will travel in a field of its own once DeckLink carries it.
    passphrase = ''
    if adapter == 'ppsspp' and record.get('relay') is True:
        # nothing listens here: the players meet on the public relay; the session is real as soon as the game runs
        transport, listening = PPSSPP_RELAY_TRANSPORT, True
    elif adapter == 'ryujinx':
        # nothing listens here either: the group lives on Ryubing's master server. Its passphrase is the one ROMDeck wrote
        # for this session (ryubing_ldn.py); without it there is nothing to join.
        from .ryubing_ldn import session_passphrase
        passphrase = session_passphrase(base)
        listening = bool(passphrase)
        if not passphrase:
            return None
    else:
        listening = port_listening(port, proc_root, protocol)
    return {'version': 1, 'provider': 'romdeck', 'sessionId': session_id, 'compatibilityId': compatibility,
            'transport': transport, 'expiresAt': int(float(record.get('started')) + SESSION_TTL),
            'host': address, 'port': port, 'verified': listening,
            # how many places the host keeps for its own players: the guest asks for the next ones
            'hostPlayers': max(1, min(8, int(record.get('players') or 1))),
            # Ryubing's private group: only friends get it, in DeckLink's encrypted presence and invitations.
            **({'ldnPassphrase': passphrase} if passphrase else {})}
