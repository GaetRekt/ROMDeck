# Installing ROMDeck

[Français](INSTALLATION.md) · **English**

This guide covers installing a release, building from source and deploying as a developer. ROMDeck targets Decky Loader on SteamOS or a compatible Linux distribution.

## Before you start

- Install Decky Loader and check that another plugin opens correctly.
- Keep at least 2 GiB free for the plugin and its caches, more for games and firmware.
- Back up the ROMDeck data folder before any alpha upgrade.
- Never run Decky or ROMDeck with `sudo`.

## Installing a release

1. From the [releases page](https://github.com/GaetRekt/ROMDeck/releases), download the `ROMDeck-<version>-decky.zip` archive and its `.sha256` file.
2. Check the archive:

   ```bash
   sha256sum -c ROMDeck-<version>-decky.zip.sha256
   ```

3. The simplest way: Decky Loader › Settings › Developer › install a plugin from a ZIP file. Otherwise, unzip the archive (its top level holds the `ROMDeck` folder, with `plugin.json`, `main.py`, `dist/` and `py_modules/`), copy `ROMDeck` into `~/homebrew/plugins/ROMDeck`, then restart Decky Loader.
4. Open **Quick Access → Decky → ROMDeck → Open ROMDeck**.

Once installed, ROMDeck checks for new versions itself (Settings › ROMDeck update) and hands the installation to Decky Loader, which checks the archive's fingerprint.

## First start

1. In **Settings › Folders**, add the folders that hold your games with "Add a ROM folder", or pick a detected storage (EmuDeck, RetroDECK, ES-DE). ROMDeck moves nothing during a scan.
2. Choose a separate install folder if you use the catalogue.
3. In **Settings › Analysis**, scan each folder and wait for the task to finish.
4. In **Systems**, check the emulator chosen for each console and run its diagnostic.
5. Set up GameSourceHub only if you have an instance: use its ROMDeck catalogue URL and the exact HTTPS domains it announces.
6. Always preview a BIOS, firmware or key file before confirming its installation.

Native PC games are deliberately left out of Discover. Emulated home computers are treated as console systems.

## Building from source

Requirements:

- Python 3.10 or later;
- Node.js 20 or later;
- npm 10 or later;
- Git and `sha256sum` for the full workflow.

```bash
git clone https://github.com/GaetRekt/ROMDeck.git
cd ROMDeck
npm ci --ignore-scripts
npm run check
python3 scripts/package.py
python3 scripts/check_artifacts.py
```

`npm run check` runs the TypeScript typecheck, all backend tests, the RPC contract check and the frontend build. Do not publish an archive if a step fails.

## Developer deployment

After pairing Decky Toolkit with the target machine:

```bash
decky-toolkit status
decky-toolkit deploy . --build always --restart plugin
```

Deployment only replaces the plugin folder; runtime data stays separate. For an interactive development session, use `decky-toolkit dev .` on a test machine, never on your only copy of your data.

## Upgrading and rolling back

Before an upgrade:

1. finish or cancel active downloads;
2. export a diagnostic and back up the ROMDeck data folder;
3. keep the previous Decky archive until the new version is validated.

To roll back, stop Decky Loader, restore the previous `~/homebrew/plugins/ROMDeck` folder, then restore the data only if the new version ran a migration mentioned in the changelog.

## Uninstalling

Deleting `~/homebrew/plugins/ROMDeck` removes the plugin but not games, firmware or runtime data. Delete that data separately, only after checking its exact path and making a backup.

## Troubleshooting

- Plugin missing: check that `plugin.json` sits directly in `~/homebrew/plugins/ROMDeck/`.
- Blank screen: restart Decky Loader, then check the plugin logs.
- Game will not start: open **Systems** and fix the first blocking requirement shown.
- GameSourceHub unavailable: the local library stays usable; try again once the service is back.
- Controller without focus: close any Steam dialog, reopen `/romdeck`, then attach the diagnostic to an issue.
