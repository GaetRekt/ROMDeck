# ROMDeck — user guide and controller troubleshooting

[Français](GUIDE-UTILISATEUR.md) · **English**

ROMDeck opens from the Quick Access menu (Decky → ROMDeck → "Open ROMDeck"), or from the Steam button menu when the option is turned on in Settings › Steam integration. It is used entirely with a controller, in Game Mode:

| Button | Action |
|---|---|
| A | confirm |
| B | go back |
| D-pad, left stick | move the selection |
| LB / RB | previous / next tab |
| LT / RT | previous / next page of the selected filter list, otherwise of the results |
| Y (Discover) | reset the filters |

A help line at the bottom of the screen reminds you of these buttons. Text fields open Steam's on-screen keyboard; most settings are done without it.

The labels below are the English ones: the interface follows Steam's language (English or French).

ROMDeck provides no game, BIOS, firmware or proprietary key. It never deletes a ROM, a save, a BIOS or a Steam shortcut without an explicit request and a confirmation.

## The screens

### Home
- The counters sum up the library. When files are missing, the **"Missing files · show"** box opens the list of the games concerned.
- **Resume** shows your last games. When nothing needs setting up, A starts the game again through Steam; otherwise the game page opens with the selection on the play button.
- **Recently added** shows the last games installed.
- The Quick Access panel also offers "Resume: <game>", which opens the game page without starting anything.

### Library
- Search by title, filters by **platform** (only the consoles that have games), by **state** ("All games", "Missing files", "Uninstalled"), quick filters ("Never played", "Added this week", "Multiplayer") and by **letter**.
- 24 games per page; the pagination shows the page and the number of games.
- A game page starts with its box art, its console, its last session and the play button:
  - **Play** starts the game through Steam right away when the controller profile is ready (or when there is nothing to set up);
  - otherwise **Set up and play** opens the controller dialog first.
- Everything else is in folding groups: requirements and diagnostics, emulator and controllers, Steam and DeckLink, file, saves and uninstall. The groups you open are remembered.

### Controller dialog
The first screen is short: number of players, controller and controller type of each player, mode (isolated ROMDeck profile, or the emulator's current setup), then **Launch**. "Advanced options" adds the button test, calibration, rumble, button swapping, the reusable profile and controller identification.

### Discover (GameSourceHub catalogue)
Without a GameSourceHub service set up, the tab offers to add one or to continue without it (see [GAMESOURCEHUB.en.md](GAMESOURCEHUB.en.md)). It reopens the last console chosen and suggests the consoles you already have games for.

1. Choose a console (12 per page, "Next consoles"), then search for a title if you like. Under each title, a line tells close versions apart: regions, tags (disc, "Virtual Console"…) and the original name when the title appears twice.
2. **Show the game page** → choose a version → **"Check compatibility, integrity and destination"**. Nothing is downloaded at this step.
3. If GameSourceHub allows the acquisition: **"Prepare the authorised acquisition"**. When a BIOS must be chosen, the choices come in pages of 8. Those already installed are marked "already installed, matching fingerprint", and those of the game's region come first. ROMDeck never chooses for you.
4. **"Agree and prepare the console + acquire + import"** starts the operation. It shows up in Downloads.

### Downloads
Each operation shows its type, its state (Queued, Running, Completed, Failed, Cancelled, Interrupted), its progress and its age. A Steam notification tells you when an installation ends ("Ready to play: <game>") or fails; during a game, it waits until you are back in Steam. On failure, a plain sentence sums up the problem; the "Technical detail" line keeps the exact message for a diagnostic. Operations that can be resumed offer to resume after a new check.

### Systems
Each console shows "Profile set up" or "To set up" and its number of games. The "With games" and "Profile set up" filters shorten the list. "Detect and set up automatically" looks for an installed emulator; no emulator is installed or changed without confirmation.

A missing emulator is installed after confirmation, without administrator rights: from Flathub when Flatpak is there, otherwise as its official portable build (`~/Applications`, fingerprint checked before installing). The list of emulators, their portable builds and their updates is in [EMULATORS.en.md](EMULATORS.en.md).

### Settings
Shortcuts at the top lead straight to each section. Main settings:
- **Folders**: one row per ROM, BIOS or save folder, with its state and "Remove"; "Add a ROM folder" opens Steam's folder picker. Each change is saved at once.
- **Game saves**: where each emulator saves, with "Put everything in …".
- **Analysis**: scan a folder, or "Check my library" (fingerprint of the games ROMDeck installed; nothing is changed).
- **Steam integration**: "ROMDeck · <console>" collections, an entry in the Steam menu, libretro box art for games without a catalogue entry, and "Library only" mode (without Discover), all off by default. "Official portable emulators" prefers the portable builds to Flathub even when Flatpak is there.
- **Advanced settings**: catalogue refresh, image cache size, size limit for the full fingerprint during a scan.
- **Disk space**: clean up kept downloads and backup copies, always after confirmation.
- **Export or import settings**: one file to reinstall a console or move to another machine; the import first shows what will be applied.
- **ROMDeck update**: automatic check every 6 h (one notification per new version), then "Emulators always up to date", on by default: every 6 h, never during a game, the portable emulators ROMDeck installed and the Flathub emulators are updated, saves copied first; "Update the emulators now" does it at once. EmuDeck's emulators stay managed by EmuDeck.

"Create a diagnostic" builds an archive with no private path and no secret.

## Troubleshooting

**The selection disappeared from the screen.** Press a direction: ROMDeck puts the selection back on the active tab of the menu. Steam's windows (Guide menu, Quick Access) keep control while they are open.

**The game does not see a controller.** Open **Set up controllers**, then "Advanced options" and **"Identify controllers"**, and check each player's port and emulated type. The profile can be saved for the console and restored later.

**"Close the emulator before changing its settings".** The emulator is still running (Flatpak included). Quit the game from Steam, then try again.

**"… is already open; quit the emulator before launching another game".** An instance of the same Flatpak emulator is already running; ROMDeck refuses to open a second one.

**A game is marked "File missing".** The file is no longer where it was: moved, renamed, or its drive unplugged. A game uninstalled by ROMDeck is marked "Uninstalled" instead ("Uninstalled" filter); it can be reinstalled from Discover or a local import. If it was moved into one of your ROM or install folders, open its page then **"Find the moved file"**. ROMDeck looks for a strictly identical file (same SHA-256 fingerprint) and links it to the game after confirmation, without copying or moving it.

**The Store says the page is a "stale snapshot" or comes from the offline cache.** "Check the Store" reads GameSourceHub again. An installation always needs a fresh network check.

**The emulator closes at once.** Open the game page: ROMDeck keeps the end of what the emulator wrote at the last launch (a private file, never exported), which usually gives the reason (BIOS, file, setting).

**Opening the emulator's menu in game.** Select + Start for RetroArch; Select + R3 for PCSX2, DuckStation and PPSSPP (save states, settings, quit).

**A BIOS is requested.** For proprietary content, import your own dump from the system page. ROMDeck checks its fingerprint before placing it, and only downloads one with the authorisation declared by GameSourceHub.

## Data and privacy

All data stays on the device (`~/homebrew/data/ROMDeck`). Diagnostics leave out private paths, tokens and secrets.
