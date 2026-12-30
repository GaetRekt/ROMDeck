"""Extensible platform registry, never assume one emulator per system."""
from pathlib import Path
from dataclasses import dataclass

@dataclass(frozen=True)
class System:
    id: str
    label: str
    folder: str
    extensions: tuple[str, ...]
    emulator_candidates: tuple[str, ...]

ROWS = [
    ("nes", "Nintendo Entertainment System", "nes", (".nes", ".unf", ".zip"), ("retroarch", "mesen", "punes")),
    ("fds", "Famicom Disk System", "fds", (".fds", ".zip"), ("retroarch", "mesen")),
    ("snes", "Super Nintendo", "snes", (".sfc", ".smc", ".zip"), ("retroarch", "mesen", "snes9x", "bsnes")),
    ("satellaview", "Satellaview", "satellaview", (".bs", ".sfc", ".smc", ".zip"), ("retroarch",)),
    ("sufamiturbo", "Sufami Turbo", "sufamiturbo", (".st", ".sfc", ".smc", ".zip"), ("retroarch",)),
    ("n64", "Nintendo 64", "n64", (".n64", ".z64", ".v64", ".zip"), ("rmg", "gopher64", "retroarch", "simple64")),
    ("gb", "Game Boy", "gb", (".gb", ".zip"), ("retroarch", "mesen", "mgba", "sameboy")),
    ("gbc", "Game Boy Color", "gbc", (".gbc", ".zip"), ("retroarch", "mesen", "mgba", "sameboy")),
    ("gba", "Game Boy Advance", "gba", (".gba", ".zip"), ("mgba", "retroarch", "mesen")),
    ("nds", "Nintendo DS", "nds", (".nds",), ("melonDS", "retroarch")),
    ("3ds", "Nintendo 3DS", "3ds", (".3ds", ".3dsx", ".cci", ".cxi", ".elf"), ("azahar", "lime3ds")),
    ("gc", "GameCube", "gc", (".ciso", ".dol", ".elf", ".gcm", ".gcz", ".iso", ".m3u", ".nkit", ".rvz", ".wad", ".wbfs", ".wia"), ("dolphin-emu",)),
    ("wii", "Nintendo Wii", "wii", (".ciso", ".dol", ".elf", ".gcm", ".gcz", ".iso", ".json", ".m3u", ".nkit", ".rvz", ".wad", ".wbfs", ".wia"), ("dolphin-emu",)),
    ("primehack", "Metroid Prime Trilogy / PrimeHack", "primehacks", (".ciso", ".dol", ".elf", ".gcm", ".gcz", ".iso", ".m3u", ".nkit", ".rvz", ".wad", ".wbfs", ".wia"), ("primehack",)),
    ("wiiu", "Nintendo Wii U", "wiiu", (".elf", ".rpx", ".wad", ".wua", ".wud", ".wux"), ("cemu",)),
    ("switch", "Nintendo Switch", "switch", (".kp", ".nca", ".nro", ".nso", ".nsp", ".nsz", ".xci"), ("eden", "ryujinx", "lichii")),
    ("xbox", "Xbox", "xbox", (".iso", ".xiso", ".xbe"), ("xemu",)),
    ("xbox360", "Xbox 360", "xbox360", (".iso", ".xex", ".zar"), ("xenia",)),
    ("genesis", "Sega Mega Drive", "genesis", (".md", ".gen", ".smd", ".zip"), ("retroarch", "ares", "blastem")),
    ("pico", "Sega Pico", "pico", (".bin", ".md", ".zip"), ("retroarch", "ares")),
    ("sg1000", "Sega SG-1000", "sg1000", (".bin", ".sg", ".zip"), ("retroarch", "ares")),
    ("sms", "Sega Master System", "mastersystem", (".sms", ".zip"), ("retroarch", "mesen")),
    ("gg", "Sega Game Gear", "gamegear", (".gg", ".zip"), ("retroarch", "mesen")),
    ("saturn", "Sega Saturn", "saturn", (".chd", ".cue", ".iso", ".m3u"), ("retroarch", "mednafen", "ares")),
    ("dreamcast", "Dreamcast", "dreamcast", (".chd", ".gdi", ".cdi"), ("flycast", "retroarch")),
    ("naomi", "Sega NAOMI", "naomi", (".bin", ".chd", ".dat", ".lst", ".zip"), ("flycast", "retroarch")),
    # EmuDeck `atomiswave/` (16/11/2026): Flycast runs it like NAOMI, with awbios.zip.
    ("atomiswave", "Sammy Atomiswave", "atomiswave", (".zip", ".bin", ".lst"), ("flycast", "retroarch")),
    ("psx", "PlayStation", "psx", (".chd", ".cue", ".pbp", ".m3u", ".exe"), ("duckstation", "retroarch")),
    ("ps2", "PlayStation 2", "ps2", (".chd", ".iso", ".cso", ".gz", ".elf", ".cue", ".bin"), ("pcsx2",)),
    ("ps3", "PlayStation 3", "ps3", (".pkg", ".iso", ".self", ".elf"), ("rpcs3",)),
    ("psp", "PlayStation Portable", "psp", (".iso", ".cso", ".pbp"), ("ppsspp",)),
    ("psvita", "PlayStation Vita", "psvita", (".vpk",), ("vita3k",)),
    ("arcade", "Arcade", "arcade", (".zip",), ("retroarch", "mame")),
    ("mame", "MAME", "mame", (".zip", ".chd"), ("mame", "retroarch")),
    ("fbneo", "FinalBurn Neo", "fbneo", (".zip",), ("retroarch",)),
    ("model3", "Sega Model 3", "model3", (".zip",), ("supermodel",)),
    # Model 2 Emulator (ElSemi, Windows) as EmuDeck installs it: the program in `roms/model2`, the MAME
    # sets it reads in `roms/model2/roms` (its EMULATOR.INI `Dir1=roms`), started by name through EmuDeck's
    # Proton launcher (test console survey, 25/11/2026). The folder is that subfolder so an import lands there.
    ("model2", "Sega Model 2", "model2/roms", (".zip",), ("model2",)),
    # EmuDeck `msx/`, `msx1/`, `msx2/` (16/11/2026). openMSX ships the free C-BIOS, which
    # boots cartridges only: floppy and tape images need the player's MSX system ROMs.
    ("msx", "MSX", "msx", (".rom", ".mx1", ".mx2", ".zip"), ("openmsx",)),
    # MAME standalone (Flatpak org.mamedev.MAME), consoles without a system ROM.
    ("arcadia2001", "Emerson Arcadia 2001", "arcadia2001", (".bin", ".zip"), ("mame",)),
    ("pv1000", "Casio PV-1000", "pv1000", (".bin", ".zip"), ("mame",)),
    # MAME standalone consoles whose machine set (BIOS) GameSourceHub publishes since
    # 0.1.326; the set goes to the BIOS folder, added to -rompath.
    ("gamate", "Bit Corporation Gamate", "gamate", (".bin", ".zip"), ("mame",)),
    # SCV: GameSourceHub 0.1.329 publishes the complete set (upd1771c-017.s03).
    ("scv", "Epoch Super Cassette Vision", "scv", (".bin", ".zip"), ("mame",)),
    ("creativision", "VTech CreatiVision", "crvision", (".bin", ".rom", ".zip"), ("mame",)),
    ("gamecom", "Tiger Game.com", "gamecom", (".bin", ".tgc", ".zip"), ("mame",)),
    ("astrocade", "Bally Astrocade", "astrocde", (".bin", ".zip"), ("mame",)),
    # CoCo Program Paks (.ccc) start on power-up; MAME's coco3 runs CoCo 1/2 carts too.
    ("coco", "Tandy TRS-80 Color Computer", "coco", (".ccc", ".rom", ".zip"), ("mame",)),
    # Sets published by GameSourceHub 0.1.330.
    ("gamemaster", "Hartung Game Master", "gamemaster", (".bin", ".zip"), ("mame",)),
    ("adventurevision", "Entex Adventure Vision", "advision", (".bin", ".zip"), ("mame",)),
    ("pv2000", "Casio PV-2000", "pv2000", (".bin", ".rom", ".col", ".zip"), ("mame",)),
    # Sets published by GameSourceHub 0.1.332. Super A'Can also needs
    # the umc6650.zip device set; Studio II's boot0.rom is split into its four chips.
    ("superacan", "Funtech Super A'Can", "supracan", (".bin", ".zip"), ("mame",)),
    ("studio2", "RCA Studio II", "studio2", (".st2", ".bin", ".rom", ".zip"), ("mame",)),
    # GameSourceHub 0.1.358 (ROM-68): MAME sets orica (required) and microdisc (disks).
    # Tapes are typed in with CLOAD"" ; disks boot from the Microdisc controller.
    ("oric", "Tangerine Oric", "oric", (".tap", ".dsk"), ("mame",)),
    ("msx2", "MSX2", "msx2", (".rom", ".mx1", ".mx2", ".zip"), ("openmsx",)),
    ("neogeo", "Neo Geo", "neogeo", (".zip",), ("retroarch",)),
    ("neogeocd", "Neo Geo CD", "neogeocd", (".chd", ".cue", ".iso", ".zip"), ("retroarch",)),
    ("3do", "3DO", "3do", (".chd", ".cue", ".iso"), ("retroarch",)),
    ("pcengine", "PC Engine", "pcengine", (".pce", ".chd", ".cue"), ("retroarch", "mesen")),
    ("supergrafx", "PC Engine SuperGrafx", "supergrafx", (".pce", ".sgx", ".zip"), ("retroarch",)),
    ("pcfx", "NEC PC-FX", "pcfx", (".ccd", ".chd", ".cue", ".iso", ".toc", ".m3u"), ("retroarch",)),
    ("colecovision", "ColecoVision", "colecovision", (".bin", ".col", ".rom", ".zip"), ("retroarch",)),
    ("channelf", "Fairchild Channel F", "channelf", (".bin", ".rom", ".zip"), ("retroarch",)),
    ("odyssey2", "Magnavox Odyssey²", "odyssey2", (".bin", ".rom", ".zip"), ("retroarch",)),
    ("pokemini", "Pokémon Mini", "pokemini", (".min", ".zip"), ("retroarch",)),
    ("supervision", "Watara Supervision", "supervision", (".bin", ".sv", ".zip"), ("retroarch",)),
    ("vectrex", "GCE Vectrex", "vectrex", (".bin", ".gam", ".vec", ".zip"), ("retroarch",)),
    ("cdi", "Philips CD-i", "cdi", (".chd", ".cue", ".iso"), ("retroarch", "mame")),
    ("gx4000", "Amstrad GX4000", "gx4000", (".bin", ".cpr", ".dsk", ".zip"), ("retroarch",)),
    ("zx81", "Sinclair ZX81", "zx81", (".81", ".p", ".tzx", ".zip"), ("retroarch",)),
    ("atari2600", "Atari 2600", "atari2600", (".a26", ".bin", ".rom"), ("stella", "retroarch")),
    ("atari5200", "Atari 5200", "atari5200", (".a52", ".bin", ".rom"), ("retroarch",)),
    ("atari7800", "Atari 7800", "atari7800", (".a78", ".bin"), ("a7800", "retroarch")),
    ("atarilynx", "Atari Lynx", "atarilynx", (".7z", ".bin", ".lnx", ".zip"), ("retroarch",)),
    ("atarijaguar", "Atari Jaguar", "atarijaguar", (".abs", ".cdi", ".cof", ".cue", ".j64", ".jag", ".rom", ".zip"), ("bigpemu", "virtualjaguar", "retroarch")),
    ("atarijaguarcd", "Atari Jaguar CD", "atarijaguarcd", (".abs", ".cdi", ".cof", ".cue", ".j64", ".jag", ".rom", ".zip"), ("bigpemu",)),
    ("atarist", "Atari ST", "atarist", (".st", ".msa", ".stx", ".dim", ".ipf"), ("hatari",)),
    ("atari800", "Atari 8-bit", "atari800", (".atr", ".xfd", ".atx", ".cas"), ("atari800", "retroarch")),
    ("dos", "DOS", "dos", (".conf",), ("dosbox-staging",)),
    ("scummvm", "ScummVM", "scummvm", (".scummvm",), ("scummvm",)),
    ("amiga", "Commodore Amiga", "amiga", (".7z", ".adf", ".adz", ".ccd", ".chd", ".cue", ".dms", ".fdi", ".hdf", ".hdz", ".info", ".ipf", ".iso", ".lha", ".m3u", ".mds", ".nrg", ".slave", ".uae", ".zip"), ("retroarch", "amiberry")),
    ("amiga600", "Commodore Amiga 600", "amiga600", (".7z", ".adf", ".adz", ".ccd", ".chd", ".cue", ".dms", ".fdi", ".hdf", ".hdz", ".info", ".ipf", ".iso", ".lha", ".m3u", ".mds", ".nrg", ".slave", ".uae", ".zip"), ("retroarch", "amiberry")),
    ("amiga1200", "Commodore Amiga 1200", "amiga1200", (".7z", ".adf", ".adz", ".ccd", ".chd", ".cue", ".dms", ".fdi", ".hdf", ".hdz", ".info", ".ipf", ".iso", ".lha", ".m3u", ".mds", ".nrg", ".slave", ".uae", ".zip"), ("retroarch", "amiberry")),
    ("amigacd32", "Commodore Amiga CD32", "amigacd32", (".7z", ".ccd", ".chd", ".cue", ".iso", ".m3u", ".mds", ".nrg", ".zip"), ("retroarch", "amiberry")),
    ("c16", "Commodore 16 / Plus/4", "c16", (".cmd", ".crt", ".d64", ".d6z", ".d71", ".d7z", ".d80", ".d81", ".d82", ".d8z", ".g41", ".g4z", ".g64", ".g6z", ".m3u", ".nbz", ".nib", ".p00", ".prg", ".t64", ".tap", ".vsf", ".x64", ".x6z", ".zip"), ("retroarch", "vice")),
    ("c64", "Commodore 64", "c64", (".cmd", ".crt", ".d64", ".d6z", ".d71", ".d7z", ".d80", ".d81", ".d82", ".d8z", ".g41", ".g4z", ".g64", ".g6z", ".m3u", ".nbz", ".nib", ".p00", ".prg", ".t64", ".tap", ".vsf", ".x64", ".x6z", ".zip"), ("retroarch", "vice")),
    ("vic20", "Commodore VIC-20", "vic20", (".20", ".40", ".60", ".70", ".a0", ".b0", ".cmd", ".crt", ".d64", ".d6z", ".d71", ".d7z", ".d80", ".d81", ".d82", ".d8z", ".g41", ".g4z", ".g64", ".g6z", ".m3u", ".nbz", ".nib", ".p00", ".prg", ".t64", ".tap", ".vsf", ".x64", ".x6z", ".zip"), ("retroarch", "vice")),
    ("amstradcpc", "Amstrad CPC", "amstradcpc", (".7z", ".cdt", ".dsk", ".sna", ".tap", ".zip"), ("retroarch",)),
    ("wonderswan", "Bandai WonderSwan", "wonderswan", (".7z", ".pc2", ".ws", ".wsc", ".zip"), ("retroarch",)),
    ("wonderswancolor", "Bandai WonderSwan Color", "wonderswancolor", (".7z", ".pc2", ".ws", ".wsc", ".zip"), ("retroarch",)),
    ("virtualboy", "Nintendo Virtual Boy", "virtualboy", (".7z", ".bin", ".vb", ".vboy", ".zip"), ("retroarch",)),
    ("segacd", "Sega CD", "segacd", (".7z", ".bin", ".chd", ".cue", ".iso", ".m3u", ".zip"), ("retroarch",)),
    ("sega32x", "Sega 32X", "sega32x", (".32x", ".7z", ".bin", ".md", ".smd", ".zip"), ("retroarch",)),
    ("pcenginecd", "PC Engine CD", "pcenginecd", (".7z", ".bin", ".ccd", ".chd", ".cue", ".img", ".iso", ".m3u", ".zip"), ("retroarch",)),
    ("ngp", "Neo Geo Pocket", "ngp", (".7z", ".ngc", ".ngp", ".zip"), ("retroarch",)),
    ("ngpc", "Neo Geo Pocket Color", "ngpc", (".7z", ".ngc", ".ngp", ".zip"), ("retroarch",)),
    ("intellivision", "Mattel Intellivision", "intellivision", (".7z", ".bin", ".int", ".rom", ".zip"), ("retroarch",)),
    ("zxspectrum", "Sinclair ZX Spectrum", "zxspectrum", (".7z", ".rzx", ".scl", ".tap", ".trd", ".tzx", ".z80", ".zip", ".zx"), ("retroarch",)),
    ("pc98", "NEC PC-98", "pc98", (".2hd", ".88d", ".98d", ".cmd", ".d88", ".d98", ".dup", ".fdd", ".fdi", ".hdd", ".hdi", ".hdm", ".hdn", ".nhd", ".tfd", ".thd", ".xdi", ".zip"), ("retroarch",)),
    ("x68000", "Sharp X68000", "x68000", (".2hd", ".88d", ".cmd", ".d8", ".dim", ".dup", ".hdf", ".hdm", ".img", ".m3u", ".xdf", ".zip"), ("retroarch",)),
]
# 02/12/2026 (after an audit of the catalogue: « 49 trucs manquants côté ROMDeck »): every platform of GameSourceHub 0.1.426 has a
# console here. MAME machines and the platforms without an emulator come from mame_computers.py.
from .mame_computers import MAME_COMPUTERS, NO_EMULATOR  # noqa: E402
ROWS += [(row[0], row[1], row[0], tuple(row[5]), ("mame",)) for row in MAME_COMPUTERS]
ROWS += [
    ("pet", "Commodore PET", "pet", (".prg", ".p00", ".d64", ".d80", ".d82", ".t64", ".tap"), ("vice",)),
    ("maxmachine", "Commodore Max Machine", "maxmachine", (".crt",), ("vice",)),
    ("timex1000", "Timex Sinclair 1000", "timex1000", (".p", ".81", ".tzx"), ("retroarch",)),
    ("zmachine", "Z-machine (Infocom)", "zmachine",
     (".z1", ".z2", ".z3", ".z4", ".z5", ".z6", ".z7", ".z8", ".zblorb", ".zlb"), ("scummvm",)),
    # shadPS4 boots a game's eboot.bin, in its extracted folder.
    ("ps4", "PlayStation 4", "ps4", (".bin",), ("shadps4",)),
]
ROWS += [(row[0], row[1], row[0], (), ()) for row in NO_EMULATOR]
SYSTEMS = {x[0]: System(*x) for x in ROWS}
BY_FOLDER = {s.folder: s for s in SYSTEMS.values()}
# EmuDeck ROM folders (dragoonDorise/EmuDeck `roms/`, 16/11/2026) that hold games of a
# console ROMDeck already supports under another folder name. Without them a scanned
# EmuDeck library left `megadrive/`, `sfc/`, `tg16/`, `cps2/`… unrecognised. Only the
# scan uses them; ROMDeck installs into each console's own folder.
EMUDECK_FOLDER_ALIASES = {
    "megadrive": "genesis", "megadrivejp": "genesis", "genesiswide": "genesis",
    "megacd": "segacd", "megacdjp": "segacd",
    "sega32xjp": "sega32x", "sega32xna": "sega32x",
    "sfc": "snes", "snesna": "snes", "sneshd": "snes",
    "famicom": "nes", "sg-1000": "sg1000", "sufami": "sufamiturbo", "n3ds": "3ds",
    "trs-80": "trs80",
    "cdimono1": "cdi", "tg16": "pcengine", "tg-cd": "pcenginecd",
    "neogeocdjp": "neogeocd", "saturnjp": "saturn", "videopac": "odyssey2",
    "naomigd": "naomi", "atarixe": "atari800", "sgb": "gb", "msx1": "msx",
    "arcadia": "arcadia2001",
    "model2": "model2",
    "cps": "fbneo", "cps1": "fbneo", "cps2": "fbneo", "cps3": "fbneo", "fba": "fbneo",
    "mame-advmame": "mame", "mame-mame4all": "mame",
}
for _alias, _target in EMUDECK_FOLDER_ALIASES.items():
    if _target in SYSTEMS and _alias not in BY_FOLDER:
        BY_FOLDER[_alias] = SYSTEMS[_target]
SYSTEM_ALIASES = {
    # GameSourceHub stable ROM ids that intentionally differ from ROMDeck's
    # historical/EmuDeck folder ids. Keep this boundary explicit: never guess
    # an unknown platform from its display label.
    "gamecube": "gc",
    "mastersystem": "sms",
    "gamegear": "gg",
    # GameSourceHub names the Commodore 16 / Plus/4 platform « plus4 »: the store showed none of its games.
    "plus4": "c16",
}
BY_EXTENSION: dict[str, list[System]] = {}
for item in SYSTEMS.values():
    for extension in item.extensions:
        BY_EXTENSION.setdefault(extension, []).append(item)


def canonical_system_id(value: object) -> str:
    """Return a supported ROMDeck id for an exact known provider alias."""
    candidate=str(value or "").strip().lower()
    candidate=SYSTEM_ALIASES.get(candidate,candidate)
    return candidate if candidate in SYSTEMS else ""


# Extensions that belong to a single console here but are common outside game folders
# (metadata.json, gamelist.xml.gz, a Windows .exe, a .conf, a .dat, .info icons): they are
# a game only inside that console's folder (audit B-01, 17/11/2026).
FOLDER_ONLY_EXTENSIONS = frozenset({'.json','.gz','.exe','.conf','.dat','.p','.info','.lst','.cmd','.self','.slave'})


HEADER_EXTENSIONS = {'.iso', '.bin', '.cue', '.cso', '.gcm', '.img'}


def ps3_folder_entry(path: Path) -> bool:
    """A PlayStation 3 game kept as its folder (25/12/2026): ``PS3_GAME/USRDIR/EBOOT.BIN`` (disc dump) or
    ``<TITLE ID>/USRDIR/EBOOT.BIN`` beside its ``PARAM.SFO`` (installed PSN game). RPCS3 boots that file; the scan left
    it out because ``.bin`` is not a PS3 extension."""
    path = Path(path)
    if path.name.upper() != 'EBOOT.BIN' or path.parent.name.upper() != 'USRDIR':
        return False
    game = path.parent.parent
    if game.name.upper() == 'PS3_GAME':
        return True
    try:
        return (game / 'PARAM.SFO').is_file()
    except OSError:
        return False


# PlayStation 4: shadPS4 boots the ``eboot.bin`` at the top of the game's folder; the other ``.bin`` files of that folder
# (modules, trophies, sce_sys data) are not games (25/12/2026).
PS4_ENTRY = 'eboot.bin'


def _playlist_system(path: Path, root: Path | None) -> str | None:
    """Console of a `.m3u` outside a console folder: the one of the first file it lists, when that console reads a
    playlist (25/12/2026: « Game.m3u » beside its « Game (Disc 1).cue » in a plain ROMs folder was « not classified »)."""
    from .discs import playlist_paths
    entries = playlist_paths(path)
    if not entries or entries[0].suffix.lower() == '.m3u':
        return None
    found = detect_system(entries[0], root)
    return found if found and '.m3u' in SYSTEMS[found].extensions else None


def detect_system(path: Path, root: Path | None = None) -> str | None:
    """Folder context disambiguates shared extensions; ambiguous files remain unclassified."""
    path = Path(path)
    if ps3_folder_entry(path):
        return 'ps3'
    if root:
        try:
            parts = path.relative_to(root).parts[:-1]
            for part in parts:
                if part.lower() in BY_FOLDER:
                    s = BY_FOLDER[part.lower()]
                    if path.suffix.lower() in s.extensions:
                        if s.id == 'ps4' and path.name.lower() != PS4_ENTRY:
                            return None
                        return s.id
        except ValueError:
            pass
    if path.suffix.lower() in FOLDER_ONLY_EXTENSIONS: return None
    choices = BY_EXTENSION.get(path.suffix.lower(), [])
    if len(choices) == 1: return choices[0].id
    if path.suffix.lower() == '.m3u':
        return _playlist_system(path, root)
    # 25/12/2026: a .zip outside a console folder holding one cartridge whose extension names a single console.
    if path.suffix.lower() == '.zip':
        from .signatures import zip_member_system
        found = zip_member_system(path)
        return found if found in {s.id for s in choices} else None
    # 19/12/2026: a shared extension outside a console folder is read in its header (signatures.py). A disc image
    # (.iso, .bin) may belong to a console that lists it only through its sheet (PlayStation): taken all the same.
    if path.suffix.lower() in HEADER_EXTENSIONS:
        from .signatures import detect as detect_header
        found = detect_header(path)
        if found and found in SYSTEMS and (found in {s.id for s in choices} or path.suffix.lower() in ('.iso', '.bin')):
            return found
    return None


def public_systems() -> list[dict]:
    return [{"id": s.id, "name": s.label, "folder": s.folder, "extensions": s.extensions,
             "emulators": s.emulator_candidates} for s in SYSTEMS.values()]


# 25/12/2026: one clear state per console on the Systems page (« Émulateur automatique » was shown for a console whose
# emulator is not installed). Only detection facts: an emulator found on the console says nothing yet of its BIOS.
DETECTION_LABELS = {
    'ready': 'Jeux et émulateur détectés',
    'needs_emulator': 'Jeux détectés · émulateur à installer',
    'unsupported': 'Jeux détectés · aucun émulateur pris en charge',
    'emulator_only': 'Émulateur détecté · aucun jeu',
    'empty': 'Aucun jeu ni émulateur détecté',
}


def system_detection(games: int, supported: bool, emulator: bool) -> dict:
    """{'state', 'label'} of one console from its games in the library, whether ROMDeck knows an emulator for it, and
    whether one is installed or chosen."""
    if games > 0:
        state = 'ready' if emulator else 'needs_emulator' if supported else 'unsupported'
    else:
        state = 'emulator_only' if emulator else 'empty'
    return {'state': state, 'label': DETECTION_LABELS[state]}
