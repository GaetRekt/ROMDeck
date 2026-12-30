<p align="center">
  <a href="../README.md">Français</a> · <b>English</b>
</p>

<p align="center">
  <img src="../assets/brand/romdeck-banner-en.svg" width="100%" alt="ROMDeck — your retro games in Steam, with a controller">
</p>

<p align="center">
  <a href="https://github.com/GaetRekt/ROMDeck/releases"><img alt="Status: experimental alpha" src="https://img.shields.io/badge/status-experimental%20alpha-f0b429?style=for-the-badge&labelColor=0c1523"></a>
  <img alt="Verified consoles" src="https://img.shields.io/badge/verified%20consoles-96-8ce2c0?style=for-the-badge&labelColor=0c1523">
  <img alt="Emulators installed by ROMDeck" src="https://img.shields.io/badge/emulators%20installed-38-8ce2c0?style=for-the-badge&labelColor=0c1523">
  <img alt="Decky Loader" src="https://img.shields.io/badge/Decky%20Loader-plugin-8ce2c0?style=for-the-badge&labelColor=0c1523">
  <img alt="SteamOS and Linux" src="https://img.shields.io/badge/SteamOS%20%C2%B7%20Linux-Game%20Mode-8ce2c0?style=for-the-badge&labelColor=0c1523">
  <a href="../LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-8ce2c0?style=for-the-badge&labelColor=0c1523"></a>
</p>

<p align="center"><b>Your retro games in Steam's Game Mode: library, emulators, BIOS and launch, with a controller.</b></p>

<!-- ai-notice -->
> [!IMPORTANT]
> **Made with AI, as a draft.** The code and documentation in this repository were written with the help of artificial intelligence. This is not a finished product: it is here to suggest ideas and to show what is possible. Try it, borrow from it, build on it; it comes with no warranty and no promise of support.

> [!WARNING]
> ⚠️ **Experimental project, not for production use.** Tested on a test console.
> Install it on a test machine, back up your data before any update and expect bugs.
> No warranty is given.

## Contents

- [About](#about)
- [Features](#features)
- [Consoles that work](#consoles)
- [Emulators](#emulators)
- [Screenshots](#screenshots)
- [Installation](#installation)
- [Usage](#usage)
- [Settings](#settings)
- [Compatibility and limits](#compatibility-and-limits)
- [Related plugins](#related-plugins)
- [Privacy](#privacy)
- [Troubleshooting](#troubleshooting)
- [Building from source](#building-from-source)
- [License](#license)
- [Credits](#credits)

## About

**ROMDeck turns Steam's Game Mode into a retro console.** Your NES, Mega Drive, PlayStation, GameCube games and those of dozens of other consoles show up in a real library, with their box art. ROMDeck picks the right emulator, checks what is missing, adds the game to Steam and starts it with one press. Everything is done with a controller, no keyboard needed.

**Who is it for?** Players with a living-room PC, a Steam Deck or a Linux console in Game Mode, with Decky Loader, and their own retro games.

**What problem does it solve?** Playing emulated games in Game Mode usually means installing and setting up each emulator, placing BIOS files, configuring controllers and creating Steam shortcuts by hand, often with a keyboard. ROMDeck does all of this from the controller and says clearly what is missing when a game cannot start yet.

<p align="center">
  <img src="../assets/screenshots/en/parcours.gif" width="80%" alt="The catalogue, then Play again on the home page, then the game">
</p>

```mermaid
flowchart LR
  A[Your game folders] --> B(ROMDeck)
  C[GameSourceHub catalogue<br/>optional] -.-> B
  B --> D{Ready?}
  D -- emulator, BIOS,<br/>controllers OK --> E[Steam shortcut]
  D -- something is missing --> F[ROMDeck offers<br/>the fix]
  F --> D
  E --> G((Play))
```

- **On your device, nothing else**: ROMDeck is a Decky Loader plugin. Its data stays in its own folder; your games, BIOS and saves stay in your folders.
- **Limited, adjustable network use**: by default, only the checks for updates, its own and those of the emulators; the rest follows your requests ([details](#privacy)).
- **Steam stays in charge**: ROMDeck only touches the shortcuts it created, and keeps the artwork set by you or by another plugin.
- **Nothing is deleted behind your back**: no game, save, BIOS or shortcut is removed without your confirmation.

To go further: [the architecture](../docs/ARCHITECTURE.en.md).

## Features

| | |
|---|---|
| 🎮 **Controller first** | A to confirm, B to go back, LB/RB to switch tabs, LT/RT to turn pages. Made for a living-room screen. |
| 📚 **A real library** | Your game folders are scanned: console recognised, box art, last session, filters (never played, multiplayer, by letter). A moved game is found again on its own. |
| ▶️ **Play with one press** | "Play" starts the game through Steam when everything is ready. Otherwise ROMDeck says exactly what is missing and how to fix it. |
| 🧩 **Emulators and BIOS** | The right emulator is offered for each console and installed once you confirm, without administrator rights. Your BIOS files are recognised by their fingerprint. |
| 🪄 **Automatic setup** | "Set up everything" shows what will be installed, then installs and sets up emulators and BIOS after a single confirmation; "Repair automatically" fixes a failed launch. |
| 📦 **No Flatpak needed, whatever the system** | 25 emulators exist as official portable builds (RetroArch, PCSX2, Dolphin, DuckStation, PPSSPP, RPCS3, Ryubing, Cemu, xemu…), checked before installing against the project's fingerprint when it publishes one. |
| 🔄 **Emulators up to date by themselves** | Every 6 hours by default, never during a game: portable builds and Flathub emulators update by themselves, saves copied first. |
| 🌍 **Play together over the network** | RetroArch, Flycast and Dolphin netplay, Eden and Azahar rooms, PSP ad hoc, Switch local wireless through Ryubing (public games and private groups), with DeckLink friends. |
| 🕹️ **Controllers per game** | Players, ports, controller type and buttons, saved for each game, and reversible. |
| 💾 **Protected saves** | Save location per emulator, snapshots, and an automatic copy before every emulator update. |
| 🟦 **Built into Steam** | Steam shortcuts with the game's own artwork (console-case format as an option), a Quick Access panel during the game, the emulator's menu with the controller (Select + Start for RetroArch, Select + R3 for PCSX2, DuckStation and PPSSPP). |
| 🔍 **Diagnostics** | For each game ROMDeck says what is missing and keeps the end of what the emulator wrote at the last launch: an emulator that closes at once leaves its reason. |
| 🌐 **Optional catalogue** | Connected to a GameSourceHub service, the **Catalogue** tab browses retro games, console by console. Without it, everything else works. |

<h2 id="consoles">Consoles that work</h2>

<!-- consoles-en:start (generated by scripts/consoles_doc.py) -->
**96 consoles verified** out of 146 recognised: a game launched from Steam reached its title screen on the test machine. Details (formats, emulators) are in [docs/CONSOLES.en.md](../docs/CONSOLES.en.md).

| | Verified ✅ | Recognised, not tried yet |
|---|---|---|
| **Nintendo** | Nintendo Entertainment System · Famicom Disk System · Super Nintendo · Satellaview · Sufami Turbo · Nintendo 64 · Nintendo Virtual Boy · Game Boy · Game Boy Color · Game Boy Advance · Pokémon Mini · Nintendo DS · Nintendo 3DS · GameCube · Nintendo Wii · Nintendo Wii U · Nintendo Switch | Game & Watch · Metroid Prime Trilogy / PrimeHack · Nintendo Switch 2 |
| **Sega** | Sega SG-1000 · Sega Master System · Sega Game Gear · Sega Mega Drive · Sega Pico · Sega CD · Sega 32X · Sega Saturn · Dreamcast · Sega NAOMI | Sega Model 2 · Sega Model 3 |
| **Sony** | PlayStation · PlayStation 2 · PlayStation 3 · PlayStation Portable · PlayStation Vita | PlayStation 4 · PlayStation 5 |
| **Microsoft** | Xbox · Xbox 360 | Microsoft Xbox One |
| **NEC** | PC Engine · PC Engine SuperGrafx · PC Engine CD · NEC PC-FX · NEC PC-98 | — |
| **SNK** | Neo Geo · Neo Geo CD · Neo Geo Pocket · Neo Geo Pocket Color | — |
| **Atari** | Atari 2600 · Atari 5200 · Atari 7800 · Atari 8-bit · Atari Lynx · Atari Jaguar · Atari ST | Atari Jaguar CD |
| **Commodore** | Commodore PET · Commodore VIC-20 · Commodore 16 / Plus/4 · Commodore 64 · Commodore Amiga · Commodore Amiga 600 · Commodore Amiga 1200 · Commodore Amiga CD32 | Commodore Max Machine |
| **Bandai** | Bandai WonderSwan · Bandai WonderSwan Color | — |
| **Arcade** | Arcade · MAME · FinalBurn Neo | Sammy Atomiswave |
| **Computers** | MSX · MSX2 · Amstrad CPC · Sinclair ZX81 · Sinclair ZX Spectrum · Tandy TRS-80 Color Computer · Dragon 32/64 · Tangerine Oric · Sharp X68000 · DOS · ScummVM · Z-machine (Infocom) | Amstrad PCW · Timex Sinclair 1000 · Sinclair QL · SAM Coupé · Tandy TRS-80 · Apple I · Apple II · Apple IIGS · BBC Micro · Acorn Electron · Acorn Atom · Acorn Archimedes · Fujitsu FM-7 · Fujitsu FM Towns · NEC PC-8801 · Sharp MZ-700 · TI-99/4A · Mattel Aquarius · Coleco Adam · Tatung Einstein · Enterprise 64/128 · Memotech MTX512 · Camputers Lynx · Exidy Sorcerer · VTech Laser VZ200 · Kaypro II · Luxor ABC 800 · Interact Family Computer · Robotron Z 1013 · Galaksija · PEL Varaždin Orao · Elektronika BK · Wang VS |
| **Other consoles** | Fairchild Channel F · Magnavox Odyssey² · Mattel Intellivision · ColecoVision · GCE Vectrex · Bally Astrocade · Emerson Arcadia 2001 · RCA Studio II · VTech CreatiVision · Casio PV-1000 · Casio PV-2000 · Epoch Super Cassette Vision · Entex Adventure Vision · Amstrad GX4000 · 3DO · Philips CD-i · Watara Supervision · Bit Corporation Gamate · Hartung Game Master · Tiger Game.com · Funtech Super A'Can | Casio Loopy · GamePark GP32 · Nokia N-Gage · Super Control Station · LaserDisc · Action Max |
<!-- consoles-en:end -->

<h2 id="emulators">Emulators</h2>

<!-- emulators-en:start (generated by scripts/emulators_doc.py) -->
**38 emulators installed by ROMDeck** out of 45 supported, without administrator rights. **25 exist as official portable builds**: they install even without Flatpak, whatever the system. **38 update by themselves**, never during a game.

Updated automatically as portable builds: RetroArch, Mesen, puNES, RMG, Gopher64, mGBA, melonDS, Azahar, Dolphin, Cemu, Eden, Ryubing, Lichii BC-250, xemu, Xenia Canary, Flycast, DuckStation, PCSX2, RPCS3, PPSSPP, Vita3K, openMSX, Atari800, DOSBox Staging, Amiberry; and every Flathub emulator. Details per emulator: [docs/EMULATORS.en.md](../docs/EMULATORS.en.md).
<!-- emulators-en:end -->

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="../assets/screenshots/en/accueil.jpg" alt="Home"><br><sub><b>Home</b> — resume a game, recent games</sub></td>
    <td width="50%"><img src="../assets/screenshots/en/bibliotheque.jpg" alt="Library"><br><sub><b>Library</b> — your games, console by console</sub></td>
  </tr>
  <tr>
    <td><img src="../assets/screenshots/en/fiche-jeu.jpg" alt="Game page"><br><sub><b>Game page</b> — "Play" with one press</sub></td>
    <td><img src="../assets/screenshots/en/manettes.jpg" alt="Controllers"><br><sub><b>Controllers</b> — players and controller type before playing</sub></td>
  </tr>
  <tr>
    <td><img src="../assets/screenshots/en/decouvrir.jpg" alt="Catalogue"><br><sub><b>Catalogue</b> — the games of the service, with their box art</sub></td>
    <td><img src="../assets/screenshots/en/fiche-catalogue.jpg" alt="Catalogue page"><br><sub><b>Catalogue page</b> — description, screenshots and versions</sub></td>
  </tr>
  <tr>
    <td><img src="../assets/screenshots/en-jeu.jpg" alt="A game"><br><sub><b>In game</b> — started by Steam, full screen</sub></td>
    <td><img src="../assets/screenshots/en/parametres.jpg" alt="Settings"><br><sub><b>Settings</b> — folders, saves, options</sub></td>
  </tr>
</table>

<p align="center"><a href="../docs/GALLERY.en.md"><b>See all screenshots →</b></a><br><sub>Screenshots from December 2026, with freely distributed games. The interface follows Steam's language (French or English).</sub></p>

## Installation

1. Install [Decky Loader](https://decky.xyz) on your machine (SteamOS or Linux in Game Mode).
2. Download `ROMDeck-…-decky.zip` from the [latest release](https://github.com/GaetRekt/ROMDeck/releases).
3. In Decky: **Settings › Developer › Install plugin from ZIP**.
4. Open the Quick Access menu (**⋯** button), Decky tab, **ROMDeck › Open Consoles**, then add your game folders in **Settings › Folders**.

Later updates are done from **Settings › Updates**. The [installation guide](../docs/INSTALLATION.en.md) explains how to check the archive; to go back, reinstall the archive of the version you want.

## Usage

1. **Library**: your scanned games, by console, with filters and search. Open a game's page.
2. **Game page**: "Play" when everything is ready; otherwise "Requirements and diagnostics" says what is missing (emulator, BIOS, controllers) and offers the fix.
3. **Systems**: the state of each console and its emulator, installed once you confirm.
4. **Catalogue** (optional): the games of the GameSourceHub service, console by console.
5. **Downloads** and **Settings**: running tasks, folders, saves, updates.

| Button | Action |
|:---:|---|
| **A** / **B** | confirm / go back |
| **LB** / **RB** | previous / next tab |
| **LT** / **RT** | previous / next page |
| **Y** | reset the filters (Catalogue) |

Every screen is described in the [user guide](../docs/USER-GUIDE.md).

## Settings

Everything is set with the controller in the **Settings** tab, in sections:

| Section | What it sets |
|---|---|
| Folders and providers | ROM, BIOS and save folders, install folder, temporary downloads, catalogue address (optional), allowed HTTPS download domains |
| Game saves | location per emulator, declaration of the saves to Ludusavi |
| Local scan | folder scan, library check, import of EmulationStation lists |
| Steam integration | collections per console, console box covers, "Consoles" entry in the Steam menu, "Library only", official portable emulators, libretro artwork, network name, Nintendo buttons |
| Advanced settings | RomM server and debrid service (optional), how often the catalogue is refreshed, image cache, SHA-256 fingerprint limit |
| Disk space | kept downloads and safety copies, with what each clean-up frees |
| Export or import settings | one settings file, without any key or token |
| Update | ROMDeck: checked every 6 h, installed by Decky Loader once you confirm. Emulators: automatic or not, how often, return to an emulator's previous version |

## Compatibility and limits

- **Systems**: SteamOS or Linux in Steam's Game Mode, with Decky Loader, on an x86-64 processor. Tried on a test virtual machine and on a Linux living-room console; other setups are not qualified.
- **Consoles**: only consoles marked ✅ have a game verified up to its title screen; the others are recognised but not tried yet ([details](../docs/CONSOLES.en.md)).
- **Your files**: ROMDeck provides no game, BIOS, firmware or key; some consoles do not start without yours.
- **Emulators**: a few portable builds do not start some games yet; the state of each one is in [docs/EMULATORS.en.md](../docs/EMULATORS.en.md).
- **Network play**: both players need the same game and a compatible emulator version; over the Internet it goes through DeckLink.
- **New Steam client and Decky Loader 4**: with the December 2026 Steam client, use Decky Loader 4.0 (Decky 3.3.1 no longer loads its interface with that client); under Decky 4, stopping and reloading ROMDeck takes less than a second.
- **Alpha status**: the interface and settings may change from one version to the next; changes are in the [changelog](../CHANGELOG.en.md).

## Related plugins

ROMDeck works alone. It does not take over when another plugin has a window open.

| Plugin | What goes between them | When it is missing |
|---|---|---|
| [DeckLink](https://github.com/GaetRekt/DeckLink) | Your friends see what you play (console, emulator) and join your network games (netplay, rooms, Switch local wireless); a game's Steam page shows the friends playing it. | Local network and public rooms only; no friends shown. |
| [SplitDeck](https://github.com/GaetRekt/SplitDeck) | Sister plugin bringing split screen to PC games that lack it; nothing goes between the two. | Nothing changes. |
| [GameDeck](https://github.com/GaetRekt/GameDeck) | The store for PC games; ROMDeck's "Consoles" entry sits next to it in Steam's menu. ROMDeck can also offer it your ROMs and hand it the installation of a PC port; GameDeck does not use this yet. | The "Consoles" entry comes after Library. |
| [NovaHome](https://github.com/GaetRekt/NovaHome) | ROMDeck's games appear in its common store and its search, where they can be installed and started. | Nothing changes: everything is done from ROMDeck. |
| [ConsoleDeck](https://github.com/GaetRekt/ConsoleDeck) | Takes ROMDeck's notifications into its queue and tells it when to stay silent. | Ordinary Steam notifications. |

The optional catalogue comes from a GameSourceHub service ([contract](../docs/GAMESOURCEHUB.en.md)).

## Privacy

- **What is stored**: everything stays on the console, in the plugin's data folder (`~/homebrew/data/ROMDeck`): SQLite database, settings, logs, tasks, image cache, safety copies. Games, BIOS and saves stay in your folders; ROMDeck writes there for an install, import or restore you confirm. Two automatic exceptions, never replacing a game file or a BIOS: it copies BIOS files you already have elsewhere on the console into your BIOS folder, and it declares your games' saves to Ludusavi when that tool is set up (can be turned off in **Settings › Saves**). A RomM token or a debrid key is kept in a file only ROMDeck can read (0600), never shown, logged or exported.
- **What goes out on the network**: by default, a check for ROMDeck and emulator updates every 6 h (Flathub or the project's official release page); emulators update by themselves, never during a game. Both can be turned off in **Settings › Updates**. Everything else follows your choices: installing an emulator, the GameSourceHub catalogue and the downloads it allows, public rooms, libretro artwork, PS3/Xbox 360 game patches, a RomM server, a debrid service.
- **Transport**: HTTPS, except the public RetroArch and PPSSPP room lists (read over HTTP), a RomM server on your local network and the phone entry page. The checksum published by the source is verified when there is one; a few emulators and some catalogue files have none, and ROMDeck then measures its own.
- **No analytics**, no account, no upload of your game list. The diagnostic report you export carries no private path and no secret.

## Troubleshooting

<details>
<summary><b>Does ROMDeck provide games or BIOS files?</b></summary>

No. You use your own files. With a GameSourceHub catalogue, ROMDeck only downloads what that service declares allowed, and checks every file before installing it.
</details>

<details>
<summary><b>Do I need EmuDeck, RetroDECK or ES-DE?</b></summary>

No. ROMDeck recognises their folders if they are there, and works just as well without them.
</details>

<details>
<summary><b>Is Flatpak needed? What about emulator updates?</b></summary>

No. Without Flatpak, ROMDeck installs the emulator's official portable build in `~/Applications`, after checking its fingerprint when the project publishes one; with Flatpak, it takes Flathub, unless "Official portable emulators" is on. "Update emulators automatically" (on by default) updates them every 6 h, never during a game; how often can be set. An emulator installed by EmuDeck or by the system stays as it is. The full list is in [docs/EMULATORS.en.md](../docs/EMULATORS.en.md).
</details>

<details>
<summary><b>And without GameSourceHub?</b></summary>

Everything works except the Catalogue tab: library, emulators, BIOS, controllers, Steam, saves. "Library only" mode hides Catalogue, and an option shows public box art (libretro) for games without a catalogue entry.
</details>

<details>
<summary><b>A game does not start, what now?</b></summary>

Open its page: the "Requirements and diagnostics" group says what blocks it and offers the fix. "Export this game's diagnostic" creates a report without private paths, to attach to a bug report.
</details>

<details>
<summary><b>Does it work with other Decky plugins?</b></summary>

Yes. ROMDeck does not take over when another plugin has a window open. With [DeckLink](https://github.com/GaetRekt/DeckLink), your friends see what you are playing; without it, nothing changes.
</details>

## Building from source

You need Node.js 20 or newer, npm and Python 3.10 or newer.

```bash
npm ci --ignore-scripts                                          # locked dependencies
npm run typecheck && npm run build                               # TypeScript check, then dist/index.js
python3 scripts/check_contract.py                                # calls between the interface and the backend
python3 scripts/package.py && python3 scripts/check_artifacts.py # archives in release/
```

`release/ROMDeck-…-decky.zip` installs through Decky (**Settings › Developer › Install plugin from ZIP**).

[Contributing](../docs/CONTRIBUTING.en.md) · [Security](../docs/SECURITY.en.md) · [Changelog](../CHANGELOG.en.md)

## License

Code under the [MIT](../LICENSE) license. Games, BIOS files, firmware, keys and third-party trademarks keep their own licenses and are not part of the project.

## Credits

The interface bundles these libraries; details and full license texts are in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

| Project | Used for | License |
|---|---|---|
| [`@decky/api`](https://github.com/SteamDeckHomebrew/loader-api) | link with [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) | LGPL-2.1 |
| [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) | QR for phone text entry | MIT |
| [react-icons](https://github.com/react-icons/react-icons) | icons | MIT |
| Emulators (RetroArch and its cores, Dolphin, PCSX2, DuckStation, PPSSPP, Ryubing…) | installed on confirmation from their official sources, never bundled | the license published by each project; list: [docs/EMULATORS.en.md](../docs/EMULATORS.en.md) |
| [libretro-thumbnails](https://github.com/libretro-thumbnails/libretro-thumbnails) | optional public box art | the libretro repository's |
| [libretro-database](https://github.com/libretro/libretro-database) | No-Intro and Redump lists read on demand to recognise a game, never bundled | CC BY-SA 4.0 |
| [RPCS3 game patches](https://wiki.rpcs3.net/index.php?title=Help:Game_Patches) | PS3 patch list downloaded on demand and kept in the data folder, never bundled; authors shown under each patch | CC BY-SA 4.0 |
| EmuDeck, RetroDECK, ES-DE | folders recognised when present, nothing copied | their own |
