"""Computers and consoles of the GameSourceHub catalogue that ROMDeck runs with MAME (02/12/2026).

Owner, after an audit of the catalogue: « 49 trucs manquants côté ROMDeck » (GameSourceHub 0.1.426 lists 141 platforms, ROMDeck knew
98). Each machine below was read in the MAME build ROMDeck installs (Flathub org.mamedev.MAME, test machine):
``-listmedia <machine>`` gives the media option for each file extension, ``-listxml`` the driver status and the parent
set a clone needs. The machine's own ROM set (and its parent's) is required like any MAME machine set: ROMDeck blocks the
launch until it is in the BIOS folder (GameSourceHub provides the sets it is allowed to). Pure data: no import.

A driver MAME itself marks « preliminary » is registered with that warning: the game may not run in MAME today.
None of these machines has been launched on the test machine yet (no game and no machine set there).
"""

# id (GameSourceHub's), label, MAME machine, required sets (the machine's own first, then a clone's parent and the ROM
# sets of its default devices: test machine, 03/12/2026, MAME started with no game listed them, « NOT FOUND (tried in
# a2diskiing apple2e) »), MAME driver status, {extension: media option}
MAME_COMPUTERS = (
    ("abc800", "Luxor ABC 800", "abc800c", ("abc800c",), "good",
     {".bac": "-quik", ".dsk": "-flop1", ".img": "-flop1"}),
    ("acornatom", "Acorn Atom", "atom", ("atom",), "good",
     {".atm": "-quik", ".tap": "-cass", ".uef": "-cass", ".csw": "-cass", ".40t": "-flop", ".dsk": "-flop"}),
    ("adam", "Coleco Adam", "adam", ("adam", "adam_kb", "adam_prn", "adam_ddp", "adam_fdc"), "good",
     {".ddp": "-cass1", ".dsk": "-flop1", ".col": "-cart1", ".rom": "-cart1", ".bin": "-cart1"}),
    ("amstradpcw", "Amstrad PCW", "pcw8256", ("pcw8256",), "preliminary", {".dsk": "-flop"}),
    ("apple1", "Apple I", "apple1", ("apple1",), "good", {".snp": "-dump"}),
    # GameSourceHub provides apple2e.zip (Apple //e), not the enhanced apple2ee set (03/12/2026).
    ("apple2", "Apple II", "apple2e", ("apple2e", "a2diskiing", "d2fdc"), "good",
     {ext: "-flop1" for ext in (".dsk", ".do", ".po", ".nib", ".woz", ".d13", ".edd")}),
    ("apple2gs", "Apple IIGS", "apple2gs", ("apple2gs",), "good",
     {".2mg": "-flop3", ".po": "-flop3", ".woz": "-flop3", ".dc42": "-flop3",
      ".dsk": "-flop1", ".do": "-flop1", ".nib": "-flop1"}),
    ("aquarius", "Mattel Aquarius", "aquarius", ("aquarius",), "good",
     {".rom": "-cart1", ".bin": "-cart1", ".caq": "-cass"}),
    ("archimedes", "Acorn Archimedes", "aa310", ("aa310",), "preliminary",
     {".adf": "-flop", ".apd": "-flop", ".jfd": "-flop", ".hfe": "-flop"}),
    ("bbcmicro", "BBC Micro", "bbcb", ("bbcb", "saa5050", "bbc_acorn8271"), "imperfect",
     {".ssd": "-flop1", ".dsd": "-flop1", ".adl": "-flop1", ".uef": "-cass", ".csw": "-cass", ".rom": "-rom1"}),
    ("bk", "Elektronika BK", "bk0010", ("bk0010",), "preliminary", {".bin": "-quik"}),
    ("casio_loopy", "Casio Loopy", "casloopy", ("casloopy",), "preliminary", {".bin": "-cart"}),
    ("camputerslynx", "Camputers Lynx", "lynx48k", ("lynx48k",), "good", {".tap": "-cass"}),
    ("dragon32", "Dragon 32/64", "dragon32", ("dragon32",), "good",
     {".ccc": "-cart", ".rom": "-cart", ".cas": "-cass", ".vdk": "-flop1", ".dsk": "-flop1", ".dmk": "-flop1"}),
    ("einstein", "Tatung Einstein", "einstein", ("einstein",), "good", {".dsk": "-flop1", ".com": "-quik"}),
    ("electron", "Acorn Electron", "electron", ("electron",), "imperfect",
     {".uef": "-cass", ".csw": "-cass", ".ssd": "-flop", ".dsd": "-flop", ".adl": "-flop", ".rom": "-cart1"}),
    ("enterprise", "Enterprise 64/128", "ep128", ("ep128", "ep64"), "imperfect", {".bin": "-cart", ".rom": "-cart"}),
    ("fm7", "Fujitsu FM-7", "fm7", ("fm7",), "good", {".d77": "-flop1", ".d88": "-flop1", ".t77": "-cass"}),
    ("fmtowns", "Fujitsu FM Towns", "fmtowns", ("fmtowns",), "preliminary",
     {".chd": "-cdrm", ".cue": "-cdrm", ".iso": "-cdrm", ".toc": "-cdrm", ".d88": "-flop1", ".d77": "-flop1"}),
    ("galaksija", "Galaksija", "galaxy", ("galaxy",), "good", {".gal": "-dump", ".gtp": "-cass"}),
    ("interact", "Interact Family Computer", "interact", ("interact",), "imperfect", {".k7": "-cass", ".cin": "-cass"}),
    ("kaypro2", "Kaypro II", "kayproii", ("kayproii",), "imperfect",
     {".kay": "-flop1", ".dsk": "-flop1", ".com": "-quik"}),
    ("mtx512", "Memotech MTX512", "mtx512", ("mtx512",), "good", {".mtx": "-dump", ".run": "-quik", ".rom": "-cart1"}),
    ("orao", "PEL Varaždin Orao", "orao", ("orao",), "preliminary", {".tap": "-cass"}),
    ("pc88", "NEC PC-8801", "pc8801", ("pc8801",), "preliminary",
     {".d88": "-flop1", ".d77": "-flop1", ".xdf": "-flop1", ".hdm": "-flop1"}),
    ("samcoupe", "SAM Coupé", "samcoupe", ("samcoupe",), "good",
     {".mgt": "-flop1", ".dsk": "-flop1", ".tzx": "-cass", ".tap": "-cass"}),
    ("sharpmz700", "Sharp MZ-700", "mz700", ("mz700",), "good", {".mzf": "-cass", ".m12": "-cass", ".mzt": "-cass"}),
    ("sinclairql", "Sinclair QL", "ql", ("ql",), "good", {".mdv": "-utap1", ".mdr": "-utap1", ".rom": "-cart"}),
    ("sorcerer", "Exidy Sorcerer", "sorcerer", ("sorcerer",), "good",
     {".snp": "-quik", ".tape": "-cass1", ".rom": "-cart"}),
    ("ti99", "TI-99/4A", "ti99_4a", ("ti99_4a",), "good", {".rpk": "-cart"}),
    # GameSourceHub provides trs80.zip (Model I, Level I BASIC), not trs80l2's (03/12/2026).
    ("trs80", "Tandy TRS-80", "trs80", ("trs80",), "good",
     {".cas": "-cass"}),   # Level I takes tapes only (MAME -listmedia trs80)
    ("vz200", "VTech Laser VZ200", "vz200", ("vz200", "laser210"), "good", {".vz": "-dump", ".cas": "-cass"}),
    ("z1013", "Robotron Z 1013", "z1013", ("z1013",), "good", {".z80": "-dump"}),
)

# Catalogue platforms with no emulator ROMDeck can install and run on Linux today (02/12/2026). They are known, so
# their games are recognised and the page says why they cannot be launched, instead of « unknown platform ».
NO_EMULATOR = (
    ("ps5", "PlayStation 5", "Aucun émulateur PS5 jouable sous Linux"),
    ("switch2", "Nintendo Switch 2", "Aucun émulateur Switch 2"),
    ("xboxone", "Microsoft Xbox One", "Aucun émulateur Xbox One"),
    ("wangvs", "Wang VS", "Aucun émulateur Wang VS jouable"),
    ("ngage", "Nokia N-Gage", "EKA2L1 n’a pas encore de version installable par ROMDeck"),
    ("laserdisc", "LaserDisc", "Hypseus Singe n’a pas encore de version installable par ROMDeck"),
    ("actionmax", "Action Max", "Aucun émulateur Action Max installable"),
    ("supercontrolstation", "Super Control Station", "Aucun émulateur connu"),
    # 17/11/2026: GameSourceHub publishes lone .bin dumps, not the MAME sets (gnw_*.zip, with the LCD screen
    # artwork) MAME loads, nor the libretro gw core EmuDeck uses.
    ("gameandwatch", "Game & Watch", "GameSourceHub publie des vidages que MAME ne charge pas (il lui faut les sets gnw_*.zip)"),
    ("gp32", "GamePark GP32", "Le pilote MAME de la GP32 n’accepte aucun support de jeu"),
)


# Commands MAME types once the machine is ready, for media a player would load from the keyboard (« \\n » is Return
# for MAME). Only commands seen working on the test machine are listed.
AUTOBOOT = {
    # 03/12/2026, « 3D Lunattack » (.cas): DragonDOS stops at « OK »; CLOADM loads the machine-code program, EXEC runs it.
    "dragon32": {".cas": ("3", "CLOADM:EXEC\\n")},
}


# Options given to the machine before the game. Apple //e: slot 4's default card (a Mockingboard with a speech chip,
# votrsc01a) is left empty; games boot without it and its ROM is one less file to find.
MACHINE_OPTIONS = {"apple2": ("-sl4", "")}


def autoboot_table() -> dict:
    return {system: {ext: list(value) for ext, value in rows.items()} for system, rows in AUTOBOOT.items()}


def media_table() -> dict:
    return {row[0]: dict(row[5]) for row in MAME_COMPUTERS}
