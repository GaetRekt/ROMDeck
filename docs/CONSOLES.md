# Consoles prises en charge

**Français** · [English](CONSOLES.en.md)

146 consoles et ordinateurs sont reconnus par ROMDeck. **96 ont été vérifiés** par un lancement réel depuis Steam (écran titre atteint) sur la machine de test ; les autres sont pris en charge par le code mais pas encore essayés avec un jeu.

Le dossier est celui de la convention EmuDeck / ES-DE, sous le dossier des ROMs. Les émulateurs sont proposés dans cet ordre ; ROMDeck n’installe un émulateur qu’après confirmation.

Ce fichier est généré par `python3 scripts/consoles_doc.py`.

## Nintendo

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| Game & Watch | — | `gameandwatch` |  |  |
| Nintendo Entertainment System | ✅ | `nes` | `.nes` `.unf` `.zip` | retroarch, mesen, punes |
| Famicom Disk System | ✅ | `fds` | `.fds` `.zip` | retroarch, mesen |
| Super Nintendo | ✅ | `snes` | `.sfc` `.smc` `.zip` | retroarch, mesen, snes9x, bsnes |
| Satellaview | ✅ | `satellaview` | `.bs` `.sfc` `.smc` `.zip` | retroarch |
| Sufami Turbo | ✅ | `sufamiturbo` | `.st` `.sfc` `.smc` `.zip` | retroarch |
| Nintendo 64 | ✅ | `n64` | `.n64` `.z64` `.v64` `.zip` | rmg, gopher64, retroarch, simple64 |
| Nintendo Virtual Boy | ✅ | `virtualboy` | `.7z` `.bin` `.vb` `.vboy` `.zip` | retroarch |
| Game Boy | ✅ | `gb` | `.gb` `.zip` | retroarch, mesen, mgba, sameboy |
| Game Boy Color | ✅ | `gbc` | `.gbc` `.zip` | retroarch, mesen, mgba, sameboy |
| Game Boy Advance | ✅ | `gba` | `.gba` `.zip` | mgba, retroarch, mesen |
| Pokémon Mini | ✅ | `pokemini` | `.min` `.zip` | retroarch |
| Nintendo DS | ✅ | `nds` | `.nds` | melonDS, retroarch |
| Nintendo 3DS | ✅ | `3ds` | `.3ds` `.3dsx` `.cci` `.cxi` `.elf` | azahar, lime3ds |
| GameCube | ✅ | `gc` | `.ciso` `.dol` `.elf` `.gcm` `.gcz` `.iso` `.m3u` `.nkit` `.rvz` `.wad` `.wbfs` `.wia` | dolphin-emu |
| Nintendo Wii | ✅ | `wii` | `.ciso` `.dol` `.elf` `.gcm` `.gcz` `.iso` `.json` `.m3u` `.nkit` `.rvz` `.wad` `.wbfs` `.wia` | dolphin-emu |
| Metroid Prime Trilogy / PrimeHack | — | `primehacks` | `.ciso` `.dol` `.elf` `.gcm` `.gcz` `.iso` `.m3u` `.nkit` `.rvz` `.wad` `.wbfs` `.wia` | primehack |
| Nintendo Wii U | ✅ | `wiiu` | `.elf` `.rpx` `.wad` `.wua` `.wud` `.wux` | cemu |
| Nintendo Switch | ✅ | `switch` | `.kp` `.nca` `.nro` `.nso` `.nsp` `.nsz` `.xci` | eden, ryujinx, lichii |
| Nintendo Switch 2 | — | `switch2` |  |  |

## Sega

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| Sega SG-1000 | ✅ | `sg1000` | `.bin` `.sg` `.zip` | retroarch, ares |
| Sega Master System | ✅ | `mastersystem` | `.sms` `.zip` | retroarch, mesen |
| Sega Game Gear | ✅ | `gamegear` | `.gg` `.zip` | retroarch, mesen |
| Sega Mega Drive | ✅ | `genesis` | `.md` `.gen` `.smd` `.zip` | retroarch, ares, blastem |
| Sega Pico | ✅ | `pico` | `.bin` `.md` `.zip` | retroarch, ares |
| Sega CD | ✅ | `segacd` | `.7z` `.bin` `.chd` `.cue` `.iso` `.m3u` `.zip` | retroarch |
| Sega 32X | ✅ | `sega32x` | `.32x` `.7z` `.bin` `.md` `.smd` `.zip` | retroarch |
| Sega Saturn | ✅ | `saturn` | `.chd` `.cue` `.iso` `.m3u` | retroarch, mednafen, ares |
| Dreamcast | ✅ | `dreamcast` | `.chd` `.gdi` `.cdi` | flycast, retroarch |
| Sega NAOMI | ✅ | `naomi` | `.bin` `.chd` `.dat` `.lst` `.zip` | flycast, retroarch |
| Sega Model 2 | — | `model2/roms` | `.zip` | model2 |
| Sega Model 3 | — | `model3` | `.zip` | supermodel |

## Sony

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| PlayStation | ✅ | `psx` | `.chd` `.cue` `.pbp` `.m3u` `.exe` | duckstation, retroarch |
| PlayStation 2 | ✅ | `ps2` | `.chd` `.iso` `.cso` `.gz` `.elf` `.cue` `.bin` | pcsx2 |
| PlayStation 3 | ✅ | `ps3` | `.pkg` `.iso` `.self` `.elf` | rpcs3 |
| PlayStation 4 | — | `ps4` | `.bin` | shadps4 |
| PlayStation 5 | — | `ps5` |  |  |
| PlayStation Portable | ✅ | `psp` | `.iso` `.cso` `.pbp` | ppsspp |
| PlayStation Vita | ✅ | `psvita` | `.vpk` | vita3k |

## Microsoft

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| Xbox | ✅ | `xbox` | `.iso` `.xiso` `.xbe` | xemu |
| Xbox 360 | ✅ | `xbox360` | `.iso` `.xex` `.zar` | xenia |
| Microsoft Xbox One | — | `xboxone` |  |  |

## NEC

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| PC Engine | ✅ | `pcengine` | `.pce` `.chd` `.cue` | retroarch, mesen |
| PC Engine SuperGrafx | ✅ | `supergrafx` | `.pce` `.sgx` `.zip` | retroarch |
| PC Engine CD | ✅ | `pcenginecd` | `.7z` `.bin` `.ccd` `.chd` `.cue` `.img` `.iso` `.m3u` `.zip` | retroarch |
| NEC PC-FX | ✅ | `pcfx` | `.ccd` `.chd` `.cue` `.iso` `.toc` `.m3u` | retroarch |
| NEC PC-98 | ✅ | `pc98` | `.2hd` `.88d` `.98d` `.cmd` `.d88` `.d98` `.dup` `.fdd` `.fdi` `.hdd` `.hdi` `.hdm` `.hdn` `.nhd` `.tfd` `.thd` `.xdi` `.zip` | retroarch |

## SNK

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| Neo Geo | ✅ | `neogeo` | `.zip` | retroarch |
| Neo Geo CD | ✅ | `neogeocd` | `.chd` `.cue` `.iso` `.zip` | retroarch |
| Neo Geo Pocket | ✅ | `ngp` | `.7z` `.ngc` `.ngp` `.zip` | retroarch |
| Neo Geo Pocket Color | ✅ | `ngpc` | `.7z` `.ngc` `.ngp` `.zip` | retroarch |

## Atari

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| Atari 2600 | ✅ | `atari2600` | `.a26` `.bin` `.rom` | stella, retroarch |
| Atari 5200 | ✅ | `atari5200` | `.a52` `.bin` `.rom` | retroarch |
| Atari 7800 | ✅ | `atari7800` | `.a78` `.bin` | a7800, retroarch |
| Atari 8-bit | ✅ | `atari800` | `.atr` `.xfd` `.atx` `.cas` | atari800, retroarch |
| Atari Lynx | ✅ | `atarilynx` | `.7z` `.bin` `.lnx` `.zip` | retroarch |
| Atari Jaguar | ✅ | `atarijaguar` | `.abs` `.cdi` `.cof` `.cue` `.j64` `.jag` `.rom` `.zip` | bigpemu, virtualjaguar, retroarch |
| Atari Jaguar CD | — | `atarijaguarcd` | `.abs` `.cdi` `.cof` `.cue` `.j64` `.jag` `.rom` `.zip` | bigpemu |
| Atari ST | ✅ | `atarist` | `.st` `.msa` `.stx` `.dim` `.ipf` | hatari |

## Commodore

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| Commodore PET | ✅ | `pet` | `.prg` `.p00` `.d64` `.d80` `.d82` `.t64` `.tap` | vice |
| Commodore VIC-20 | ✅ | `vic20` | `.20` `.40` `.60` `.70` `.a0` `.b0` `.cmd` `.crt` `.d64` `.d6z` `.d71` `.d7z` `.d80` `.d81` `.d82` `.d8z` `.g41` `.g4z` `.g64` `.g6z` `.m3u` `.nbz` `.nib` `.p00` `.prg` `.t64` `.tap` `.vsf` `.x64` `.x6z` `.zip` | retroarch, vice |
| Commodore Max Machine | — | `maxmachine` | `.crt` | vice |
| Commodore 16 / Plus/4 | ✅ | `c16` | `.cmd` `.crt` `.d64` `.d6z` `.d71` `.d7z` `.d80` `.d81` `.d82` `.d8z` `.g41` `.g4z` `.g64` `.g6z` `.m3u` `.nbz` `.nib` `.p00` `.prg` `.t64` `.tap` `.vsf` `.x64` `.x6z` `.zip` | retroarch, vice |
| Commodore 64 | ✅ | `c64` | `.cmd` `.crt` `.d64` `.d6z` `.d71` `.d7z` `.d80` `.d81` `.d82` `.d8z` `.g41` `.g4z` `.g64` `.g6z` `.m3u` `.nbz` `.nib` `.p00` `.prg` `.t64` `.tap` `.vsf` `.x64` `.x6z` `.zip` | retroarch, vice |
| Commodore Amiga | ✅ | `amiga` | `.7z` `.adf` `.adz` `.ccd` `.chd` `.cue` `.dms` `.fdi` `.hdf` `.hdz` `.info` `.ipf` `.iso` `.lha` `.m3u` `.mds` `.nrg` `.slave` `.uae` `.zip` | retroarch, amiberry |
| Commodore Amiga 600 | ✅ | `amiga600` | `.7z` `.adf` `.adz` `.ccd` `.chd` `.cue` `.dms` `.fdi` `.hdf` `.hdz` `.info` `.ipf` `.iso` `.lha` `.m3u` `.mds` `.nrg` `.slave` `.uae` `.zip` | retroarch, amiberry |
| Commodore Amiga 1200 | ✅ | `amiga1200` | `.7z` `.adf` `.adz` `.ccd` `.chd` `.cue` `.dms` `.fdi` `.hdf` `.hdz` `.info` `.ipf` `.iso` `.lha` `.m3u` `.mds` `.nrg` `.slave` `.uae` `.zip` | retroarch, amiberry |
| Commodore Amiga CD32 | ✅ | `amigacd32` | `.7z` `.ccd` `.chd` `.cue` `.iso` `.m3u` `.mds` `.nrg` `.zip` | retroarch, amiberry |

## Bandai

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| Bandai WonderSwan | ✅ | `wonderswan` | `.7z` `.pc2` `.ws` `.wsc` `.zip` | retroarch |
| Bandai WonderSwan Color | ✅ | `wonderswancolor` | `.7z` `.pc2` `.ws` `.wsc` `.zip` | retroarch |

## Arcade

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| Arcade | ✅ | `arcade` | `.zip` | retroarch, mame |
| MAME | ✅ | `mame` | `.zip` `.chd` | mame, retroarch |
| FinalBurn Neo | ✅ | `fbneo` | `.zip` | retroarch |
| Sammy Atomiswave | — | `atomiswave` | `.zip` `.bin` `.lst` | flycast, retroarch |

## Ordinateurs

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| MSX | ✅ | `msx` | `.rom` `.mx1` `.mx2` `.zip` | openmsx |
| MSX2 | ✅ | `msx2` | `.rom` `.mx1` `.mx2` `.zip` | openmsx |
| Amstrad CPC | ✅ | `amstradcpc` | `.7z` `.cdt` `.dsk` `.sna` `.tap` `.zip` | retroarch |
| Amstrad PCW | — | `amstradpcw` | `.dsk` | mame |
| Sinclair ZX81 | ✅ | `zx81` | `.81` `.p` `.tzx` `.zip` | retroarch |
| Timex Sinclair 1000 | — | `timex1000` | `.p` `.81` `.tzx` | retroarch |
| Sinclair ZX Spectrum | ✅ | `zxspectrum` | `.7z` `.rzx` `.scl` `.tap` `.trd` `.tzx` `.z80` `.zip` `.zx` | retroarch |
| Sinclair QL | — | `sinclairql` | `.mdv` `.mdr` `.rom` | mame |
| SAM Coupé | — | `samcoupe` | `.mgt` `.dsk` `.tzx` `.tap` | mame |
| Tandy TRS-80 Color Computer | ✅ | `coco` | `.ccc` `.rom` `.zip` | mame |
| Dragon 32/64 | ✅ | `dragon32` | `.ccc` `.rom` `.cas` `.vdk` `.dsk` `.dmk` | mame |
| Tandy TRS-80 | — | `trs80` | `.cas` | mame |
| Tangerine Oric | ✅ | `oric` | `.tap` `.dsk` | mame |
| Apple I | — | `apple1` | `.snp` | mame |
| Apple II | — | `apple2` | `.dsk` `.do` `.po` `.nib` `.woz` `.d13` `.edd` | mame |
| Apple IIGS | — | `apple2gs` | `.2mg` `.po` `.woz` `.dc42` `.dsk` `.do` `.nib` | mame |
| BBC Micro | — | `bbcmicro` | `.ssd` `.dsd` `.adl` `.uef` `.csw` `.rom` | mame |
| Acorn Electron | — | `electron` | `.uef` `.csw` `.ssd` `.dsd` `.adl` `.rom` | mame |
| Acorn Atom | — | `acornatom` | `.atm` `.tap` `.uef` `.csw` `.40t` `.dsk` | mame |
| Acorn Archimedes | — | `archimedes` | `.adf` `.apd` `.jfd` `.hfe` | mame |
| Fujitsu FM-7 | — | `fm7` | `.d77` `.d88` `.t77` | mame |
| Fujitsu FM Towns | — | `fmtowns` | `.chd` `.cue` `.iso` `.toc` `.d88` `.d77` | mame |
| NEC PC-8801 | — | `pc88` | `.d88` `.d77` `.xdf` `.hdm` | mame |
| Sharp X68000 | ✅ | `x68000` | `.2hd` `.88d` `.cmd` `.d8` `.dim` `.dup` `.hdf` `.hdm` `.img` `.m3u` `.xdf` `.zip` | retroarch |
| Sharp MZ-700 | — | `sharpmz700` | `.mzf` `.m12` `.mzt` | mame |
| TI-99/4A | — | `ti99` | `.rpk` | mame |
| Mattel Aquarius | — | `aquarius` | `.rom` `.bin` `.caq` | mame |
| Coleco Adam | — | `adam` | `.ddp` `.dsk` `.col` `.rom` `.bin` | mame |
| Tatung Einstein | — | `einstein` | `.dsk` `.com` | mame |
| Enterprise 64/128 | — | `enterprise` | `.bin` `.rom` | mame |
| Memotech MTX512 | — | `mtx512` | `.mtx` `.run` `.rom` | mame |
| Camputers Lynx | — | `camputerslynx` | `.tap` | mame |
| Exidy Sorcerer | — | `sorcerer` | `.snp` `.tape` `.rom` | mame |
| VTech Laser VZ200 | — | `vz200` | `.vz` `.cas` | mame |
| Kaypro II | — | `kaypro2` | `.kay` `.dsk` `.com` | mame |
| Luxor ABC 800 | — | `abc800` | `.bac` `.dsk` `.img` | mame |
| Interact Family Computer | — | `interact` | `.k7` `.cin` | mame |
| Robotron Z 1013 | — | `z1013` | `.z80` | mame |
| Galaksija | — | `galaksija` | `.gal` `.gtp` | mame |
| PEL Varaždin Orao | — | `orao` | `.tap` | mame |
| Elektronika BK | — | `bk` | `.bin` | mame |
| Wang VS | — | `wangvs` |  |  |
| DOS | ✅ | `dos` | `.conf` | dosbox-staging |
| ScummVM | ✅ | `scummvm` | `.scummvm` | scummvm |
| Z-machine (Infocom) | ✅ | `zmachine` | `.z1` `.z2` `.z3` `.z4` `.z5` `.z6` `.z7` `.z8` `.zblorb` `.zlb` | scummvm |

## Autres consoles

| Console | Vérifiée | Dossier | Formats | Émulateurs |
|---|---|---|---|---|
| Fairchild Channel F | ✅ | `channelf` | `.bin` `.rom` `.zip` | retroarch |
| Magnavox Odyssey² | ✅ | `odyssey2` | `.bin` `.rom` `.zip` | retroarch |
| Mattel Intellivision | ✅ | `intellivision` | `.7z` `.bin` `.int` `.rom` `.zip` | retroarch |
| ColecoVision | ✅ | `colecovision` | `.bin` `.col` `.rom` `.zip` | retroarch |
| GCE Vectrex | ✅ | `vectrex` | `.bin` `.gam` `.vec` `.zip` | retroarch |
| Bally Astrocade | ✅ | `astrocde` | `.bin` `.zip` | mame |
| Emerson Arcadia 2001 | ✅ | `arcadia2001` | `.bin` `.zip` | mame |
| RCA Studio II | ✅ | `studio2` | `.st2` `.bin` `.rom` `.zip` | mame |
| VTech CreatiVision | ✅ | `crvision` | `.bin` `.rom` `.zip` | mame |
| Casio PV-1000 | ✅ | `pv1000` | `.bin` `.zip` | mame |
| Casio PV-2000 | ✅ | `pv2000` | `.bin` `.rom` `.col` `.zip` | mame |
| Epoch Super Cassette Vision | ✅ | `scv` | `.bin` `.zip` | mame |
| Entex Adventure Vision | ✅ | `advision` | `.bin` `.zip` | mame |
| Amstrad GX4000 | ✅ | `gx4000` | `.bin` `.cpr` `.dsk` `.zip` | retroarch |
| 3DO | ✅ | `3do` | `.chd` `.cue` `.iso` | retroarch |
| Philips CD-i | ✅ | `cdi` | `.chd` `.cue` `.iso` | retroarch, mame |
| Watara Supervision | ✅ | `supervision` | `.bin` `.sv` `.zip` | retroarch |
| Bit Corporation Gamate | ✅ | `gamate` | `.bin` `.zip` | mame |
| Hartung Game Master | ✅ | `gamemaster` | `.bin` `.zip` | mame |
| Tiger Game.com | ✅ | `gamecom` | `.bin` `.tgc` `.zip` | mame |
| Funtech Super A'Can | ✅ | `supracan` | `.bin` `.zip` | mame |
| Casio Loopy | — | `casio_loopy` | `.bin` | mame |
| GamePark GP32 | — | `gp32` |  |  |
| Nokia N-Gage | — | `ngage` |  |  |
| Super Control Station | — | `supercontrolstation` |  |  |
| LaserDisc | — | `laserdisc` |  |  |
| Action Max | — | `actionmax` |  |  |
