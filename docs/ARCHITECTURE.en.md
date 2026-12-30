# Architecture

[Français](ARCHITECTURE.md) · **English**

ROMDeck is a [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) plugin: a React interface inside Steam, a Python backend started by Decky with the user's rights, and nothing else (no system service, no administrator rights).

```text
Steam (Game Mode)
 ├── Quick Access panel (src/index.tsx)            ── resume, status, in-game controller tuning
 └── /romdeck page (src/page.tsx)                  ── Home, Library, Discover, Downloads, Systems, Settings
        │  @decky/api calls (contract checked by scripts/check_contract.py)
        ▼
 main.py ── a thread pool for calls, a task queue for long operations
        │
        ▼
 py_modules/romdeck/service.py
 ├── database.py           local SQLite database (versioned schema, copy before each migration)
 ├── scanner.py, relocate.py, discs.py      read-only inventory, moved games, multi-disc games
 ├── systems.py            console registry (folder, formats, emulators)
 ├── emulators.py, emulator_install.py      detection, launch profiles, confirmed Flathub install
 ├── controllers.py        per-game controller profiles, with a backup copy and rollback
 ├── bios.py, system_assets.py, retrobios.py   BIOS and firmware: inventory, import checked by fingerprint
 ├── installer.py, uninstall.py             atomic import, uninstall after preview and confirmation
 ├── steam.py, launcher.py                  Steam shortcuts and the launcher Steam uses
 ├── saves.py, emulator_saves.py            save snapshots, save location per emulator
 ├── jobs.py               durable task queue, cooperative cancellation, resume
 ├── download.py, netconnect.py             bounded HTTPS downloads, resuming partial files
 ├── gsh_store.py, store_install.py, game_acquisition.py   GameSourceHub catalogue (optional)
 ├── decklink.py           current game state for DeckLink (optional)
 ├── rom_handoff.py, native_ports.py        ROM placed for another plugin, native PC ports (local catalogue)
 └── diagnostics.py, game_diagnostic.py     diagnostic archives without private paths or secrets
```

## Where the data lives

Everything stays in the Decky plugin data folder (`~/homebrew/data/ROMDeck`): SQLite database, settings, logs, tasks, image cache, backup copies. Games, BIOS files and saves stay in the folders you chose; ROMDeck only writes there for an installation, an import or a restore you confirmed.

## What talks to the network

Nothing without an action from you. The only network accesses are: installing an emulator (Flathub), the GameSourceHub catalogue if it is set up, the downloads that catalogue declares allowed, checking for plugin updates, and — only if you turn the option on — libretro box art (with, once per console and month, the No-Intro or Redump list of libretro-database used to recognise the games), and the PS3 patch list when you choose “Look for patches” on a game page (RPCS3 patch server, at most once every ten minutes), and, only if you save a key, the chosen debrid service (Real-Debrid or TorBox) for hoster links. Every download uses HTTPS to an allowed domain, with a bounded size and a fingerprint checked before import. Redirects follow the same rules.

## What touches Steam

- ROMDeck creates, repairs or removes only the shortcuts it manages. A shortcut created by someone else can be linked (read only) but is never rewritten.
- It sets the box art (and the hero, logo and capsule when the catalogue provides them), without replacing an image set by you or by another plugin.
- Games start through Steam, with a small launcher that checks the requirements (BIOS, controller profile) right before starting and explains a refusal in the Quick Access panel.
- Options that are off by default: "ROMDeck · <console>" collections and a "ROMDeck" entry in the Steam menu.

## With other plugins

ROMDeck imports no other plugin's code. With DeckLink, it is the provider: it emits the `deck-presence:update` event (game started, stopped, requirements recomputed) and answers a few calls (`get_decklink_activity`, `get_decklink_invite_readiness`). It does not take the focus when another plugin has a window open, and does not write into Steam's shared containers.

For a native PC port installed by another plugin, ROMDeck offers the owned ROM of a console or of a digest (`rom_handoff.py`, bridge `romdeck.roms`, `src/romHandoff.tsx`): the player chooses it on a ROMDeck sheet, then it is placed under the expected name as a symbolic link on the same disk, as a copy otherwise; the original is never moved or changed, and the destination is checked (home folder or mounted drive, no existing file replaced). A game's page shows « Native PC version available » from a local catalogue (`native_ports.py`, `native_ports.json`: console, cartridge code or serial, digest when the project publishes it); ROMDeck installs no port and this part opens no connection.

## Security

- Paths are limited to the configured folders; system folders and the whole home folder are refused.
- No command is built from a file name; emulators are started with an argument list, never through a shell.
- Third-party archives: dangerous members (absolute paths, `..`, links) are refused, sizes are bounded.
- No automatic deletion of a ROM, save, BIOS or shortcut: only after a preview and a confirmation. The one exception is the save copies ROMDeck writes before updating an emulator: after each new copy is written, the three newest for that emulator are kept and older ones removed. The saves themselves are never touched.
- Diagnostics mask personal paths, tokens and secrets.

## Resources

The catalogue is paged and read on demand; images are cached on disk within an adjustable limit; a scan only computes the full fingerprint up to an adjustable size, beyond which a partial identity is enough to find a moved file. During a game, the panel only refreshes every 2 s and the other timers stop.
