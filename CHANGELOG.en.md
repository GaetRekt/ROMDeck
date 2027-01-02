# Changelog

[Français](CHANGELOG.md) · **English**

## 0.10.0-alpha.489 — the console interface (2 January 2027)

- **New interface**: ROMDeck's page follows the console theme when it is installed (one column of sections, colours read from the theme) and falls back to Steam's components without it. A theme change is followed while the page is open.
- **Settings**: one line per section instead of the grid of jump pills.
- **Catalogue**: on a game's sheet only the main buttons are filled, and the focused button shows again. Small choices are no longer cut at the bottom.
- **A game's Steam page**: ROMDeck's blocks follow the theme.
- **PlayStation 5**: the console's technical lines are folded.
- **English**: the page's stylesheet is no longer translated by mistake; “DeckLink” no longer leaves a “de” behind.

## 0.10.0-alpha.488 — arcade game titles (30 December 2026)

- **Arcade games under their real name**: an arcade game kept under its set name ("supertnk.zip") is now called "Super Tank" in the library, the search and the Steam shortcut. This covers the Arcade, MAME, FinalBurn Neo (and EmuDeck's cps1/cps2/cps3/fba folders), Neo Geo, NAOMI, Atomiswave and Sega Model 2/3 folders. The table (about 20,000 sets, parents and clones) comes from the listings published by MAME 0.289 and FinalBurn Neo 1.0.0.03; an unknown set keeps its file name.
- A title from the catalogue or from an imported EmulationStation gamelist still comes first. Games already scanned take their title as soon as the library opens, without a new scan.
- **Console set up when its games arrive**: when a scan finds games of a console with no chosen emulator while an installed emulator supports it (Game Boy with RetroArch), ROMDeck sets it up at once with the automatic configuration; the console's settings no longer need to be opened before "Play". Games already in the library get it once at start. A choice made by the player is never replaced.
- The "New games found" notice lists every console that got games, with what was done for each, and says what "Set up now" will install. "Set up now" starts the console's preparation directly (the same as "Prepare" on its page), then opens the page to follow it.
- **RetroArch: no controller button quits a game launched by ROMDeck**. EmuDeck's quit hotkey (Select held + Start) is no longer active in ROMDeck's sessions, nor are the other exit bindings; "Close Content" returns to RetroArch's menu. The player's retroarch.cfg is not modified. Quit from RetroArch's Main Menu, "Quit", or with the Steam button, "Exit game"; the game page says so in these exact words.
- **Catalogue**: when the file chosen for a source fails, ROMDeck tries that source's other files, then the next sources, and says each attempt; the first ready option is selected.
- DuckStation and PCSX2: the game page says that Select + R3 opens the menu as soon as the emulator is chosen, also before the controller profile is first prepared.
- openMSX switches to full screen two seconds after it starts: at launch the picture stayed at 640 × 480 in the bottom-left corner under gamescope. Profiles prepared by alpha.487 are updated.
- openMSX: its menu bar stayed over the game, because it shows while the pointer is at the top of the screen and gamescope leaves it there. The menu is now undocked and folded at the top-left corner, in the black border (once per install: a player who docks it again keeps that choice). The crash panel puts the signal on its own line.
- Arcade games already in the library take their title the first time the library is opened, without waiting for the background task (checked on the test machine: 7 games renamed).

## 0.10.0-alpha.487 — crashing emulators, Gopher64, Dolphin and openMSX controllers, uninstall (30 December 2026)

- **An emulator that crashes**: ROMDeck notes how each launch ended, per game and per emulator. After a crash, the game page no longer says "Ready to play": it gives the signal and how long it ran, and offers "Try with" the next emulator for that console (Gopher64 first for the Nintendo 64), or to install it when it is missing. "See what the emulator wrote" ends with how the launch ended.
- **Changing emulator directly**: the controller setup ROMDeck prepared for the game is restored by itself; "Restore the previous setup" no longer has to be found first. A file changed outside ROMDeck is never overwritten.
- **No more false alert** "closed right after its launch" after a normal exit: only a crash, an error code or a close within the first seconds raise it.
- **Gopher64**: a game is no longer refused because Gopher64 saved its settings file again; only the player ports ROMDeck set count. Another controller assigned by hand is still reported.
- **GameCube and Wii, .dol and .elf programs**: they are prepared and launched with the detected controllers, in a Dolphin folder of their own. A failed "Save then launch" is shown on screen and as a notification instead of staying below the bottom of the sheet.
- **MSX (openMSX)**: port A takes the first controller openMSX sees and port B the second, whatever their number, and the game starts full screen.
- **Two copies of the same game**: removing the copy no longer makes the original entry disappear (its id, title and shortcut).
- **Uninstalling a game already launched**: the confirmation is no longer greyed; ROMDeck first restores the controller setup it prepared, and says so.
- **Catalogue**: when the chosen source does not answer, the next sources of the version are tried by themselves, and the one that works is selected. The same blocking reason is no longer repeated: it is shown once, and the checks that follow from it are counted.
- **Steam page without an image**: the generated background no longer carries the game's name, which Steam already writes over it; long names on the other images fit their width.
- **Home**: the number of games and the newly added ones update when the automatic folder scan ends.
- **Menus in Steam's language**: RetroArch (when its language was left at the default English) and DuckStation, for languages written in the Latin alphabet.
- **Each game page**: how to open the emulator's menu and how to quit, also for Gopher64, Dolphin, Flycast and the others.
- **Small fixes**: a PSP game in EBOOT.PBP takes the title of its PARAM.SFO (or its folder's name); the size of a .cue or .gdi game counts its tracks; an archive in a PSP folder is no longer skipped without a word.

## 0.10.0-alpha.486 — quitting RetroArch, player setup and Play again (30 December 2026)

- **Quitting a game from Steam**: "Exit game" now closes the emulator, even when it runs through a wrapper (AppImage, script, Flatpak) that did not pass the stop on. An emulator that does not answer is closed after 10 seconds.
- **No more game lost on a single press**: RetroArch quit at the first press of its "quit" combination (Select + Start with EmuDeck), even when set to ask for a second press. In games launched by ROMDeck, no combination closes RetroArch at once: quit from its menu ("Quit RetroArch") or with the Steam button, and the game page says so. The player's retroarch.cfg is not modified.
- **RetroArch session settings without a BIOS folder**: the menu combination, the second press and the uniform picture also apply when no BIOS folder is chosen, as the game page said.
- **Game Boy, Game Boy Color, Game Gear and GBA**: "Play" is no longer greyed when RetroArch has several cores for the console. ROMDeck takes Gambatte (then mGBA, SameBoy) for Game Boy and Game Boy Color, mGBA for GBA, Genesis Plus GX for Game Gear; another core can still be chosen in Systems. For the other consoles ROMDeck still asks which one to use.
- **Set up players**: the "Vibrate" button has its own row and is no longer cut, the top line ("BEFORE PLAYING", console and emulator) is no longer clipped, and the cursor lands on "Save then launch", shown on screen, instead of "−", which removed a player.
- **Two identical controllers**: their name carries their number ("Xbox 360 Controller · 2") to tell them apart.
- **Play again** (home): launches the game, or first opens the player setup when needed, like "Play" on the game page.
- **Catalogue**: "Loading the catalogue…" while it loads, and a clear message when GameSourceHub does not answer, instead of "No game with this title".

## 0.10.0-alpha.485 — RAR games, discs with many tracks and exFAT cards (30 December 2026)

- **RAR games**: a game downloaded as a RAR also installs on Debian, Ubuntu and their derivatives. Their 7-Zip cannot read RAR; ROMDeck now uses 7-Zip's official extractor, checked, for these archives.
- **Discs with music** (Mega-CD, Saturn, PC Engine CD, Neo Geo CD, PC-FX…): a CUE/BIN game with more than 8 tracks is no longer refused once downloaded. Up to 99 tracks, the limit of a CD. Inside a 7z or RAR archive, extracting a disc with many tracks can be slow; ROMDeck shows which file it is at.
- **exFAT or FAT memory card or disk**: imports and downloads complete there. A file already present is still never replaced.
- **Emulators**: turning the console off or updating ROMDeck while an emulator installs no longer makes it disappear, and the installation can be started again. An emulator lost this way with an earlier version comes back when ROMDeck starts, if its copy is still in ROMDeck's backups.
- **Catalogue sheet**: it no longer shows "0 listed version" while it is loading, nor when the catalogue does not answer.

## 0.10.0-alpha.484 — clean stop (27 December 2026)

- **Clean stop**: ROMDeck now stops on its own when Decky stops or reloads it (update, plugin reload, Decky restart), instead of being killed after 5 seconds.

## 0.10.0-alpha.483 — limited save copies (27 December 2026)

- **Save copies made before an emulator update**: ROMDeck now keeps the three newest for each emulator and removes older ones, only after the new copy has been written in full. The saves themselves and any other file in the folder are never touched; each removed copy is noted in ROMDeck's log.

## 0.10.0-alpha.482 — search, console colours and robustness (27 December 2026)

- **Search finds the well-known games**: "mario" now gives Super Mario Bros., Super Mario 64, Galaxy or Odyssey, not only the titles that begin with "Mario". A word searched counts the same wherever it stands in the name; games the catalogue recognises (sheet, picture) come before a bare file, and renown (IGDB ratings and score, number of versions) breaks ties. For this the console's shared store search reads the catalogue's most widespread games as well as the alphabetical order, and shows each game once at the top (its best version), the other versions after.
- **Console colours**: the page, cards and panels on the console's ink and surfaces, no more grey-green or navy, even without a theme.
- **Left menu**: rows without a background at rest; the open section has a bar on the left and its words in the place's hue; the row under the cursor is filled, without the bar.
- **Legend**: a single word on LB and RB, "Sections".
- **Home**: one font throughout; the figures "Local games / to discover / Space" no longer touch the row above; the selected cover has the console's ring.

- **Library never set aside by mistake**: a full disk or a database held by another program at start no longer makes the library look damaged. ROMDeck does not start and offers "Retry", and the library stays in place; only a really damaged file is set aside. ROMDeck now keeps two copies of the library (one a day at most, only when there is room) and starts again from the newest one if the file is damaged. An empty library next to an older library set aside earlier is reported, with the file's name.
- **Card or disk taken out then put back**: games come back by themselves as soon as their files are there again, and Steam launches them. While an external disk is not mounted, its games show as absent and nothing is recorded.
- **"Keep my settings" then "Prepare"**: controller preparation is no longer refused for good ("An untracked … profile already exists"). The profile ROMDeck had written is moved aside, never erased; a file that is not ROMDeck's is still respected. Same when a game removed from the library comes back at the same place.
- **One game = one launch**: a game launched from ROMDeck or from the console's shared store is no longer counted twice in "Resume" and the history.
- **Interrupted import**: an import stopped half-way no longer shows up as a game after the folder scan.
- **Folder scan**: after a folder change, known games are no longer read in full at every scan and a deleted game is marked absent; a disk back under another mount name follows too.
- **Responsive quick menu**: public rooms, a game's updates and add-ons, retrying a task and the Kyty check run on the threads kept for the network; joining a DeckLink game has threads of its own. The library and the quick menu no longer wait for them.
- **Catalogue cache**: two simultaneous reads of the same page no longer collide, a cache that cannot be written (full disk) is no longer taken for a network failure, and the cache is trimmed at start (answers older than 30 days, 1,000 at most).
- **Faster library** with many multi-disc games kept in one folder.
- The quick menu reads "Resume" and the game count again each time it opens; calibrating a still stick no longer redraws the page; only the 200 latest tasks are kept; the copy of the saves before an emulator update is not started when space is short.
- **Automation**: Systems shows the status of each console (ready, emulator to install or set up, missing BIOS with its files, setup in progress, failed) with a fix button; "Set up everything" shows the plan, then installs and sets up after one confirmation; "Repair automatically" after a failed launch.
- **Automatic detection**: discs kept in a sub-folder of a .m3u playlist, .m3u and .zip files outside console folders, PS3/PS4/Wii U folder games named after their folder, automatic rescan of changed ROM folders, emulators in ~/AppImages and ~/.local/bin, and one clear state per console in Systems.
- **Emulators**: a damaged ROMDeck emulator copy is repaired instead of ignored (the broken copy is set aside); Flathub updates install exactly the checked version and can roll back to the previous one; installing a portable emulator checks disk space before downloading; installing a core no longer leaves temporary files.
- **Controllers**: a profile reset by an emulator update is recognised and prepared again with the player's choices; a layout the player changed is kept.
- More robust downloads, Ludusavi sync, store cache, netplay and phone entry: a host that ignores resume no longer fails the download, a damaged shortcuts.vdf no longer breaks the sync, a lost cached answer no longer blocks the catalogue, only RetroArch is stopped when the host leaves, and phone polling stops when the page closes.
- **Display**: search and folder fields are full width again; the selected Play button stands out; a game page opens at its top; buttons no longer spill out of their box; short console names on Home; English punctuation fixed.
- **PS3 firmware**: the PS3UPDAT.PUP the player puts in the BIOS folder is checked, then installed into RPCS3 from Systems; a PS3 game is no longer launched without installed firmware.
- **BIOS**: BIOS files already elsewhere (downloads, ROM folders, memory card, EmuDeck/RetroDECK or other emulators' folders, zip archives) are recognised by their hash and copied under their expected name into the BIOS folder; the check shows MD5, size, whether the file is optional and the games that need it.

## 0.10.0-alpha.481 — French game pages, trials that wake (24 December 2026)

- **French game pages, for good**: on a French console, genres and play modes read in French ("Tir, Réflexion, Aventure", "Solo", "Coopération", "Écran partagé"…); a name ROMDeck does not know stays as the catalogue gives it. The description shows in the console's language when the catalogue has one (Wikipedia's text, credited with its licence); otherwise the catalogue's own, as before.
- **Technical details apart**: the file's original name, the IGDB reference, the revision ("Rev 1.10") and each version's source leave the page's main lines for a folded "Technical details" block at the bottom. The buttons of a game's versions only name the revision when it alone tells them apart.
- **Richer console store**: each ROMDeck game gives its IGDB id whenever the catalogue knows it (under its various names, from another version of the same game, or from its page once opened), a short description (600 characters at most) only in a language the catalogue states, and its genres in the language asked.
- **Trials that wake the screen**: with the trial mark `ROMDeckTrial` set to `'wake'`, ROMDeck still hands its notifications to the console (which shows them and wakes the screen), with no fallback Steam notification and no sound of its own, and keeps nothing: no shortcut, no collection, no note on the game's page. Any other true value stays fully silent, as before; a mark still set at load is still cleared.
- **Quiet hours respected**: ROMDeck no longer plays its own sound while the console asks for quiet (quiet hours, rest, a game in "Do not disturb", a trial under way).

## 0.10.0-alpha.480 — quiet trials, images and game pages (24 December 2026)

- **Trials leave no trace**: while the trial mark `ROMDeckTrial` is set on Steam's window, ROMDeck says nothing on its own (no notification, no sound) and makes no Steam shortcut or collection for the trial's game, neither at the time nor at the next start. A mark still set when the plugin loads is cleared, with one line in the log.
- **A shortcut's images go with it**: uninstalling a game, or removing its Steam shortcut from ROMDeck, also removes that shortcut's images from Steam's grid (capsule, banner, hero, logo, icon), and only those: exact names from the shortcut's id, and only once no shortcut of that account carries the id any more.
- **Plainer game page**: where a version comes from reads "from Download Game" instead of "Download Game PS", and the game's IGDB reference moves to the technical details.
- **A game on several discs is one tile**: "Resident Evil 4 - Disc #1" and "… Disc #2" are one game in the lists; its page says "Game on 2 discs" and offers "Disc 1", "Disc 2". Disc names without brackets ("- Disc 2", "CD2", "Disk 2/5") are recognised everywhere, the disc list (.m3u) of the consoles that use one included.
- **Fuller game pages**: the developer, publisher, genres and date given by the catalogue are no longer wiped by empty fields of the game's card.

## 0.10.0-alpha.479 — one game, several sources (23 December 2026)

- **One game, several ways to get it**: in the console's shared store, each ROMDeck game now gives its release year and says whether ROMDeck can install it or only open its page. Its IGDB id, when the catalogue knows it, is used to bring the same game on several consoles and its PC edition together on one page; a console game is never presented as a PC game.
- **Install from the shared store**: choosing "Install" on the "Consoles" line opens the game's page in ROMDeck, on its Install button; ROMDeck's own question (version, emulator, storage, confirmation) stays its own and nothing is installed without your confirmation. B goes back where you came from.
- **Play from the shared store**: a game already installed starts through its Steam shortcut; without a shortcut nothing is created and the store goes through the library.
- **Installation in progress shown**: while ROMDeck fetches a game, the shared store shows it as "installing" with its progress in percent, updated as the task moves.
- **Fuller game pages**: the shared store receives the release date, developer, publisher, number of local players, game modes (solo, local, split screen, online, co-op, LAN), the console and emulator, the number of versions, the logo and up to four screenshots, from what the catalogue already gave: no extra request, nothing during a game. The description, genres and rating are not passed on, since the catalogue does not say which language it writes them in or where the rating comes from.
- A game with only one of its versions installed now shows as installed in the shared store.

## 0.10.0-alpha.478 — which player online (23 December 2026)

- **Which player are you online**: when ROMDeck starts a RetroArch network game, both the hosting console and the joining one now keep RetroArch's log of that game. The game's page then says, in its network play block, which player this console was in the last network game ("you were player 2", or a spectator), the other players seen and, if any, the problem RetroArch reported (different versions or cores, different game files, no free slot, connection failed).
- These logs stay on the console: one file per game session, only the last sessions are kept and each file has a size limit. What is shown hides network addresses and session keys.

## 0.10.0-alpha.477 — store and public repository (23 December 2026)

- **Wide images in the console's store**: a ROMDeck game is no longer shown large with a screenshot (title screen, cropped capture); only a real illustration (IGDB artwork, publisher image) is used as a wide image, otherwise its cover stands for it.
- **« Featured » shelves**: each console starts with a game that has a real illustration, and never with Super Mario Bros. on NES, which leads every catalogue.
- **Source archive and repository**: the published source archive now holds only the plugin, what builds it, the documentation, the changelogs, the licence, the logo and the screenshots; code comments are rewritten as technical explanations. The README now explains settings, privacy (what is stored, what goes out on the network), troubleshooting, building from source and Decky Loader 4 compatibility.
- **Messages translated into English**: two plugin messages (RetroArch core missing to join a host, transfer incident at a file host) show in English again when Steam is in English.

## 0.10.0-alpha.476 — stop under Decky 4.0.0 (22 December 2026)

- The plugin stop no longer depends on event loop timers: under Decky Loader 4.0.0 they do not fire during `_unload`, and alpha.475's `asyncio.sleep` wait still ended in a SIGKILL after 5 s. The wait is now a bounded join of the stop thread (0.8 s at most), with no `await` at all: Decky 4 may never resume a yielding `_unload`. Checked on the test machine: "stopped in 0.1s" instead of 5.1 s.

## 0.10.0-alpha.475 — bounded plugin stop (22 December 2026)
- **Reload without a forced kill**: after several hours of use, reloading or updating ROMDeck could leave its process alive for more than 5 seconds, and Decky Loader killed it (“Sending SIGKILL”). Background work (downloads, extractions, network requests) now runs in threads the process exit never waits for, and the stop takes less than one second whatever is still running: sleep lock given back first, jobs told to stop, tools started by a ROMDeck job (7z extraction, Flatpak installation) stopped, phone entry page closed, database closed without waiting. A game or an emulator that is running is never stopped. An interrupted job resumes as before at the next start.

## 0.10.0-alpha.474 — ROM for a port and native PC versions (21 December 2026)
- **Native PC version available**: the page of a Nintendo 64, Super Nintendo, PlayStation 2 or Wii game says “Native PC version available” when a known native PC port accepts this file, from a local catalogue of 14 community ports read on their official repositories (licence, accepted game versions, published digests, expected file name). The game is recognised by its cartridge or disc code (“NZLE”, “RWLE01”, “SCUS-97124”) and, when the project publishes its digests, by the file’s (N64 read in big-endian order, whatever the .z64, .v64 or .n64 format). “Choose how to play” opens a controller sheet: play with the emulator or view the port, the recommended one first; the port shows the game, the file’s version, the expected file, the licence and the project’s address. ROMDeck installs nothing: installation will go through the console’s store, which will check the download’s SHA-256 digest. Another version or region of the same game is only mentioned. Consoles never listed: Switch, Switch 2, Wii U, PS3, PS4, PS5, Xbox 360. No connection, no image.
- **Your ROM for a native PC version**: another plugin of the console can ask ROMDeck for a game’s file (by console or by SHA-256, SHA-1, MD5 or CRC32 digest). ROMDeck opens its own sheet, the player chooses the file and confirms; the file is then placed under the name and in the folder the port expects: a link when the port is on the same disk, a verified copy only on another disk (or if the port refuses links, or asks for the .z64 order). The original file is never moved or changed, no existing file is replaced, and the destination must be in the home folder or on a mounted drive, outside system folders and the library.

## 0.10.0-alpha.473 — Optional debrid service (21 December 2026)
- **Optional debrid service (Real-Debrid, TorBox)**: in Settings › Advanced settings, a closed line “Add a debrid service” lets you choose Real-Debrid or TorBox and type its API key, with Steam’s keyboard or on the phone (QR code, masked field). The key is checked without reading the account (Real-Debrid: number of active torrents; TorBox: a cache query with a zero hash), then kept in a file of the data folder only ROMDeck can read (0600), outside the settings: it is never sent back to the screen, nor written to a log, a message, the settings export or the diagnostic archive; the screen only says “key saved” and the chosen service. A refused key is not kept. Without a key, nothing is sent to the service.
- **Hoster links unlocked first**: with a key, a hoster page ROMDeck already resolves (1fichier, FileKeeper, VikingFile and the hosters the catalogue resolves) goes to the service first: Real-Debrid gives a direct link; TorBox only when it already holds the file (nothing is added otherwise). The link obtained follows the usual download path (HTTPS, exact domain, digest checked, resume, installation). On any failure (file not held, hoster not supported, key refused, service unreachable, unexpected answer), the usual path is used as it is and the preview says so. No CAPTCHA is solved or bypassed; the service’s redirects are refused, so the key never goes to another address.

## 0.10.0-alpha.472 — Optional personal ROM server (21 December 2026)
- **Optional RomM server**: a RomM server (a self-hosted ROM library) can be added in Settings › Advanced settings, with its address and an access token created on the server (read access to games). Without a server nothing shows anywhere else and no connection is opened. The server is checked before it is kept (version, then the console list with the token). The token is kept in a file of the data folder only ROMDeck can read (0600), outside the settings: it is never sent back to the screen, nor written to a log, a job, the settings export or the diagnostic archive; the screen only says “token saved”. HTTPS is the rule; HTTP is accepted only for an address on the local network, checked at every connection, and the screen says so. Redirects are refused, so the token never goes to another address.
- **Browse and install from the server**: once the server is added, Discover shows “Your ROM server”: its consoles (those ROMDeck does not support are listed apart), then the games of a console, 24 per page, with a search. “Install” downloads the game as an ordinary Downloads job (bounded size, partial file resumed after a cut, SHA-1 digest, else MD5 or CRC32, compared with the server’s; a different file is discarded), then imports it into the install folder: it is in the library when the job ends. A failed job is retried from Downloads. Games in several files (the server sends them as an archive) cannot be installed yet.

## 0.10.0-alpha.471 — PS3 and Xbox 360 game patches (21 December 2026)
- **Patches for this game (PS3 and Xbox 360)**: a PS3 or Xbox 360 game page has a “Patches for this game” fold listing, by the game’s serial number (read from PARAM.SFO, a .pkg header, an ISO image, the default.xex header or, failing that, the file name), the known patches: name, authors, notes, game versions aimed at. All are off by default; turning them on then off gives the emulator’s settings file back byte for byte (whole lines added then removed, empty parents included).
- **PS3**: the list is the one the emulator’s own button downloads (RPCS3 patch server), written on the RPCS3 wiki under CC BY-SA 4.0; it is downloaded only on “Look for patches”, at most once every ten minutes, with the current digest sent to the server (an “up to date” answer, no new download), size bounded to 16 MiB, SHA-256 digest checked; it is kept in the data folder with its source and licence. When the emulator’s own list lacks the patch, the kept list is written there and the previous one put back once no patch turned on here remains (unless the emulator replaced it meanwhile). A list the emulator already downloaded is read without network.
- **Xbox 360**: the repository of Xenia’s patches publishes no licence, so they are neither downloaded nor kept. The `.patch.toml` files already in the emulator’s `patches` folder are offered and turned on in place (`is_enabled`).
- **Texture packs**: not offered, the catalogue does not describe any yet (no contract).

## 0.10.0-alpha.470 — Exact saves per game, no stale update offer (21 December 2026)
- **Exact saves per game for standalone emulators**: instead of the emulator’s whole folder, each game declared to Ludusavi now holds only the files its own sessions created or changed. The launcher takes stock of the emulator’s save folders (PCSX2, DuckStation, Dolphin, PPSSPP, RPCS3, Ryujinx, Cemu, Azahar, Flycast, xemu, MAME, and the folders chosen in Settings) before the game and after the emulator closes; only files in the folders of the game’s own emulator are given to it. Bounds: at most 4,000 files and 2 s per survey, 64 files and 256 MiB per session, 256 files per game; beyond them nothing is declared for that game and its page says so (a virtual hard disk or a whole NAND is never declared as one game’s save). A game never launched declares nothing and its page says « No game played yet »; a memory card shared by several games is declared for each and marked as shared. A folder linked on the game page and RetroArch saves are unchanged. Database at version 24 (a copy of version 23 is kept).
- **Update notification**: its title is the place « Consoles » and its text « Version … available: Settings › Updates », with no product name; it is no longer sent when the offered version is not strictly newer than the installed one (pre-releases included: alpha.466 is not offered over alpha.467).

## 0.10.0-alpha.469 — Charter 3.5: places instead of product names, readable titles, nova.stores contract revision 3 (21 December 2026)
- **Readable titles, one tile per game**: tiles, game pages, Steam shortcuts and the console's merged store give the title a player says, without the file's marks (brackets, parentheses, a final version; « Legend of Zelda, The » put back in order; « chroma-circuit » becomes « Chroma Circuit »). The files of one game on one console (regions, revisions, translations, hacks) make a single tile; its page lists them under « versions of this game », where the choice is made. The number of versions no longer shows on tiles. The original name stays in the page's technical details.
- **The console's merged store, contract revision 3**: one item per game (the same group key for its versions), each game's console (`ps4`, `switch`…), the place « Consoles », shelves named by their console, and adult content flagged when the catalogue or IGDB (theme « Erotic ») says so.
- **Ink and mint fallback card**: a game without a cover, in the pages and in the Steam images made for it, shows the same card for every console (ink ground with a touch of mint, the console's short name at the top, the title at the bottom, text readable on screen) instead of a hue per console.
- **Places, not product names**: the page is called « Consoles » (PlayStation 4, PlayStation 5 and Switch games live there too), its catalogue section « Catalogue », the Steam menu entry « Consoles », the Steam collections « Consoles · <console> » and « Consoles · Installed » (the old ones are taken over, games added by hand included). Messages say the place or the action; tool names stay only in « About » and the technical details.
- **Controller navigation**: every button gives Steam's legend what A does (« Play », « Open the page », « Install »…, nothing on a disabled button), in the Quick Access menu and on the game's Steam page too; while controllers are identified, the legend says « B Cancel » instead of a written hint. The focus is mint without a theme and drawn inside the element, so a theme that clips no longer cuts it; in the Quick Access menu the focused line is mint with ink text.
- **Readability**: no text under 16 px any more (cards, card buttons, consoles, filters, the Quick Access help); the search field's label is in normal case; the « ✕ » of failure messages are gone.

## 0.10.0-alpha.468 — EmuDeck and RetroDECK collections on plugged drives (21 December 2026)
- **Collections on plugged drives**: Settings › Storage lists the EmuDeck (`Emulation/roms`), RetroDECK (`retrodeck/roms`) and ES-DE (`ROMs`) collections of the internal storage and of plugged drives (`/run/media`, `/media`, `/mnt`), with their number of games and consoles. Only folders holding a playable file count: the empty tree EmuDeck creates on a drive is ignored. The tracks of a `.cue`, `.gdi` or `.m3u` count as one game, and a folder reached through a link in the home folder shows once. « Import read only » adds the folder to the ROM folders and scans it: the install folder, BIOS and saves do not change, and nothing is written on the drive.

## 0.10.0-alpha.467 — Covers by identity and in the right region (20 December 2026)
- **Box art found from the game, in the right region**: with the « libretro box art for games without a catalogue » option, a renamed game (« zelda.z64 ») gets the Ocarina of Time box. ROMDeck recognises the game by its content (SHA-1 or CRC32, computed in big-endian order for the Nintendo 64), else by the product code of its header (« NZLP », « SLES-12345 », GameCube/Wii game code), else by the file's exact title. The No-Intro and Redump names come from the libretro-database lists, downloaded once per console and kept for a month in ROMDeck's data; they are not shipped with ROMDeck. The European box is chosen first, else the American one, else the one of the game's region; Beta, Proto, Demo, Sample and Kiosk versions are left out. Every thumbnails.libretro.com address is checked, and the libretro-thumbnails repository answers when the server lacks the picture. At most three games per Library visit, answer kept per file (a game without box art is tried again after a week).
- **Regular rows of covers**: a libretro box of a console with a single box format (NES, Nintendo 64, DS, Mega Drive, Master System, PlayStation 1 and 2, PSP, GameCube, Wii, Dreamcast, PC Engine, Atari 2600) is cropped to that console's median format; consoles whose box changes with the region (Super Nintendo, Game Boy, Game Boy Advance, Game Gear, Saturn, Mega-CD) keep the whole box.

## 0.10.0-alpha.466 — BIOS recognised by their content, emulator offered after a scan (20 December 2026)
- **BIOS recognised whatever their name**: a renamed BIOS (« PS1 USA.bin » instead of `scph5501.bin`) is recognised by its MD5, compared with a table of 24 reference BIOS (PlayStation, Saturn, Dreamcast, PC Engine CD, PC-FX, Famicom Disk System, Satellaview, Sufami Turbo, Intellivision, ColecoVision, Atari 5200/800/Lynx, Odyssey², Channel F, GBA). The BIOS page says « present · recognised under another name: PS1 USA.bin », and before each launch ROMDeck makes, next to the file, a link with the name the emulator expects. The original file is never renamed, moved or changed; a file that already has the expected name is never replaced. Only files of those BIOS sizes are read, once per path, size and date. Nothing is downloaded.
- **« Set up now / Not now »**: when a library scan finds games of a console that no installed emulator runs, ROMDeck offers it once per console. The focus starts on « Not now », which is kept for that console; B cancels until the next scan; « Set up now » opens the console's page, where the emulator installs as usual. Never during a game.

## 0.10.0-alpha.465 — Console told by the file header, why a game closed at launch (20 December 2026)
- **Console told by the file header**: a `.iso`, `.bin` or `.cue` kept outside a console folder was not classified. ROMDeck now reads a few bytes (64 KiB at most): GameCube, Wii, PlayStation and PlayStation 2 (through their `SYSTEM.CNF` file), PSP, Saturn, Mega-CD, Dreamcast and Nintendo 64. An unknown file stays unclassified, without an error; a file already read is not read again. A disc's tracks (`.bin` named by a `.cue` or `.gdi`) stay in their game and never become games of their own.
- **Why the game closed right away**: when the emulator stops just after the launch, the game panel says so in one sentence taken from the last lines it wrote: missing BIOS, keys or firmware, missing RetroArch core, unrecognised file, Vulkan or OpenGL rendering, display not found, full disk, permissions, system library, crash. Without a known cause, the general message points to "See what the emulator wrote at the last launch"; no path of the console appears in the sentence.

## 0.10.0-alpha.464 — N64 ROM identity, lighter update checks (20 December 2026)
- **Nintendo 64 ROMs in all three byte orders**: one game as `.z64`, `.v64` or `.n64` now has a single identity, the one of the `.z64` image No-Intro lists; no more duplicates between those files, and a moved game is found again whatever its format. The file is never rewritten. All N64 ROMs (64 MiB at most) are measured; those already known are measured once more at the next scan.
- **Emulator updates without wasting GitHub's quota** (60 calls an hour without an account): the newest version is read from the project's releases page, which does not count; the API is only called when the version changed, with the last answer as reference (an unchanged answer does not count either).

## 0.10.0-alpha.463 — Stopping with Decky, remounted disks, disk kind (20 December 2026)
- **ROMDeck stops with Decky**: Decky leaves its plugins alive when it restarts (`KillMode=process`); ROMDeck's backend now watches the Decky that started it (process number and start time, so a reused number does not fool it) and, when it is gone, stops with its own child processes. Games started by Steam are never touched.
- **Stopping in under 5 s**: the sleep lock is given back first, each wait is bounded, and the whole stop is waited for 4.5 s at most: a step that never returns no longer holds Decky.
- **A disk back under another path**: at boot, the automount can take an external disk under another mount point. When the recorded folder is missing, its old mount point is no longer mounted, exactly one disk with the same label is mounted elsewhere and it holds exactly the same folder, ROMDeck moves its folders and its games' paths there. In any other case nothing changes.
- **Disk kind**: the storages offered in Settings › Storages say "SSD", "Hard drive" or "SD card", read from the system for the device (partitions, LUKS and Btrfs included).

## 0.10.0-alpha.462 — The console's Discover, Steam internals, installed games collection (20 December 2026)
- **Retro games in "Discover"**: ROMDeck registers in the console's merged store (contract `nova.stores` v1, NovaHome's and GameDeck's `novaStores.ts` file taken unchanged, MIT). Search starts from 2 characters (24 games at most); the home shows one shelf per console that has games, and nothing is asked during a game. A on a game opens **its** ROMDeck sheet, B there goes back to Discover; "Install" only puts the focus on ROMDeck's install button, the confirmation stays ROMDeck's. A game already on the console is marked "installed" (`get_store_games` adds the `installed` field, nothing else changes); a finished install tells the store. ROMDeck unloaded, its source goes away; reloaded, it comes back, without a duplicate.
- **"[ROMDeck] Installed" collection**: with the Steam collections option, one more collection holds every ROMDeck game on the console ("[ROMDeck] Installés" in French, renamed when the language changes); it is removed with the others when the option is turned off.
- **Steam internals through one module** (`src/steamInternals.ts`): `SteamUIStore`, `appStore`, `collectionStore`, `g_PopupManager`, `SteamClient`, Steam's main window and sound player are read by it alone, first through the globals both Steam clients set, then through an export (Decky 3.3.1) or a module variable (Decky 4), else nothing and without an error. `DFL.Router` is only read as a last resort. Still compatible with the old client and Decky 3.3.1 as with the new one and Decky 4: `@decky/ui` stays the loader's.

## 0.10.0-alpha.461 — console chart (20 December 2026)
- **Console charter, review of 19/12**: no more « ✓ » in texts (filters, sorts, emulator, core, render and save choices, imported settings, BIOS); the choice in use is marked by the accent bar, tint and bold (`romdeck-active`), and “Already here” replaces the check mark of emulators already installed. No more forced capitals in the Steam page tabs (16 px, normal case). The accent's fallback is the console's (`#74efd1`), the chosen controller type included. Without ConsoleDeck, an error plays its own sound (`deck_ui_misc_08`, through Steam's audio player, silent toast); the former sound comes back when playback is refused. Orphan translation “← Back to results” removed.

## 0.10.0-alpha.460 — sleep lock accepted, new Steam client (19 December 2026)
- **Sleep lock visible to the console**: the system refuses the “sleep and idle” lock (`sleep:idle`) to a Decky plugin without root rights, and the whole lock failed. ROMDeck still tries it first, then, when the system refuses it at once, takes the “idle” lock alone, accepted without authentication, for the rest of the session. The refusal is logged once, with no retry loop. The name shown stays “ROMDeck”, so the console's power manager recognises a transfer in progress.
- **Ready for the Steam client of 16 December 2026** (Decky Loader 4.0.0): `@decky/ui` moves to 5.0.4. Every lookup in Steam's modules keeps its old path first and gives a neutral result when nothing is found: missing or empty class names, navigation, legend buttons, the Steam game page patch. No more exception in these cases; the Steam game page then stays as Steam draws it.
- **Public repository named**: `package.json` names ROMDeck's repository (`repository` field).

## 0.10.0-alpha.459 — console review, continued (13 December 2026)
- **Select + Start no longer quits RetroArch at once**: in games launched by ROMDeck, quitting RetroArch always asks for a second press; when the player's “quit” combination is the one ROMDeck gives the menu, it is cleared for the session. The game page gives the real menu combination (for instance L3 + R3 with EmuDeck's configuration), no longer a generic sentence. The player's `retroarch.cfg` is never changed.
- **Saves declared to Ludusavi**: when Ludusavi is set up on the console, ROMDeck adds to its custom games, in “extend” mode, each game with a managed Steam shortcut, under that shortcut's name: that game's RetroArch saves and save states, the save folder linked on its page, or the emulator's save folder. The player's entries are never changed or removed; ROMDeck removes its own when a game leaves Steam, and never creates a Ludusavi configuration. The file is copied before each change. Setting in Settings › Saves.
- **Tile of a game without images now set in Steam**: a game without a catalogue entry (Tourmaline on the test machine) kept Steam's bare text tile: the background catch-up only visited games with a catalogue cover. Every managed shortcut is visited, and an absence noted by an earlier version on the capsule, landscape capsule or background is asked again. A game whose images GameSourceHub refuses (HTTP 4xx error, Thwaite on the test machine) also gets its tile, and that failure no longer stops the catch-up of the games after it.
- **Steam's legend instead of written help**: no more “LB/RB Tab · LT/RT Page” line in the page nor “← Back to results” button; Steam's button bar says “Previous / Next section”, “Previous / Next page” and, in Discover, “Reset filters”, with the button names of the controller in use. B goes back to the original card.
- **Open section visible**: in the side menu, the open section keeps a 4 px accent bar and bold text while the focus is in the page; the line under the focus is an accent fill.
- **“Close … and launch”**: when a game does not start because its emulator is already open, ROMDeck's quick access menu offers “Close PPSSPP and launch”, with a confirmation that opens on “Keep PPSSPP open”. The emulator is first asked to close, and only forced to stop after 10 seconds without an answer.
- **Display of network games**: each launch takes the Steam session's display when its own is missing; a RetroArch guest that stops without finding a display says so on the game's page (“RetroArch found no display”).
- **Console colours**: ROMDeck's background, surface, text and border colours rest on the console's (`--cx-ink`, `--cx-surface`, `--cx-text`), with the previous values as fallback; the main button no longer has a gradient towards a fixed mint and follows the chosen accent.
- **Discover** opens on the well-known consoles (NES, Super Nintendo, Nintendo 64, GameCube, Wii, Switch, Game Boy, DS, Mega Drive, PlayStation, PSP…) and on the games with the most versions in the catalogue; the other machines follow alphabetically and sorting by title remains available.
- **Casing and technical details**: no more spaced capitals (console name, filter labels); short system name on cards; the Steam AppID, the file path and the ROMDeck ID move into a “Technical details” fold of the game page. On the home screen, recent games come before the figures, and the “Missing files” tile only appears when there are some.
- **“Play again”**: the recent games' buttons said “Resume” while the game starts over from its beginning; they say “Play again”, under “Recently played”.
- **“Play together · DeckLink”** is only written when an invitation is possible for this game; otherwise the block is called “Network readiness · DeckLink”.
- **Duplicate copies**: Settings › Storage lists games present several times on one console, with each copy's size and launch count. Nothing is removed: the extra copy is uninstalled from its page.
- **Dolphin and PCSX2 internal resolution**: the labels follow each emulator's native height (Dolphin 528 lines: 2× = 1056p, 3× = 1584p; PCSX2 448 lines), and the page shows the scale advised for the screen's height.
- **Installable archive without source map**: `dist/index.js.map` (3 MB) is no longer shipped in the Decky ZIP (checked when packaging); a “ROMDeck x.y.z démarré” line opens Decky's log; the Eden room gets an (empty) ban list file instead of writing “Ban list file not set!”.

## 0.10.0-alpha.458 — console visual pass, notification queue, console charter (12 and 13 December 2026)
- **Home with the D-pad**: the second row of “Recently added” (and of the other card rows) is reached by Down from the first, instead of jumping to the “Featured” banner. The banner's button spans its width over an opaque dark shade: readable whatever the picture.
- **Whole card on screen**: when a card's button takes the focus, the whole card, cover included, is brought on screen under Steam's header, going down as going up.
- **Missing cover**: the placeholder no longer writes the console and the title, already under the card (sometimes with another console name); it is a plain shade of the console's colour.
- **Titles on three lines** in the Library and Discover.
- **Lighter header**: one page title, no “ROMDECK” logo nor overline, no “← Back” button nor “A Confirm” (Steam's legend already gives them); the hints name the bumpers and triggers as Steam does: LB/RB, LT/RT.
- **Console charter**: the console's ink ground (`--cx-ink`), focus as a ring on a lighter ground (`--cx-ring`) instead of a mint-filled button; a screen's main button stays filled.
- **Consoles and platforms**: their filter row wraps instead of running off the right edge.
- **Game page**: sections open folded each time ROMDeck opens (except “Requirements” when the game cannot launch); Down from “Play” goes to the sections; “Remove from Steam” has the destructive style; the AppID moves to a diagnostic line.
- **Repairing a shortcut gone from Steam**: a ROMDeck-managed shortcut Steam no longer knows is forgotten and made again in the same press, instead of asking for “Forget the link” first. An external shortcut is never touched.
- **Units and counters**: sizes in GB and MB (Go and Mo in French); Discover no longer shows GameSourceHub's version number; Downloads explains the gap in “All” (tasks relaunched or put away).
- **Pager hidden** when the list fits on one page.
- **Notifications through the console's queue**: when ConsoleDeck runs, ROMDeck's notifications go through its queue (`nova.notify`): one at a time, held during a game as it is set, kept in its history. The host closing the game and the guest RetroArch closing at once are urgent, and stay readable on the game's page for 24 hours. Without ConsoleDeck, Steam's notifications as before.
- **Quick Access menu**: the panel no longer reads the controllers and launch state while the menu is closed; it reads again as soon as it reopens.
- **Steam art without box nor band**: by default, the cover, the landscape capsule, the page background and the logo of a ROMDeck game are the game's own art, without the band with the console's name: the console's home shows clean images. The box format stays a setting, off by default and limited to the portrait cover; an “on” saved before this version (the old default) is turned off once. The page background keeps the whole image over a blurred copy of itself, without band nor stretching. Games already in Steam get their original image back in the background, a few at a time.
- **No empty slot in Steam**: a game for which the catalog has no landscape capsule or background gets an image made from its cover; a game without any image (or without a catalog entry) gets a tile drawn on the console, without network: an ink gradient in the console's hue, the system's short name (NES, Mega Drive, Switch…) and the game's title. The logo is never invented. An image set by another tool is still never replaced, and a real image published later by the catalog takes the tile's place.
- **Page title “Retro games · ROMDeck”**: the full-screen page names the place, “Retro games” (“Jeux rétro” in French), with the product's name smaller and paler, and a short accent-coloured line under the title.
- **The console's register**: no more “tu” in the French texts; instructions are written in the infinitive (“Lancer Eden une fois sur cette console”, “Créer d’abord le raccourci Steam de ce jeu”, “Fermer Dolphin avant de changer ses réglages”). The console's board is only named as a board (“BC-250 board”). A test checks it on every displayed French string.
- **The console no longer sleeps during a transfer**: while a download, an installation, an extraction, a game move or an emulator update runs, ROMDeck holds a system lock against sleep and idle (`systemd-inhibit --what=sleep:idle --who=ROMDeck`). The lock is given back at the end of the last transfer, after an error or a cancellation, and when the plugin stops; a power manager sees it in `systemd-inhibit --list`. Without `systemd-inhibit` on the system, nothing changes.
- **Notification levels**: each notification sent to the console's queue carries its level: information without sound (update available, task finished), action (game ready to play, a player joining the game), error (failure, launch stopped, network game closed). Without the console's queue, Steam's notification follows the same rule, with a short sound that also plays in console mode.
- **Launch overlay without blur**: the full-screen veil during a launch is an opaque ink background, without a blur computed at every frame.

## 0.10.0-alpha.457 — Quick Access panel in line with the console’s panel rules (9 December 2026)
- **Quick Access menu**: the panel's only section no longer repeats “ROMDeck” under the “ROMDeck” panel title; it has no title now, as the “ROMDeck did not start” panel. Text of 13 px at least, no emoji in buttons: checked by a test.

## 0.10.0-alpha.456 — “Join” over the Internet restored (8 December 2026)
- **Fix for alpha.455**: to announce its core, the host appended the file's fingerprint to its session id (“<id>.c<fingerprint>”). DeckLink names its tunnel after that id and accepts exactly 24 hexadecimal characters, so every join over the Internet failed with “Direct channel unavailable”, seen on the test console. The id is back to what it was; the “core differs from the host's” warning will wait for a field of its own carried by DeckLink. The guest's RetroArch log and the early-close notice stay.

## 0.10.0-alpha.455 — RetroArch guest closing at once after “Join”: log, core warning (8 December 2026)
- **Finding** (two-console test, Mega Drive “Tourmaline”, PicoDrive): the guest console's RetroArch started, then closed after one second without a word; the DeckLink tunnel had carried only RetroArch's two connection headers (24 bytes each way). The shortcut “Join” creates is identical to the one from “Add to Steam” (same program, options and folder), and the guest watch closes RetroArch only after a connection was established and then lost: neither is the cause. Both consoles had a PicoDrive core of the same name, but no longer the same file.
- **RetroArch log for the guest**: a console joining a RetroArch game starts RetroArch with its detailed log (`--verbose`), written to a file of that game's own, emptied at each join and kept on the console. The game's page, “See what the emulator wrote at the last launch”, shows its network game lines and its last lines. A Flatpak RetroArch may write in that folder only.
- **Core or RetroArch different from the host's, said before the launch**: the host announces its core file's fingerprint with its session (compatible with earlier DeckLink and ROMDeck versions). “Join” warns when this console's core file is not the same, or when the RetroArch version differs, then goes on with the join.
- **Closing at once is told**: a guest RetroArch that closes within 20 seconds of its start is no longer silent; a notification says so and points to the game's page.

## 0.10.0-alpha.454 — emulator updates with rollback, Join creates the shortcut (8 December 2026)
- **« Update emulators automatically » setting**, on by default, with when ROMDeck looks for new versions: when ROMDeck opens (then every 6 hours, as before), once a day, or never (only on request). When off, new versions are announced without being installed. An existing setting carries over without surprise: whoever had turned the automatic updates off keeps « never ».
- **Never during a game**: the automatic update goes through the same guard as a requested update, which waits for any game to end before touching an emulator.
- **Previous version kept until the first successful launch**: after an update of a portable emulator ROMDeck installed, the old version stays in ROMDeck's backups until the new one has run for at least 60 seconds in a launch through ROMDeck. It is then deleted: one previous version at most per emulator. Until then, that emulator gets no other automatic update.
- **« Roll back to the previous version »** in Settings › ROMDeck update, for each emulator waiting for that first launch (two presses). Saves are copied first, as for an update, and never overwritten. The version left behind is not taken again automatically; a requested update is still possible.
- **48-hour wait for sources without a published checksum** (Dolphin, Ryubing, Eden, RetroArch): a new version is installed automatically only 48 hours after its publication (or after it was first seen when the source gives no date). « Update the emulators now » takes it at once.
- **History « Dolphin 2509 → 2512 »**: the end of an update, of a rollback and the confirmation of a new version are announced in Steam's language, and the last lines stay shown in Settings.
- **“Join” creates the missing Steam shortcut**: a guest console that has the game in ROMDeck, with the same file as the host (SHA-256 fingerprint still checked), but no Steam shortcut, is no longer sent back to ROMDeck with “First create this game's Steam shortcut”. The single “Join” press in DeckLink creates the shortcut as “Add to Steam” does, then joins the game and launches it. This also holds when the host plays with another RetroArch core, taken for this game in the same press, and even when the automatic shortcut after an acquisition is turned off. Two presses close together create only one shortcut. If the creation fails, the reason shows at once, in French or English, instead of a 20-second wait.

## 0.10.0-alpha.453 — audit: guarded startup, updates outside games, Join without lost events (8 December 2026)
- **Emulator updates never during a game**: the panel checked that no game was running before starting the update of all emulators, but a game started during the job (from DeckLink or the home screen) could see its emulator replaced and its saves copied while they were being written. Before each emulator, the job now waits until no emulator or ROMDeck game runs (« Waiting for the game to end »), then resumes. Nothing is downloaded, copied or replaced while it waits; past 12 hours, the emulator is postponed to the next check.
- **Sturdier plugin start**: each service started at load (ROMDeck page, notifications, Steam game page, updates, presence, network play, Steam menu entry, artwork) starts on its own. If one fails after a change inside Steam, the others work, and unloading removes everything that did start, the page included: no more duplicate route at the next reload.
- **The player's room servers are spared**: at the end of an Eden or Azahar game, ROMDeck stopped every room server on the console, including one opened by hand. It now stops only the one it opened itself, recognised by its process number and start time (a number reused by another program is never targeted), and the processes of its Flatpak sandbox.
- **Library unavailable at launch**: when ROMDeck's database is missing, damaged or busy, launching a game stops with the notice « ROMDeck's database is unavailable » in the panel, instead of a raw Python error; waiting for a busy database is bounded to 5 seconds.
- **Steam's language followed without a reload**: the language was read once and for all when the plugin loaded. It is read again when the page and the panel open, and at most every two seconds.
- **Console accent colour**: the accent and the text on it follow the console charter's `--cx-accent` and `--cx-on-accent` tokens (set in ConsoleDeck › Appearance) when they exist; without them, the colours stay as before.
- **A failed start is no longer an empty panel**: ROMDeck's library (database, migrations, settings) now opens alongside Steam, with a watched duration, instead of holding up the plugin's loading. When it cannot open (locked database, full disk, unreadable settings), the panel shows « ROMDeck did not start », the reason and a « Try again » button instead of a blank screen; every other action gives a readable message rather than a Python error.
- **« Join » no longer depends on an event alone**: when DeckLink asks to join a game (or to create a Steam shortcut), ROMDeck keeps the request until the game starts. If the event sent to the interface is lost (another plugin reloading), the interface finds it by reading it again: at each round of the notifications, when Steam starts or stops an application, then every 3 seconds while a request waits. A request received twice starts the game once.
- **Less work during a game to recognise an emulator**: the process list no longer follows the real path of every program (hundreds under Proton), only of those whose name points to an emulator, and one list serves every check for a second.
- **Emulator output kept without constant writes**: the end of what the emulator writes (shown on the game page) stays in memory and is written only at the end of the game, or at most every 30 seconds when it changed, instead of every 2 seconds. When writing fails (full disk), the copy keeps reading the output to its end: the emulator never writes into a closed pipe, and it gets the normal signal behaviour of a direct launch back.
- **Text readable on a television**: at least 13 px in the Quick Access menu and at least 15 px on the full-screen page and on a game's Steam page.

## 0.10.0-alpha.452 — console pass: steady focus on opening, sizes in the interface language (6 December 2026)
- **Focus on opening** (test console console pass): opening ROMDeck put the focus on the home page's first « Resume », then moved it half a second later to the « Home » tab. Pressing A in between hit another button. The focus now stays on « Resume ».
- **Sizes in Steam's language**: « 226,7 Gio » in French, with the decimal comma, instead of « 226.7 GiB ». English keeps « 226.7 GiB ».
- **Header translated**: « ÉMULATION · MODE JEU » in French instead of « EMULATION / GAME MODE ».

## 0.10.0-alpha.451 — simpler P1/P2 controllers, a damaged library no longer leaves ROMDeck silent (6 December 2026)
- **Who is P1, who is P2** (feedback, 5 December): in « Set up players », controller identification is no longer hidden in the advanced options. Each player presses A, in order, and takes their place. Each place has a « Vibrate » button that makes its controller vibrate; ◀ and ▶ change a place's controller.
- **Damaged library** (audit): when the library file is unreadable (power cut during a write, failing card), ROMDeck no longer stays silent at every start. The file and its journal are set aside under a dated name, never deleted. ROMDeck restarts from the newest readable migration backup, or from an empty library that the folder scan fills again. A notice says so at the top of the page. Games, saves and emulators are untouched.
- **Steam's virtual pads for Eden** (audit): the hint that shows them is given to SDL during the enumeration, instead of an environment variable shared by every thread of the service, which a subprocess started at that moment could inherit.

## 0.10.0-alpha.450 — Dragon 32 in game, RMG stick, puNES bars, ROMDeck no longer fills the disk (3 December 2026)
- **RMG**: the controller's stick did nothing (seen on the test console). Without a « Sensitivity » setting RMG reads 0 and multiplies the stick by it. « Set up controllers » now writes `Sensitivity = 100` and `Deadzone = 9`, as EmuDeck's profile does. Profiles already prepared are redone on the next preparation.
- **puNES**: on the test console it stayed windowed with its menu bar over the game. ROMDeck now starts it with `--hidden-gui`, which hides the menu, tool and status bars from the start, full screen or not. puNES profiles already generated are updated; a setting changed by the player is left alone.
- **Disk space**:
  - the previous versions kept after each emulator update were never removed (eight Vita3K, 3.2 GB on the test machine); only the newest is now kept per emulator, a copy kept by hand is never touched;
  - a Switch update or DLC download stayed after Eden installed it (5.1 GB on the test machine); it is now removed like the other downloads.
- **MAME computers**:
  - MAME opens tapes and disks for writing: the game's folder is now writable for it, as for the Oric. Otherwise: « Read-only file system », and MAME stopped.
  - Dragon 32: the tape is loaded and started by itself (`CLOADM:EXEC` typed by ROMDeck). Checked on the test machine: « 3D Lunattack », acquired from GameSourceHub, reaches its title screen.
  - Apple II, BBC Micro and Coleco Adam: MAME also needs the ROMs of their default devices (disk controller, Teletext…). ROMDeck now declares them and the game page names each one, instead of MAME's fatal error. GameSourceHub does not publish them yet: feedback to the catalogue.
  - Apple II: Apple //e machine (`apple2e`), whose set GameSourceHub provides, speech card removed. TRS-80: Model I Level I (`trs80`), the only set provided; it reads tapes only.
- 96 consoles checked out of 146.

## 0.10.0-alpha.449 — the 49 missing catalogue platforms have their console (2 December 2026)
Request, after an audit of the catalogue: « there are 49 things missing on the ROMDeck side, fix it ». GameSourceHub 0.1.426 lists 141 platforms; 49 had no console in ROMDeck, so their games were neither sorted nor launchable. Each has one now (146 known consoles).
- **33 computers and consoles launched by MAME**: Apple I, Apple II, Apple IIGS, BBC Micro, Acorn Electron, Acorn Atom, Archimedes, TRS-80, Dragon 32/64, SAM Coupé, Coleco Adam, Tatung Einstein, Enterprise, Fujitsu FM-7 and FM Towns, NEC PC-8801, Sharp MZ-700, Sinclair QL, TI-99/4A, Mattel Aquarius, Memotech MTX512, Camputers Lynx, Exidy Sorcerer, VTech VZ200, Kaypro II, Luxor ABC 800, Interact, Robotron Z 1013, Galaksija, Orao, Elektronika BK, Amstrad PCW, Casio Loopy. The MAME machine and the option of each file type (floppy, tape, cartridge, program) come from MAME itself (`-listmedia`, `-listxml`): ROMDeck picks the option from the game's file. The machine's system set is required before launching: until GameSourceHub provides it, the game page says which one is missing. For drivers MAME marks « preliminary » (PCW, Archimedes, BK, FM Towns, Orao, PC-8801, TRS-80, Loopy), the page warns the game may not run.
- **Commodore PET** (VICE xpet) and **Z-machine / Infocom** (ScummVM): checked on the test machine, Acey Deucy (PET) and Lost Pig (IF Archive) start from Steam.
- **Commodore Max Machine** (VICE, Ultimax mode), **Timex Sinclair 1000** (RetroArch EightyOne core, like the ZX81), **PlayStation 4** (shadPS4 from Flathub, now installable): added, not checked.
- **Commodore Plus/4**: GameSourceHub calls it « plus4 », ROMDeck expected « c16 »; its games now show in the Commodore 16 / Plus/4 store.
- **No emulator on Linux**, recognised and explained on the game page instead of « unknown »: PlayStation 5, Switch 2, Xbox One, Wang VS, N-Gage, LaserDisc, Action Max, Super Control Station, GP32, Game & Watch (GameSourceHub publishes dumps MAME does not load; decision of 17/11 kept).
- None of these MAME computers could be tried in game: GameSourceHub does not answer today (link to the PC down), so no game nor system set could be acquired. 95 consoles checked out of 146.

## 0.10.0-alpha.448 — 93 consoles checked: MAME, FinalBurn Neo and Amiga 600 (2 December 2026)
- Three more consoles checked end to end on the test machine with ROMDeck alone (automatic emulator setup, Steam shortcut, controller):
  - **MAME** (MAME Flathub) and **FinalBurn Neo** (RetroArch core) with Robby Roto, a ROM MAMEdev offers for non-commercial use (mamedev.org/roms): Select adds credits, Start starts the game, the stick digs the tunnels.
  - **Amiga 600** (RetroArch, PUAE) with Blaze (Aminet, free): title screen, fire starts the level.
- README and `docs/CONSOLES.en.md`: 93 consoles checked out of 98. Not checked for lack of a usable game on the test machine: PrimeHack, Sammy Atomiswave, Sega Model 3; and with no installable emulator: Sega Model 2 (Windows only), Atari Jaguar CD (BigPEmu stuck on « Press S »).

## 0.10.0-alpha.447 — Atari800 installed by ROMDeck; Eden updates by itself; 37 installable emulators, all kept up to date (2 December 2026)
Request: « other emulators to do? do them ».
- **Atari800 (Atari 8-bit)**: installed by ROMDeck as an official portable build (x86_64 AppImage published with its digest on GitHub), updated automatically, started full screen. It carries the free replacements of Atari's OS and BASIC: no BIOS file is needed.
- **BASIC disks**: a disk holding only a BASIC program (« Adventure Island ») stopped on the Atari DOS 2.5 menu, as Atari800 starts without BASIC as most games want. The launcher now adds `-basic` for those disks only, with the rule already used for the RetroArch core. Checked on the test machine: the game starts (« RESTORE OLD GAME (Y/N)? »).
- **Eden** now updates by itself from its stable releases (stable.eden-emu.dev, digest measured as for RetroArch, Dolphin and Ryubing). Only a release published after the installed build is taken: June's v0.2.1 does not replace the November nightly ROMDeck uses (checked on the test machine: « Up to date »).
- `docs/EMULATORS.en.md`: 37 emulators installable by ROMDeck, all updated automatically.
- Not done, with the reason: BigPEmu (Jaguar CD), whose Flathub build is still 1.221, which stops on « Press S »; Model 2 Emulator, Windows only; simple64, abandoned for Gopher64; Snes9x, whose official AppImage is the same menu window as the Flatpak set aside; A7800, Virtual Jaguar and Mednafen, without an official Linux build usable as it is. Their consoles, except Jaguar CD and Model 2, already have an installable emulator.

## 0.10.0-alpha.446 — RetroArch, Dolphin and Ryubing update by themselves, even without a published digest (2 December 2026)
Request: « RetroArch, Dolphin and Ryubing must update too, even without a signature ».
- Their sources publish no digest of their files: until now a newer version was only announced and came with ROMDeck. It now installs by itself, with the others (« Emulators always up to date »).
- Checks made instead of the digest: file taken only from the project's own site (libretro buildbot, dl.dolphin-emu.org, git.ryujinx.app), over HTTPS, at the address its own release listing gives; size announced by the forge checked (Ryubing); file type checked (AppImage, 7z archive for RetroArch). ROMDeck then measures the digest and the install checks it like a published one. As for the others: never during a game, saves copied first, previous version kept and put back if anything fails.
- Checked on the test machine: RetroArch updated this way (171 MiB archive from the buildbot, AppImage taken out and measured, 33 save files copied first); Vita3K updated at the same time (4488 → 4489).
- `docs/EMULATORS.en.md`: RetroArch, Dolphin and Ryubing now « ✅ automatic ».

## 0.10.0-alpha.445 — « Set up controllers » shown for puNES and RMG; RMG waits for Steam's controller (2 December 2026)
- **The game page hid « Set up controllers » for puNES and RMG.** The writers of alpha.441/442 worked, but the controller plan declared them unavailable (`canPrepare: false`, seen on the test console). They are offered now, and puNES also takes a chosen controller order. A test now checks that every emulator with a controller writer is offered.
- **RMG under Steam Input (test console, GoldenEye)**: no input reached the game. RMG opens its controllers once, when emulation starts; finding none yet, it moves the port to the keyboard for the whole game. Steam makes its virtual controller as the game starts, and RMG started before it. When Steam hides a plugged-in controller (so it will give its own), the launcher now waits for Steam's controller, six seconds at most, before starting RMG.
- **Amiberry checked with the controller** on the test machine with Blaze (free Aminet game, 1994): fire starts the game, the stick moves the character forwards and back.

## 0.10.0-alpha.444 — Xenia: no more « Sign In » at every launch; Vita3K and DOSBox checked (2 December 2026)
- **Xenia**: a game asking for a profile (Banjo-Kazooie) opens Xenia's « Sign In » window. It works with the controller, but making the profile means typing a gamertag (Steam + X for the keyboard). Once the profile exists, Xenia signs it in without keeping that choice: the window came back at every launch. ROMDeck's launcher now signs the profile in when there is only one and the player chose no slot 0. Linux Xenia only, not EmuDeck's through Wine.
- Checked on the test machine: profile made once with the controller, then on the next launch the game goes straight to its Xbox LIVE question (« Continue playing offline » with the controller), then to the menu and play. The test profile was removed afterwards.
- **Vita3K**: controller checked in game (vitaSnake: A enters the game, the D-pad picks the mode).
- **DOSBox Staging**: the controller is seen as the emulated PC's joystick. A DOS game that reads only the keyboard (row4) cannot be played with it without a Steam Input keyboard template: the game page now says so, instead of « The game must support two controllers ».

## 0.10.0-alpha.443 — openMSX: the controller finally steers the game (1 December 2026)
- **openMSX ignored the controller.** In Antarctic Adventure, on « PLAY with JOYSTICK », the penguin did not react to the stick. openMSX does plug an MSX joystick into port A, but it computes its mapping before it has seen the controllers: the mapping stayed empty.
- ROMDeck now sets it at launch, two seconds after start and only for the controllers openMSX sees: stick or D-pad, A = button 0, B = button 1. Controller 1 goes to port A, controller 2 to port B.
- openMSX profiles generated before this version get these settings on update, for the console as for a single game. A machine chosen by hand is left alone.
- Checked on the test machine: the penguin moves left then right with the stick and jumps the first crevasse. This game still asks for the « 1 » key to pick the joystick: that is its own menu.

## 0.10.0-alpha.442 — RMG: « Set up controllers » (1 December 2026)
- **RMG (Rosalie's Mupen GUI) now gets the controller.** Without an input profile, GoldenEye said « No controller in controller socket 1 ». « Set up controllers » writes the N64 ports in RMG's « Automatic » mode, which opens each player's SDL controller in Steam's order. The buttons are EmuDeck's « steamdeck » profile, and Select + Start quits the game as with EmuDeck. A user profile chosen in RMG is turned off for those ports, or it would replace ROMDeck's.
- One to four controllers. ROMDeck owns only those keys: RMG rewrites its file on exit, the profile stays valid, and « Restore » puts the original values back. The file of the copy that launches is targeted (ROMDeck portable or Flatpak).
- **False warning fixed**: the game page said « RMG binds no controller to port 1 » even for an RMG set up by hand. The check looked for a key RMG does not write (`PluginEnabled` instead of `PluggedIn`). A user profile (EmuDeck's, `UseProfile = "steamdeck"`) also counts as set up.
- Checked on the test machine with portable RMG: Start takes GoldenEye from the intro to « Select File », the profile holds after RMG quits, and restoring is accepted.

## 0.10.0-alpha.441 — puNES: « Set up controllers » (1 December 2026)
- **puNES now gets the player's controller.** Until now it left player 1 on the keyboard (`P1J GUID=NULL`) and ROMDeck could only say so. « Set up controllers » writes each pad's identifier into `input.cfg`, computed the way puNES computes it (the pad's bus type, vendor, product, version and serial). puNES keeps its own default buttons for that pad.
- One or two players (NES ports 1 and 2), in the chosen order; Steam's virtual pads come first when there are any. Two pads puNES could not tell apart (same identity) are refused with an explanation, instead of giving both players the same pad.
- ROMDeck owns only those keys: puNES may rewrite its file on exit, the profile stays valid, and « Restore » puts the original lines back. The file of the copy that launches is targeted (ROMDeck portable or Flatpak).
- Checked on the test machine with portable puNES: the 240p Test Suite answers the stick and Start, the profile holds after puNES quits, and restoring puts `P1J GUID=NULL` back.

## 0.10.0-alpha.440 — PlayStation playable with ROMDeck alone: DuckStation (1 December 2026)
- **Portable DuckStation finally starts.** Recent official builds refuse to run once extracted (« Process Startup Failed », no text): they check they run from their mounted AppImage. ROMDeck keeps its tracked AppDir (digest, updates), but its `AppRun` now runs the verified AppImage itself.
- **No more « create a launcher shortcut? »** on first launch (a mouse-only window): the isolated settings from « Set up controllers » put `[Main] NoDesktopFile = true`, besides the wizard already turned off.
- Checked on the test machine without any EmuDeck settings: Ace Combat 3 to its title screen, Select + R3 menu with the controller, then everything restored. `docs/EMULATORS.en.md`: 23 portable emulators checked in game.
- **GameDeck's Nova theme**: ROMDeck's accent and on-accent text follow `--gamedeck-accent` / `--gamedeck-on-accent` when GameDeck defines them (current colours otherwise), mode focus included.

## 0.10.0-alpha.439 — NES playable with ROMDeck alone: MesenCE (1 December 2026)
- **Portable Mesen now comes from MesenCE** (Mesen Community Edition, nesdev-org, 2.2.1, Linux archive with its published digest): SourMesen's Mesen 2.1.1 crashed on every NES game. MesenCE is also the build EmuDeck uses. A Mesen 2.1.1 already installed by ROMDeck moves to MesenCE through the automatic update.
- **First launch**: MesenCE never set up opened its wizard (mouse or keyboard). ROMDeck puts an empty `settings.json` at install and at launch when there is none; MesenCE then starts the game with its defaults.
- **Controllers**: on fresh settings, « Set up controllers » adds the console's section and the missing ports instead of refusing (« MesenCE schema not recognised »). For the NES, when the port has no controller binding yet, ROMDeck puts the one MesenCE writes itself for the first controller. An existing binding is never replaced.
- Checked on the test machine, without EmuDeck settings: Thwaite (NES homebrew) goes from the licence screen to the menu with Start. `docs/EMULATORS.en.md`: 22 portable emulators checked in game.

## 0.10.0-alpha.438 — portable emulators' controllers checked; puNES reported (1 December 2026)
- Controller checked in game on the test machine with ROMDeck's portable emulators, without EmuDeck settings:
  - mGBA: Goodboy Galaxy goes from the intro to the game;
  - Flycast: 4 Wheel Thunder leaves its demo for the title screen;
  - xemu: Agent Under Fire's intro video is skipped;
  - PCSX2, Cemu, Azahar and Gopher64: alpha.437.
- **puNES** binds no controller to player 1 (`P1J GUID=NULL`, keyboard only), and ROMDeck cannot set it up yet: the game page and the game's Steam page now say so (« puNES binds no controller to player 1 »).

## 0.10.0-alpha.437 — playable with ROMDeck alone, without EmuDeck: PCSX2, Cemu, Azahar, Gopher64 (1 December 2026)
Request: « as many as possible fully working with ROMDeck alone, and always detect what the player already installed ». On test machine, each test simulates a machine without EmuDeck: the emulator's native settings set aside, ROMDeck's portable emulator, « Set up controllers », game launched through Steam. Then everything put back.
- **PCSX2** had never been set up: its wizard (for the mouse) opened, it had no BIOS, and « Set up controllers » refused (« Settings not found »). ROMDeck now writes its first settings when there are none: wizard done, no update check at start, and ROMDeck's BIOS folder (where the imported BIOS lands). It happens at install and when preparing controllers; an existing file is never touched. The game page reports it until then. Checked: 7 Sins starts, and Select + R3 opens the menu.
- **Azahar and melonDS**: for a copy without settings yet, the controller profile went into another copy's file (the Flatpak's), which the launched copy does not read. It now goes into the file of the copy that launches the game, created if missing. For Azahar, with the profile count, or it makes its keyboard profile again. Checked: Mario Party Star Rush answers the D-pad.
- **Gopher64**: « Set up controllers » refused the portable copy (« Gopher64 executable not recognised »). Checked: GoldenEye goes from the intro to the mission select with the controller.
- **Nintendo 64**: on a machine without an emulator, ROMDeck installs Gopher64 first, whose controller it can set up, instead of RMG, which started without one. An RMG already installed is still detected and used (test).
- **Cemu** checked from scratch too: no wizard, « ROMDeck Player 1 » profile, fullscreen.

## 0.10.0-alpha.436 — RMG without a controller reported on the game page (1 December 2026)
- Controller test with the portable emulators on the test machine. GoldenEye under RMG (portable 0.9.1) showed « No controller in controller socket 1 » while the game page said nothing: RMG had no input profile (`Input Plugin Profile 0`), and ROMDeck cannot write one yet. The game page and the game's Steam page now show « RMG binds no controller to port 1 », for the native and Flatpak copies. A keyboard profile is reported too.
- Checked for the others: PCSX2 and Azahar were already reported; portable Cemu reads the native settings, which have an SDL controller for player 1.

## 0.10.0-alpha.435 — the portable emulator ROMDeck installed comes first; portable Mesen and DuckStation to be revisited (1 December 2026)
- **The portable build ROMDeck installed comes before the other copies of the same emulator.** On test machine, EmuDeck's Mesen binary (`~/Applications/Mesen`) hid the `Mesen.AppDir` ROMDeck had just installed and keeps up to date: the game page did not offer it. An AppDir with ROMDeck's mark now comes first. Otherwise the order is unchanged (the Mesen binary is still preferred to a foreign AppDir).
- **Portable Mesen and DuckStation test** (agreement: EmuDeck folders renamed for the test, then put back):
  - Portable Mesen 2.1.1 crashes when loading any NES game (`std::bad_cast`). It is neither the configuration (first-run wizard done) nor the locale. EmuDeck's MesenCE 2.2.1 runs the same games.
  - Portable DuckStation of 26/11 stops on « Process Startup Failed », with no message. The CPU does have SSE4.1.
  - Both are marked « installed, the game does not start » in `docs/EMULATORS.en.md`. Test machine got its EmuDeck copies back.

## 0.10.0-alpha.434 — portable RetroArch and Gopher64 checked; automatic update tried for real (1 December 2026)
- Checked on the test machine: Nova the Squirrel (NES homebrew, FCEUmm core) with ROMDeck's portable RetroArch 1.22.2, and GoldenEye with portable Gopher64 1.2.4. `docs/EMULATORS.en.md`: 21 portable emulators checked in game. Left: Mesen and DuckStation (EmuDeck folders on the test machine) and RPCS3 (no PS3 game).
- « Update the emulators now » with 13 portable builds installed: all read « up to date » except Vita3K (4482 → 4487), updated by itself, with the published fingerprint checked and the new version recorded. Eden and RetroArch: « updated with ROMDeck » (their sources publish no fingerprint).
- No code change.

## 0.10.0-alpha.433 — portable PCSX2 checked in game (1 December 2026)
- At the player's request, their PS2 BIOS was copied, overwriting nothing, into `~/Emulation/bios`, the BIOS folder of PCSX2's native settings. The « BIOS for this copy of PCSX2 » line (alpha.432) then leaves the game page.
- Checked on the test machine: 7 Sins starts with ROMDeck's portable PCSX2 (2.8.2). With ROMDeck's controller profile, Select + R3 opens the pause menu. Profile and choice put back afterwards.
- `docs/EMULATORS.en.md`: 19 portable emulators checked in game. No code change.

## 0.10.0-alpha.432 — portable emulators checked in game, and what stopped them (1 December 2026)
Test on the test machine: nine portable emulators installed by ROMDeck (mGBA, PCSX2, Flycast, RMG, Azahar, puNES, Amiberry, Cemu, xemu), then a game launched through Steam with each.
- **The launcher recognises portable emulators.** They start through `~/Applications/<Name>.AppDir/AppRun`, and the launcher only looked at the name « AppRun ». Result: xemu without ROMDeck's configuration (« Configure machine settings » screen), Amiberry without Kickstart or A1200 model for an AGA game (AROS screen), Flycast without BIOS folder, Mesen without its firmware, mGBA without its settings folder. Today's Ryubing fixes (`--hide-updates`, controllers) did not apply to its portable copy either. The AppDir's name counts now. Checked again: Alien Breed 3D (A1200) and Agent Under Fire (xemu) start.
- **puNES** opened « puNES Initial Setup », a mouse window, before any game. ROMDeck prepares an empty `~/.config/puNES/puNES.cfg` (puNES fills it) at install and launch. An existing file is never touched, and nothing goes into the AppDir, which an update replaces.
- **Cemu** starts in fullscreen (`-f`): its window and menu bar stayed visible over the game.
- **PCSX2**: the game page also checks the BIOS in the chosen copy's folder. The portable PCSX2 reads the native settings (`~/.config/PCSX2`), whose BIOS folder had no PS2 BIOS, while the page said it was recognised. The « BIOS for this copy of PCSX2 » line reports it without blocking « Play ».
- The game page shows « ROMDeck portable » instead of « emudeck-appdir » for the emulators ROMDeck installed.
- Checked on screen on the test machine: 240p Test Suite (puNES), Goodboy Galaxy demo (mGBA), Chroma Circuit (Flycast), GoldenEye (RMG), Mario Party Star Rush (Azahar), Alien Breed 3D (Amiberry), Homebrew App Store (Cemu), Agent Under Fire (xemu). `docs/EMULATORS.en.md`: 18 portable emulators checked in game. Mesen and DuckStation could not be tried: test machine already has their EmuDeck folders, which ROMDeck does not replace.

## 0.10.0-alpha.431 — two-console Ryubing test passed; keys checked for the copy launched (1 December 2026)
- **Checked on two consoles** (two test consoles, agreement): Mario Kart 8 Deluxe under Ryubing 1.3.3. Test machine hosts through ROMDeck in a private LDN group; the test console « Join »s through DeckLink; a « Wireless Play » room created on the test machine, joined by the test console (two Miis in the garage); a two-player race on Mario Kart Stadium, separate controls, seen from each console. On exit, both `Config.json` files come back to the player's settings (mode 0, empty passphrase). Made possible by alpha.429, alpha.430 and DeckLink 0.7.31.
- **Ryubing keys checked where the launched copy reads them.** On the test console, the Flatpak's keys made « ready » for EmuDeck's copy (`~/Applications/publish`, data in `~/.config/Ryujinx` without keys), which the game page then launched. Only the chosen copy's folder counts now: the Flatpak's, the `portable` folder next to a native copy, else `~/.config/Ryujinx`.

## 0.10.0-alpha.430 — the controller answers in Ryubing when Steam Input handles controllers (1 December 2026)
- Two-console test, continued: the test console **joined** through DeckLink the Ryubing game hosted on the test machine (private LDN group, Mario Kart 8 Deluxe). But its controller did nothing: when Steam Input handles controllers, Steam gives games the `SDL_GAMECONTROLLER_IGNORE_DEVICES` list that hides the real pads, and the Ryubing profile ROMDeck prepared names the real pad (« No matching controllers found »). For Ryubing, the launcher no longer keeps Steam's list (only devices that are not controllers stay hidden) and removes `SDL_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT`, as SplitDeck 0.3.89 does.

## 0.10.0-alpha.429 — Ryubing on two consoles: session announced, right version, no update window (1 December 2026)
two test consoles test agreed by the author (Mario Kart 8 Deluxe, Ryubing 1.3.3, private LDN group through DeckLink). Three defects found and fixed:
- **The hosted game was never announced to DeckLink.** After « Host », ROMDeck waited for the emulator to listen on its local port; Ryubing listens on nothing local (it goes through Ryubing's server). DeckLink kept the presence from the game's start, « no verified active session », and the friend saw no « Join ». The announcement now leaves as soon as the game runs with its session verified.
- **Wrong game version.** An update ROMDeck installed into Eden was counted for Ryubing, which runs the base game: the host announced v1507328, the friend on v0 was refused (« Different game version »). Only the updates of the emulator that launches the game count now, on both sides; for Ryubing, ROMDeck also reads the one chosen in its own manager (`games/<title>/updates.json`).
- **Black screen at launch.** Ryubing 1.3.3 opened « Update to 1.4.0? » over the game, a window only the Escape key closed. ROMDeck launches Ryubing with `--hide-updates` (option read in Ryubing 1.3.3): emulator updates stay done by ROMDeck.
- Checked on the test machine: private group written, then the player's settings put back when the game closed; « Join » offered on the test console once the announcement was sent. Full join to redo with this version on both sides.

## 0.10.0-alpha.428 — repository up to date, last launch output on the game page (1 December 2026)
Request: « update the repository well, with current screenshots, current information, the list of working emulators ».
- **Emulator list**: `docs/EMULATORS.en.md` (and the French one), generated from the install and update tables by `scripts/emulators_doc.py`: for each of the 44 emulators, its consoles, how ROMDeck installs it (official portable, latest or pinned, Flathub), its automatic updates, and what was checked on the test machine. The README has an « Emulators » section and its counts (36 installed by ROMDeck, 24 portable, 35 updating by themselves) are checked by the tests.
- **Screenshots retaken on the test machine**: Home, Library, game page, Discover, Downloads, Systems, Settings, plus two new ones: « Emulators always up to date » and DuckStation's menu opened with Select + R3. Gallery, README and user guide (install without Flatpak, updates, in-game menus) updated.
- **Last launch output on the game page**: « Requirements and diagnostics › See what the emulator wrote at the last launch » shows the last 40 lines kept by the launcher (alpha.427), colour codes and Steam's harmless 32-bit overlay warning removed, read only on request, never exported. New method `game_launch_output`. Checked on the test machine (Antarctic Adventure, openMSX).
- **Fixed, seen on the screenshots**: the sticky shortcut bar of Settings and the filter bar of Downloads were transparent (a general rule for button panels removed their background), so text scrolled through them; they are opaque again, and the Settings bar no longer has the right-hand fade of scrolling rows. Downloads showed « Open settings openmsx »: the interface's emulator names are completed (same list as the documentation, checked by a test, also in « Emulator for this game » on the game page).

## 0.10.0-alpha.427 — openMSX without Flatpak, last launch log (1 December 2026)
- **Last launch log**: the end of what the emulator writes when a game is launched is kept for each game (256 KiB at most, in ROMDeck's data folder, readable by the author only, never exported as it can hold paths and names). An emulator that closes at once leaves its reason.
- **openMSX 22.0** (MSX) installs without Flatpak: latest stable version on GitHub (official ZIP archive, published digest checked), of which only `bin/` and `share/` are unpacked. Thanks to the last launch log, the cause of its immediate exit was found: it looked for its machines in « /share ». ROMDeck's launcher now gives it its data folder and a home of its own (`~/.local/share/romdeck-openmsx`, without the « Quick Setup Editor » window that only closes with a mouse), as for the Flatpak; the player's `~/.openMSX` is not used.
- **Checked on the test machine, on screen**: Antarctic Adventure played with portable openMSX; PCSX2's pause menu (7 Sins) and DuckStation's (Ace Combat 3) open with Select + R3 (alpha.419). Then everything put back.

## 0.10.0-alpha.426 — Ryubing, whatever its version (1 December 2026)
Request: « Ryu has to work whatever the version ».
- **Ryubing controller profiles for every version.** ROMDeck only accepted Ryubing 1.3.3's configuration (`Config.json` version 70): with 1.4.0 (version 73, SDL3), preparing the controllers was refused. It now accepts any configuration from version 70 on and writes `GamepadSDL3` entries for 1.4.0, `GamepadSDL2` before. Controller identifiers are the same with SDL2 and SDL3 (seen on the test machine with a virtual Xbox pad), and 1.4.0 still reads the older entries: profiles already prepared stay valid.
- **Profile kept when Ryubing rewrites its configuration.** 1.4.0 adds a field to every controller when it quits; ROMDeck now compares only the values it wrote (in the module and in the launcher), and `GamepadSDL2`/`GamepadSDL3` count as the same entry.
- **Ryubing 1.4.0 installable without Flatpak**, from its official forge; the forge publishes no digest: ROMDeck pins the one it measured. The update check announces a newer Ryubing.
- **Checked on the test machine**: portable Ryubing 1.4.0 installed by ROMDeck; controller profile prepared on a version 73 configuration (`GamepadSDL3`, right identifier); Balatro launched through Steam with it; on exit Ryubing rewrote its configuration (new field added) and the profile stayed « prepared », not changed. Then profile restored (original controllers), the game's choice put back, portable Ryubing removed.
- Local wireless (LDN) and private hosting through DeckLink use the same settings in both versions (`multiplayer_mode`, group passphrase, server), read in 1.4.0's sources.

## 0.10.0-alpha.425 — even more emulators followed by the automatic update (1 December 2026)
- **Lichii BC-250** updates by itself (latest release published on GitHub with its digest), like the other portable emulators.
- **puNES** is followed too: its current version (0.111) has no published digest and stays ROMDeck's; the next one will be installed automatically, GitHub now publishing the digest of every new file.
- Portable **Dolphin** and **RetroArch**, whose sources publish no digest: the check reads their latest stable version (Dolphin's update page, libretro's buildbot) and announces a newer one, which comes with a next ROMDeck release. Today: Dolphin 2609b and RetroArch 1.22.2, already ROMDeck's.
- Still outside the automatic update: Eden (ROMDeck keeps a build newer than the latest stable release, with the Mario Strikers fix), Ryubing (1.4.0 of 30 November moves to SDL3; ROMDeck's controller profiles are written for 1.3.3), EmuDeck's emulators (EmuDeck) and system-wide Flatpaks (ROMDeck runs without administrator rights).

## 0.10.0-alpha.424 — DOSBox Staging without Flatpak (1 December 2026)
- **DOSBox Staging** (DOS) installs without Flatpak: ROMDeck takes its latest stable version on GitHub (official `tar.xz` archive, published digest checked) and unpacks only the program, its libraries, resources and plugins. It needs only libstdc++ and libc from the system. It then follows the automatic update.
- ROMDeck can unpack a release tree in `tar.xz` or ZIP whose top folder changes with each version: only regular files and folders of the kept parts are written; any outward link, special file or unexpected top folder refuses the whole archive.
- Fixed: choosing an already installed ROMDeck portable emulator for a game failed (« 'sha256' ») for emulators following the « latest version », and would have failed for any portable emulator after an automatic update. An emulator folder carrying ROMDeck's mark is now used as it is.
- **openMSX** is not offered: its official archive installs (libraries found), but an MSX game launched with it closed at once on the test machine, with no readable message. It stays on Flathub meanwhile.
- **Checked on the test machine**: DOSBox Staging 0.83.1 installed by ROMDeck, a DOS game launched through Steam with it (process running); then removed, the game's choice put back.

## 0.10.0-alpha.423 — even more emulators installed by themselves (1 December 2026)
Request: « as many emulators as possible auto-installable ». Seven more install without Flatpak, without administrator rights:
- **DuckStation** (PlayStation), **RPCS3** (PlayStation 3), **RMG** (Nintendo 64), **Amiberry** (Amiga) and **Mesen** (NES, Super Nintendo, Game Boy, PC Engine…): ROMDeck takes their **latest stable version** published on GitHub, only when GitHub publishes its SHA-256 digest, and checks it (Mesen: the executable comes out of the checked ZIP). They then follow the automatic update; RPCS3, which publishes a build nearly every day, at most once a week.
- **Dolphin** (GameCube, Wii) 2609b and **puNES** (NES) 0.111: their sources publish no digest; ROMDeck pins the one it measured, as for RetroArch. They are updated with ROMDeck.
- **Vita3K** and **Xenia**, already installable, now update by themselves (Vita3K: build 4377 → 4480 available).
- An emulator already there under the same folder name (installed by another tool) is reported from the preview on and kept as it is; a downloaded image is removed when its install fails.
- **Checked on the test machine**: RMG 0.9.1 (latest version) and Dolphin 2609b installed by ROMDeck and detected; a GameCube game launched through Steam with the portable Dolphin (process running); DuckStation and Mesen correctly refused (another install's folders already there). Then removed and the game's choice put back. Picture not observable (test machine's capture is black).
- Still without a portable build: DOSBox Staging and openMSX (tree archives, next batch), ares, bsnes, Stella, ScummVM, MAME, Hatari, Ryubing (no usable official Linux build).

## 0.10.0-alpha.422 — private Ryubing game through DeckLink (1 December 2026)
Request: host a Switch local wireless game with Ryubing and have a friend join it through DeckLink.
- **Host** (« Host a game » on the page of a Switch game launched with Ryubing): ROMDeck draws a private group passphrase for this game (`Ryujinx-` and 8 hexadecimal digits, Ryubing's shape), puts Ryubing in LDN mode with that group, launches the game and announces it to DeckLink while it runs. The player's settings come back when Ryubing closes.
- **Join** through DeckLink: the passphrase arrives only in DeckLink's encrypted presence (0.7.29); ROMDeck checks it has Ryubing's exact shape, that it is the same Switch game and update, sets the friend's Ryubing to that group and launches the game. The game is joined in its local wireless menu. Over the Internet too: both Ryubing meet on Ryubing's server, without a tunnel.
- A session without a valid passphrase is refused, nothing written.
- **Not checked with two consoles** (the test console is not used for trials); on the test machine, hosting is checked up to the announced session (see below).

## 0.10.0-alpha.421 — melonDS and Gopher64 without Flatpak (1 December 2026)
- **melonDS 1.1** (Nintendo DS): its official AppImage is published inside a ZIP. ROMDeck checks the ZIP (digest published by GitHub), takes out the one expected AppImage (no other file, no link), checks it in turn and unpacks it like the others.
- **Gopher64 1.2.4** (Nintendo 64): published as a single Linux executable; ROMDeck checks it and puts it into `~/Applications/Gopher64.AppDir` with its own launcher. It needs only libraries found everywhere (libstdc++, fontconfig, libc).
- Without Flatpak, the Nintendo DS takes melonDS and the Nintendo 64 Gopher64; both also follow the automatic update (latest stable release on GitHub; for melonDS the published digest is the ZIP's and the AppImage is measured when taken out).
- **Checked on the test machine**: both installed by ROMDeck, detected before the Flatpaks, seen « up to date » by the check; a Nintendo DS game launched through Steam with the portable melonDS (process running). Then removed, the game's choice put back. Picture not observable (test machine's capture is black).

## 0.10.0-alpha.420 — emulators always up to date, RetroArch without Flatpak (30 November 2026)
Following the player's request (prerequisites installed by themselves whatever the system): RetroArch, which runs most consoles, now installs without Flatpak too.
- **Official RetroArch 1.22.2** from the libretro buildbot (`stable/1.22.2/linux/x86_64/RetroArch.7z`, 179 MB). The buildbot publishes no digest: ROMDeck pins the archive's and the AppImage's inside it, and checks both.
- The archive is opened with the official 7-Zip ROMDeck already manages; the AppImage is unpacked into `~/Applications/RetroArch.AppDir` like the other portable emulators.
- RetroArch's folders needed for its menus and the controller (`assets`, `autoconfig`, `cores` for the core information files, `filters`) are copied into `~/.config/retroarch` **only when they do not exist**: nothing of the player's is replaced. Databases, shaders and overlays (300 MB) are left out; RetroArch works without them.
- Without Flatpak, NES, Super Nintendo, PlayStation, Nintendo 64, Game Boy and RetroArch's other consoles go through this RetroArch; the core is then chosen on the game's page, as before.
**Emulators always up to date** (request: « faut que les émulateurs soient toujours a jour »):
- Every 6 hours, never during a game, ROMDeck updates by itself the emulators it manages: its portable builds (latest **stable** release published on GitHub, taken only when GitHub publishes its SHA-256 digest, checked before unpacking) and the user's Flathub emulators (`flatpak --user`, commit confirmed afterwards). The emulator's saves are copied first; the previous portable version is kept and put back if anything fails; an emulator in use, or a disk without enough room, waits for the next check.
- Setting **« Emulators always up to date »** (Settings › ROMDeck update), on by default, and an « Update the emulators now » button that tells, for each, the installed and the latest version.
- Left to their own channel: EmuDeck's emulators (EmuDeck), the system's (the system), portable RetroArch (the buildbot publishes no digest: it follows ROMDeck's releases).

**RetroArch without Flatpak**:
- **Checked on the test machine**: install by ROMDeck (download, digests, extraction, `assets` 6,563 files, `autoconfig` 562, `filters` 118; `cores` already there left as it was), portable RetroArch detected before the Flatpak; then removed. **Not checked**: a game launched with this RetroArch (test machine's screen capture is black).

## 0.10.0-alpha.419 — emulators installed without Flatpak, whatever the system (30 November 2026)
Request: ROMDeck, like GameDeck, installs its prerequisites by itself whatever the system. ROMDeck already installed the emulator, the RetroArch core and authorized BIOS files with the game, and its own official 7-Zip; but without Flatpak, installing an emulator stopped on « Flatpak is not installed ».
- **Seven emulators as official portable builds**, like GameDeck's tools: no administrator rights, no package manager, one pinned version per emulator, size and SHA-256 checked before anything is unpacked (the same as the digest GitHub publishes, except mGBA 0.10.5 which publishes none):
  - PPSSPP 1.20.4 (PSP), PCSX2 2.8.2 (PS2), Azahar 2127.1 (3DS), mGBA 0.10.5 (GBA, Game Boy), Cemu 2.6 (Wii U), xemu 0.8.139 (Xbox), Flycast 2.7 (Dreamcast, NAOMI, Atomiswave).
  - Installed in `~/Applications/<Emulator>.AppDir`, with backup and rollback like Eden, Vita3K and Xenia. The downloaded image is named `romdeck-…AppImage` so it never meets an EmuDeck file.
- **Without Flatpak**, ROMDeck takes the portable build; with Flatpak, Flathub stays the default. The new setting **« Official portable emulators »** (Settings › Steam integration) puts them first even when Flatpak works. Emulators already installed are never replaced.
- The check of an unpacked emulator accepts an `AppRun` that is an inner link (PCSX2, mGBA, xemu) and finds the executable at install time when the image cannot be read beforehand (PPSSPP, DwarFS).
- A game installed with a portable emulator is reported to GameSourceHub as « appimage », no longer « flatpak ».
- **Limits**: RetroArch, Dolphin (GameCube, Wii), DuckStation, RPCS3 and the others stay on Flathub or a copy already installed; portable RetroArch (official 7z archive and its menu files) is the next batch. Systems without Flatpak simulated by the tests. On test machine: portable xemu and PPSSPP installed by ROMDeck, Bomberman (PSP) launched through Steam with the portable PPSSPP; picture not observable (black capture, also with the Flatpak).

**Emulator menus with the controller** (roadmap):
- DuckStation (profile v3) and PCSX2 (profile v5) open their pause menu (save states, settings, quit) with player 1's **Select + R3**, like PPSSPP. They only had a keyboard's Escape key. Not Select + Start: the PCSX2 configuration EmuDeck sets up already gives it to « Shut down » (seen on the test machine). The game's page says so.
- Profiles already prepared keep their content; the key comes when preparing again. For PCSX2 the key is given back with the rest on restore (checked on the test machine with 7 Sins: line written, launch through Steam accepted, original `Keyboard/Escape` given back).
- PPSSPP: nothing to change, Select + R3 is its own setting, already kept by ROMDeck.

**Ryubing: local wireless over the Internet (LDN)** (roadmap):
- The page of a Switch game played with Ryubing lists the public games of Ryubing's server (`ldn.ryujinx.app`): game, game version, players, private group or not, game already started. Read on the test machine: 38 games.
- « Join » puts Ryubing in LDN mode for this game only, then launches the game; the game is joined in its local wireless menu. The player's settings (`multiplayer_mode`, group passphrase) come back when Ryubing closes; a value changed meanwhile is left alone.
- Not done: hosting a private group and passing its passphrase to a friend through DeckLink, and the real join between two consoles (the test console is out of the trials).

## 0.10.0-alpha.418 — Lichii BC-250 keeps its own settings (30 November 2026)
Trial of the GameDeck session on the test console with alpha.417: Lichii BC-250 installs from the Switch card, and **Mario Kart 8 Deluxe** runs full screen at 1920 × 1080 in Game Mode, menus with the controller, clean exit through Steam. Lichii's default tuning (`nx2_switches.txt`) is enough, with no `game.ini`. Fixed:
- **Lichii rewrote Eden's settings** (`~/.config/eden/qt-config.ini`, 235 lines after one launch: airplane mode, filter, anti-aliasing, NVDEC…). ROMDeck now starts it with a settings folder of its own, `~/.config/romdeck-lichii`, copied once from Eden's (the controller mapping carries over). Eden's file is never written again. Keys, firmware and NAND stay shared.
- **The « Lichii has a new look » window** of the first launch only closed with a keyboard: it is turned off in that folder (`[UI] show_whats_new=false`, the same as « Don't show again »).
- **Going back to Eden for a game** failed with EmuDeck's Eden (« The installed Eden AppImage does not match the ROMDeck manifest »): ROMDeck's pinned Eden is now prepared only when its file is there; otherwise the detected Eden is used as it is.
- After « Prepare » on an emulator, the focus goes to « Confirm the installation ».
- Not checked on the test console at release: the « new look » window and the settings copy.

## 0.10.0-alpha.417 — touches seen on the test console (30 November 2026)
Feedback of the GameDeck session on alpha.415: the Kyty card (video memory line, refresh with the controller) and the box covers (7 games of 7) are checked on the test console. Three details:
- The time in « Kyty's state read again at … » follows the interface language (« 10:02:56 » in French instead of « 10:02:56 AM »).
- « 0 jeu(x) » becomes « 0 jeu », « 2 jeux ».
- The cover fingerprints of shortcuts Steam no longer has are forgotten at the end of the background pass (on the test console: 22 removed games of 29). Nothing is forgotten while Steam knows none of the listed shortcuts, so the table is never emptied at start-up.

## 0.10.0-alpha.416 — Lichii BC-250, a Switch emulator offered on the test console (30 November 2026)
The author's request (29 November), relayed by the GameDeck session: offer and install the emulators made for the BC-250 when ROMDeck finds one.
- **Lichii BC-250** (lethevimlet, GPL-3.0), pinned release `v21`: a 156 MB archive whose SHA-256 `364eb973…ba2ff` is checked before anything is unpacked.
  - Offered in Systems › Nintendo Switch › « Prepare the automatic installation », **only on the BC-250 chip**. Eden stays the default emulator; Lichii is one more choice.
  - Installed without administrator rights into `~/Applications/LichiiBC250.AppDir`: only the program, its libraries and its licence are unpacked, and the whole archive is refused if any path or link would leave the folder.
  - Nothing of its own installer runs: no container, no shortcuts that close Steam, no system settings (CMOS, swap, zram, kernel, clocks).
  - Lichii shares Eden's folders (`~/.config/eden`, `~/.local/share/eden`, seen by running it): Eden's keys, firmware and settings serve it as they are, and ROMDeck checks them the same way. After installing, keys already imported for Ryubing are copied over, never overwriting.
- **The `bc250-emulators` pacman repository** (MastaG): unsigned and administrator-only; ROMDeck does not add it.
- **Limits**: Eden's controller preparation and network rooms are not offered for Lichii yet (it does read Eden's configuration). On test machine, Intel x86_64: libraries resolved and a 15 s start without a crash. **No game run; not tried on the test console.**

## 0.10.0-alpha.415 — Kyty and covers: feedback from the test console (30 November 2026)
Feedback from the GameDeck session on the test console with alpha.414 (29 November).
- **« Confirm » failed with `CERTIFICATE_VERIFY_FAILED`**: the check download of the Kyty plugin did not use the system certificate store, unlike the rest of ROMDeck since alpha.231. It does now. Certificates are still fully verified.
- **Controller focus**: when the Kyty preview opens, the focus goes to « Confirm » (it was lost with the button that disappears); « Cancel » gives it back to « Install Kyty PS5… ».
- **« Refresh Kyty's state »** now says it read the state again, and at what time. A failed read shows its error instead of hiding the card.
- **Box covers**: they were only redone for the 24 games shown by the Library tab, 4 per visit. After the plugin loads, ROMDeck now applies them in the background across the whole library, 4 games at a time, waiting for a running game to end. An image set by another tool is still never replaced.
- **PS5 games folder**: Kyty's default folder, `~/Games`, is also where GameDeck installs PC games. The preview says so, and the card suggests `~/Games/PS5` while Kyty uses `~/Games`.
- **Video memory**: on the PS5 chip, the card says how much video memory the BIOS reserves and how much GTT is left for Kyty, when it is less than the 14 GiB wanted. Only the BIOS setting, at the console, raises it (test console: 4096 MiB reserved, 11,673 MiB of GTT).
- Steam collections per console: still off by default, and no longer suggested (answer, 29 November).
- **Not checked on the test console** at release: installing Kyty and re-applying the covers there remain to be seen.

## 0.10.0-alpha.414 — Kyty PS5, at the player's choice (29 November 2026)
The author's request: « I want ROMDeck to give the choice of installing the Kyty emulator, its plugin, etc. ».
- **Where**: Systems tab, card « PlayStation 5 · Kyty PS5-Native ». It shows where the console stands, without writing anything: PS5 chip (BC-250) found or not, Kyty plugin installed, emulator installed, kernel settings applied, games folder and number of games.
- **« Install Kyty PS5… »** first opens a preview of what the plugin will do, as read in its code:
  - it is a third-party plugin, by superkeka, under the GPL-2.0 licence;
  - it runs with root rights;
  - it downloads the emulator (about 43 MB);
  - it sets the kernel, then reboots the console, when you ask;
  - **by default, it also downloads the PS5 boot animations from a fan site**;
  - it makes the Steam shortcuts of your PS5 games.
  - ROMDeck provides no PS5 game.
- **Installation**, after your confirmation:
  - ROMDeck downloads the pinned version `KytyPS5-Native-2026-11-28-b4520f4` and checks its SHA-256 fingerprint;
  - then it asks Decky to install it. Decky shows its own confirmation and checks the fingerprint again.
- **Afterwards**, everything happens in the Kyty plugin: « Open Kyty PS5 », and the card says what the next step is (emulator, kernel, games).
- ROMDeck runs nothing of Kyty, writes no system file and never asks for root.
- **Not checked on a console**: the installation has not been done on the test console yet. Checked: the fingerprint of the pinned version, downloaded from GitHub, and Decky 3.3.1's install call, read on the test machine.

## 0.10.0-alpha.413 — console box covers in Steam (29 November 2026)
The author's request, relayed by the GameDeck session: « I want console box covers to be visible (like Switch, etc. on console games) ». On the test console (alpha.411), three problems:
- the DS cover was 528 × 476, cropped in Steam's vertical capsule;
- the N64 cover showed nothing of the console;
- the game page background (940 × 529) was stretched to full screen, so it was blurry.

Changes:
- **Cover**: 600 × 900, with a band at the top in the console's colours and its name. Below it, the whole image, uncropped, on a blurred background taken from the image itself. No brand logo is drawn: only the console's name, as text.
- **Game page background**: 1920 × 620, the sharp image in the middle and a blurred copy across the full width.
- **Logo and wide image**: as GameSourceHub provides them. ROMDeck does not make any.
- Games already in Steam get the new cover as the ROMDeck Library is visited, 4 games per visit. An image set by another tool (SteamGridDB, a theme) is never replaced.
- **Option** « Console box covers » (Settings › Steam integration), on by default. When it is off, ROMDeck puts the original images back.
- **Checked**: the rendering was done in the test machine's Steam engine, on GameSourceHub's real images (Nintendo DS, Nintendo 64, PSP and GoldenEye 007's background). Placing them in the Steam library has not been seen on screen yet.

## 0.10.0-alpha.412 — Steam page: your DeckLink friends on this game (29 November 2026)
- The « Activity » tab of a ROMDeck game's Steam page lists the DeckLink friends playing it right now, and says whether their game can be joined from DeckLink. It is an item of the 28 November roadmap.
- A friend is kept when they play the same file (same fingerprint), or the same title on the same console. A PC game of the same name is never taken for that game.
- It needs DeckLink 0.7.25 or later; without it, nothing changes.

## 0.10.0-alpha.411 — code audit of 28 November: nothing behind a game (28 November 2026)
- Suggestion of the code audit asked by the author, kept. A game's Steam page stays open behind the game launched from it. The search for Steam's tabs (Activity, Your Stuff…) read the page's buttons up to every 300 ms, during the game too. It now does nothing while a game runs and Steam is not in front; it resumes when Steam comes back in front.
- Suggestions not kept for now:
  -, no longer resolving process paths: small gain, and an emulator launched through a symbolic link with another name would no longer be detected;
  -, a second SQLite connection, and, splitting `service.py`: structural work, to be handled separately.

## 0.10.0-alpha.410 — Steam page: readable and correct prerequisites (28 November 2026)
Found on the test console by the GameDeck session, on Mario Kart 8 Deluxe, Steam in French:
- **Prerequisites**: « Your Stuff › Prerequisites » showed internal codes (« Missing: bios_runtime_keys_present, switch_runtime_firmware_present ») for a game that runs. Both items were present, but not certified by GameSourceHub. The page now reads the readiness checks and shows each prerequisite by its name (« BIOS / firmware », « Switch firmware »…), with its state: ready, present (compatibility not certified), missing or not required.
- **Description in English**: GameSourceHub only provides one description, with no variant per language. Request opened.
- **Source and fingerprint**: they only appear when they are known for the file. For this game, they are not.

## 0.10.0-alpha.409 — Steam page sorted into Steam's own tabs (28 November 2026)
Request, relayed by the GameDeck session: the ROMDeck facts were not in Activity, Your Stuff, Community, Game Info; they must be sorted into them too.
- **Above the tabs**, next to « Play »: the actions only (Play online, Set up controllers, Manage in ROMDeck), the controller warning and the network message.
- **In Steam's tabs**, under the open tab, as GameDeck does:
  - **Activity**: last played, games started, players on this console, controller profile;
  - **Your Stuff**: saves (linked folder, copies and date of the last one), controller profile, prerequisites (BIOS, firmware) ready or missing;
  - **Community**: playing together and online, and how friends join through DeckLink;
  - **Game Info**: description, console, emulator and core, version, size, source, file name, fingerprint.
- Tabs recognised by their label (French and English), as GameDeck does. The content follows the open tab and never touches Steam's own content.
- **With a controller**: Down from the open tab enters the ROMDeck blocks; Up from the first block, or B from any of them, gives the focus back to the tab.
- **Navigation above the tabs**: elements Steam marks as not selectable, like « STEAM CLOUD: UP TO DATE », no longer count as the row under the block. The same bug had been found and fixed in SplitDeck.

## 0.10.0-alpha.408 — Autonomous pass on the 67-request tracker: real samples, exact RPCS3 stop, narrow menu (27 November 2026)
- **Real GameSourceHub samples (lines 424 and 484):** a dated, versioned set of real answers is replayed by the tests. It comes from GSH 0.1.384, revision `f5031a80…`: discovery, facets, search, game page, releases, Thwaite NES preparation and GBA system files. Every address in it is replaced by `provider.invalid`, with no token or IP address. ROMDeck's client reads the whole journey from these answers alone.
- **Exact RPCS3 stop (line 968):** when ROMDeck stops its launch service, the Flatpak emulator survives in its own unit; seen again on the test machine. A new function stops, within a time limit, only the instances of one given Flatpak application. Proven on the test machine: RPCS3 stopped in under 10 s, the other running Flatpak application untouched. It will be wired to the PS3 import once GameSourceHub publishes that contract.
- **Menu below 850 px wide (line 1096):** checked natively on the test machine, with Steam's interface scale at 1.6 (an 800 px window). The menu becomes a row, and its 6 entries and the content stay reachable with the controller.
- **Games checked with the controller on the test machine:**
  - Dreamcast (Armada);
  - ScummVM (Beneath a Steel Sky);
  - 3DS (Mario Party Star Rush, after “Set up controllers” from the Steam page);
  - PC Engine CD with the BIOS imported by the player (1552 Tenka Tairan).
- **Requests to GameSourceHub:** signed system file manifest, a free release declaring a required system file (-98), an added date for a “New arrivals” shelf (-99).

## 0.10.0-alpha.407 — Gopher64 finally sees Steam's virtual controller during setup (27 November 2026)
- **Test console check (GameDeck session, alpha.406):** the redone assignment still named `event11`, while Steam's virtual controller (`event12`, 28de:11ff) existed. SDL hides Steam's virtual controllers from any program Steam did not start. Steam lifts this for its games, but not for ROMDeck's setup calls, so Gopher64 listed only the source controller. This is the defect already fixed for Eden on 22/11. Gopher64 setup calls now carry `SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD=1`, in the Flatpak sandbox as natively.
- The setup returns and logs Gopher64's raw list and the choice made (“gopher64 controllers: listed …, gamepads …, chosen …”), to check it on the console.

## 0.10.0-alpha.406 — Gopher64 gets the controller Steam gives the game (27 November 2026)
- **Test console check (GameDeck session, alpha.404, GoldenEye 007):** the Pico was left out, but the setup kept `event11`, the source controller. Under Steam Input, Steam keeps that controller for itself and gives the game its virtual one, “Microsoft X-Box 360 pad 0” (`28de:11ff`, Steam Virtual Gamepad). Start and A did nothing. ROMDeck now prefers Steam's virtual controllers, in player order (“pad 0”, “pad 1”…). It takes a source controller only when no Steam controller exists, as on the test machine, where the source controller responds.
- A Gopher64 profile left on the source controller while a Steam controller exists is reported on the Steam page (“gopher64 does not use the controller Steam gives the game”). It is made again at the next “Save this controller profile”.

## 0.10.0-alpha.405 — “Set up players” window: Down goes down the left column (27 November 2026)
- **Test console check (GameDeck session, alpha.403):** in the window opened by “Set up controllers”, Down from “Isolated ROMDeck profile” went right, to “Keep the current setup”. That card is drawn a few pixels lower on the same row. Then Down led to “Back to the game”: “Save then launch” and “Save this controller profile” were only reachable with Left. An element almost level now counts as the same row, never as the row below. Down from “Isolated ROMDeck profile” leads to “Save then launch”. Reproduced in the navigation bench with the measured positions.

## 0.10.0-alpha.404 — A wrongly bound Gopher64 profile is made again; Down under the tabs no longer goes back up into the ROMDeck block (27 November 2026)
- **Gopher64, profile already saved (test console, alpha.402):** GoldenEye's profile made before alpha.403 kept the Pico board (`event3`) for player 1. “Save this controller profile” answered “already saved” without redoing anything, and the Steam page said “ROMDeck profile · 1 player(s)”. A Gopher64 profile whose device is unplugged or is no controller is now reported on the Steam page (“The device bound in gopher64 is unplugged or is no controller”), then made again at the next save.
- **Steam page:** on a tab with no content (empty Activity on the test machine), Down moved the focus back up into the ROMDeck block, and the page went up and down. For Steam, the block comes after the tabs; a Down pressed under the block no longer enters it. Checked on the test machine: Down stays on the tab, Up goes back to the block then to Play, and the other tabs' content stays reachable.

## 0.10.0-alpha.403 — Gopher64 no longer takes the Pico board for a controller; Steam block shown in full (27 November 2026)
- **Gopher64 (test console, GoldenEye 007, alpha.401 check):** the setup assigned the first device Gopher64 listed. On the test console, that is the “Arduino RaspberryPi Pico” board (`event3`), which is no controller: Start and A did nothing. ROMDeck now checks each device Gopher64 offers. It keeps only real controllers (an A button among the device's capabilities) and leaves out the Pico board, as the launcher already does. Checked on the test machine with Gopher64: the pad is kept, in 0.7 s; rolling back gives the file back byte for byte.
- **Steam page on an 844 px high screen (test console):** with the focus on the actions, Steam scrolled only to them. The details grid and the description stayed below the screen, never seen. When the focus enters the ROMDeck block, the whole block is now shown, with room for Steam's legend bar. Checked on the test machine coming back from the tabs.
- The last-played date follows the language: “27/11/2026”, no longer “11/27/2026”.

## 0.10.0-alpha.402 — Controllers set up from the Steam page, full navigation of the ROMDeck block (27 November 2026)
- **Request:** set up controllers also when launching from the Steam page, not only from ROMDeck.
  - The ROMDeck block of the Steam page offers “Set up controllers” for the emulators whose profile ROMDeck can write.
  - It says plainly when the controller will not respond, for example “gopher64 binds no controller to player 1”, or a Gopher64 controller no longer plugged in at the same place.
  - The button opens ROMDeck's setup window for that game directly. “Save this controller profile” or “Back to the game” returns to the Steam page at once.
  - The block then shows “Controllers: ROMDeck profile · 1 player(s)”, and Steam's Play is enough.
  - The launcher's note also points to the Steam page.
  - Checked on the test machine with GoldenEye 007 under Gopher64 and no configuration file: warning, setup and return, then Steam's Play. Start skips the intro and reaches the mission select.
- **The page's controller navigation, reviewed in full on the test machine:**
  - Play ↓ actions ↓ tabs and back; left and right across every action, including the “Host / Join a friend / Set up controllers / Manage” row; B goes back to the library.
  - From Steam's controller and gear icons, on the right, Down reaches the nearest action instead of the first one.
  - Down from the block reaches the open tab instead of the nearest one, which switched the tab shown.
  - A non-ROMDeck game's page is left untouched.

## 0.10.0-alpha.401 — ROMDeck games' Steam pages readable and usable with a controller; controller under Gopher64 (27 November 2026)
- **Request:** ROMDeck pages as well integrated as GameDeck's; the details were barely visible above the Play button. The ROMDeck block of the Steam page now sits **below** the Play row, like GameDeck's. Actions come first (“Play online”, “Manage in ROMDeck”), then the details in a readable grid: console, emulator and core, version, source, size, players, network play, last played. Values are shown in full, wrapping when needed, without ellipses. The description follows in full, up to six lines. The old “Up to reach these buttons” hint is gone.
- **Controller:** Play ↓ ROMDeck actions ↓ Steam tabs (Activity…), and the same way back up. Left and right move between the actions. Before, Down from Play skipped the block. Checked with the virtual pad on the test machine (Bubble Bobble), including “Play online” → “Host” / “Join a friend”.
- **With GameDeck installed:** GameDeck also puts its own slot right after the Play row. The two pushed each other back on every change, and a ROMDeck button lost the focus at once. The ROMDeck block now stays behind another plugin's slot and never moves while it holds the focus.
- The description is no longer cut in the middle of a word (“which flies out horiz”). It is given up to 1,400 characters, cut after the last full word with “…” beyond that.
- **Gopher64 never opened (test console, GoldenEye 007):** the page said “Ready to play”, but Start, A and the stick were ignored. Gopher64 opens a controller only when its configuration assigns one to port 1, and this Gopher64 had no configuration file yet. ROMDeck now reports this case (“gopher64 binds no controller to player 1”). “Play” (ROMDeck profile) first has Gopher64 write its default file, with its own command, then assigns the controller in it. Rolling back gives that default file back, without deleting anything. Checked on the test machine with Gopher64 1.2.1 and no configuration file: the pad is assigned, then Start skips GoldenEye's intro and reaches the mission select.

## 0.10.0-alpha.400 — The game page says how to open PPSSPP's menu (27 November 2026)
- A PSP game's page now says “Select + R3 opens PPSSPP's in-game menu (save states, settings, quit)”, as it says Select + Start for RetroArch. This is PPSSPP's own combination, which ROMDeck's controller profile keeps. Checked on the test machine: Select + R3 opens the menu during Street Fighter Alpha 3 MAX. On the test console nothing said so, and the menu had been opened only with the Escape key.

## 0.10.0-alpha.399 — PSP for two: each console has its own ad hoc address (27 November 2026)
- Street Fighter Alpha 3 MAX trials between two test consoles (three tries, both ways). Each console saw the other's room, but a challenge never arrived: “No response from other player”, and the row vanished from the list. The cause: both PPSSPP carried the same `MacAddress` (`ec:fd:62:d4:ec:73`), and the game recognises its opponent by that address. For the length of a network game, ROMDeck now gives each console its own address. It is derived from the machine id, stable, and marked as locally administered. The player's address comes back when PPSSPP stops, like the other ad hoc settings.

## 0.10.0-alpha.398 — “Set up players” focus, trigger names as in Steam (27 November 2026)
- **“Set up players” dialog (test console, Mario Kart 8).** Going up from “Back to the game”, the focus skipped “Save this controller profile” and “Save then launch” and went on to “Isolated ROMDeck profile”. A nearer row now wins over a button further away in the same column. Reproduced in the navigation bench with the positions measured on the test console.
- **Consistency with Steam, GameDeck and DeckLink:**
  - the triggers are named `L1/R1` and `L2/R2` in the top legend and in the controller test (before: `LB/RB` and `LT/RT`);
  - in French, the update notification and “Paramètres avancés” now name the screen « Paramètres ».

## 0.10.0-alpha.397 — Acquisition without a misleading button, formal French throughout (27 November 2026)
- **Discover page.** When GameSourceHub's authorised acquisition takes over (preview, then explicit confirmation), the certified direct download's “Allow the domain …” button no longer shows. On the test console it made it look as if a new authorisation were needed before installing. The certified direct download keeps that button.
- **Consistency between the plugins.** ROMDeck's French now uses the formal « vous » throughout, as DeckLink 0.7.17 does. About thirty messages still used « tu ». The English texts are unchanged.

## 0.10.0-alpha.396 — “Play” beside the player's EmuDeck shortcut, less work during games (27 November 2026)
- **“Play” when you already have your own emulator shortcut of the same name.** This is the case of EmuDeck's “Mario Kart 8 Deluxe” shortcut, which starts Eden. ROMDeck now makes its own shortcut beside it, named with the console (“Mario Kart 8 Deluxe (Nintendo Switch)”), then starts the game. Before, “Save then launch” stopped on a refusal. The player's shortcut is never changed. This was already the behaviour after an acquisition.
- **During a game, with no task running**, ROMDeck reads its tasks and the launch notice only once a minute, instead of every 20 s. Notifications wait for the end of the game anyway. An acquisition in progress keeps its 3 s pace.

## 0.10.0-alpha.395 — Home: “Featured” banner, “Resume” without hidden files (26 November 2026)
- **Home, “Featured for you” banner.** The first suggestion is shown large, with the game's wide picture from the catalogue, its console and the start of its description. A opens its page. The banner shows only when the catalogue provides the picture.
- **Home, “Resume” and “Recently added”.** These rows now leave out what the library hides: Switch updates and DLC, discs covered by their playlist. On the test console, “Resume” showed “Mario Kart 8 Deluxe [US]”, a file absent from the grid.
- **Game page.** The RetroAchievements line has a line of its own. It used to follow the controller profile line with no separation.
- **Measured on the test machine, no change needed:**
  - library: first usable card in 105 ms after a reload, 54 ms warm;
  - covers: served from the cache (cache headers, ETag, 304 answer);
  - scrolling: no request and no change to the page.

## 0.10.0-alpha.394 — Home: suggestions and the right count; RetroAchievements on the game page (26 November 2026)
From the roadmap review:
- **Home, new “To discover on *console*” row.** It offers four catalogue games for the console you launch most, from the launches ROMDeck records, leaving out those you already have. The catalogue is read only once per console and per revision. The row does not show without a configured catalogue or a game already launched.
- **Home, count.** It now shows “Local games” and counts games the way the library does. Before, it also counted the files the library hides (updates, discs of a playlist). This is the same gap as the one fixed in the quick access menu in alpha.390.
- **RetroArch game page, RetroAchievements state:** on, on without an account, or off, with hardcore mode and where to turn them on in RetroArch. ROMDeck only reads the state from RetroArch's configuration. It never reads the name, password or token, and writes nothing to `retroarch.cfg`.

## 0.10.0-alpha.393 — EmuDeck saves: linked folders are saved at last (26 November 2026)
From a trial on the test console:
- With EmuDeck, `saves/retroarch/saves` and `saves/retroarch/states` are links to RetroArch's folders (`~/.var/app/org.libretro.RetroArch/…`). ROMDeck did not follow them: saving a RetroArch game gave an empty snapshot, shown as a save. Linked folders are now followed when they lead into your save folders or into a Flatpak emulator's data (`~/.var/app`), never elsewhere in your home. A link loop blocks nothing. A restore writes through the same links.
- A folder with no file no longer gives a snapshot. ROMDeck answers “This folder holds no save file: no snapshot was made”.

## 0.10.0-alpha.392 — All-or-nothing save restore, game page focus (26 November 2026)
From the review and independent trials of 25/11:
- **Save restore.** A disk error at the second file left a mix: one file restored, the other in its recent version. Now each current file is kept aside before it is replaced, by a link, or a copy when the disk does not support links (exFAT). If a replacement fails, the files already replaced get their previous content back, and a file the save had added is taken back. The message says “Restore cancelled, nothing changed”, with the name of the copy made before the restore. If that undo failed in turn, the folder holding the previous files is kept, never deleted.
- **Game page.** The page places the focus for 1.4 s while it is drawn. If you went back to the side column during that time, it took the focus back from you. Once the focus has reached the page, any move of yours is respected. A try that has not landed yet, because the page was not drawn, is still made again.

## 0.10.0-alpha.391 — Library: no more empty page, whole title on the selected card (26 November 2026)
From a journey pass in an isolated browser (25/11):
- With exactly 24 games, the library said “Page 1 / 2”, and “Next” led to an empty “Page 2 / 1”. The page count now follows the total counted for the current filters. The estimate is used only while counting, or if counting fails.
- If you remove the last game of the last page, the library goes back to the previous page instead of staying on an empty one.
- The selected card shows its whole title over its cover when it is too long for its two lines. In Discover, it also shows what sets the edition apart. The grid does not move.

## 0.10.0-alpha.390 — In-game controller test: the focus stays (26 November 2026)
From the test console trial of alpha.389:
- Quick access menu, in game: during “Test this controller for 8 seconds”, the focus stays on the test frame, even while trying the D-pad, then returns to the button when it ends. Before, it vanished as soon as A was pressed and only came back after a D-pad press.
- The quick access menu counts games as the library does. It said “5 games in the library” above a grid of 4, because it also counted files the library hides (Switch update, discs of a playlist).

## 0.10.0-alpha.389 — Move a game to another disk (26 November 2026)
- Page of a game ROMDeck installed, “File, saves and uninstall” › Location › “Move to another folder…”: pick another configured game folder (on another disk for instance), with its free space, then confirm. The move is a task followed in Downloads, with cancel: copy into a hidden staging folder, check of every file (size and SHA-256), put in place, library updated, and only then the original removed.
- What goes with the game: its folder (folder game, CUE/BIN), or the file and its saves lying beside it (same name), or, for a multi-disc game, all its discs and its `.m3u` list.
- Never an overwrite: a file with the same name at the destination blocks the move. Missing space blocks it too. An error, a disk removed or a cancel before the end leave the original in place, and the partial copy is removed. An imported game (not installed by ROMDeck) does not move.
- The Steam shortcut keeps working: it starts the game by its ROMDeck id.
- Uninstall: it starts from the folder holding the game, when that folder is configured. A moved game, or one installed before the install folder changed, stays uninstallable.
- Checked on the test machine with a second disk (mounted ext4 image): 2020 Super Baseball moved from its page, then started from its Steam shortcut on the new disk; Aconcagua (213 MB) moved and back; a cancel during the copy leaves the game in place with nothing left over; nearly full disk (100 MB free): “Not enough disk space”. Test machine put back as it was.

## 0.10.0-alpha.388 — Fixes from the code review of 25/11 (26 November 2026)
- Saves: a save being written no longer shows in the game page’s list. It is written under a hidden temporary name, then renamed once complete. Before, the list could show an archive that was not readable yet.
- Steam shortcut after an acquisition: a check started just before ROMDeck reloaded no longer creates the shortcut instead of the new one.
- Finding a moved game: the confirmation searches with one time limit for all folders, as the preview does. Before, the limit restarted for each of up to 32 folders.
- Button test: each controller keeps its own presses. Releasing X on one controller no longer clears X held on the other. The display only updates when it changes, instead of 60 times a second.

## 0.10.0-alpha.387 — The button test lights up on the test console too (26 November 2026)
- Button test (controller setup, and the quick menu during a game): it shows the presses read by the browser’s Gamepad API **or** reported by Steam. On the test console the Gamepad API does list controllers, one of which never reports a press, and it erased what Steam had just reported 60 times a second. The probe run on the test console did show Steam’s presses (X: `(0, 2, true)`). Test machine still shows “X · RB”.

## 0.10.0-alpha.386 — Button test on other Steam builds, advanced options with the D-pad (25 November 2026)
Test console review of alpha.385:
- Button test: ROMDeck also reads the other form in which Steam passes presses on (a list of events). On the test console nothing lit up yet; test machine still shows the presses.
- Advanced setup options: “▴ Hide advanced options” no longer spans the whole width, so down on the D-pad leads to “Test buttons”, no longer to “Test rumble”.
- A selected “Stop the test” is readable: dark text on a light background, instead of green on green.

## 0.10.0-alpha.385 — Previous / Next with the D-pad, a button test that answers (25 November 2026)
Reported by the author on the test console: “I can’t go down to previous / next”, “focus glitches”, “the tests don’t work”.
- Pagination: “Previous” and “Next” form one row. From “Next”, left on the D-pad goes to “Previous”; before, it jumped into the side menu.
- Game grid: it starts fresh on each page or console. Going down from the consoles, the selection lands on the top card just below; before, Steam put it back where it was on the previous page (17th card), and the page jumped.
- Button test (controller setup, and the quick menu during a game): it now reads the presses Steam reports. In Steam’s window the browser’s Gamepad API sees no controller, so nothing lit up. Axes stay at 0 when Steam does not pass them on.
- Checked on the test machine with the virtual pad: grid → “Next”, “Previous” ↔ “Next”, entering the grid from the top; button test: “X · LB” while they are held.

## 0.10.0-alpha.384 — Whole buttons, games under “All consoles” (25 November 2026)
Reported by the author on the test console: “the buttons are cut, and I don’t see the games there”.
- Buttons: every ROMDeck button sat in a dark Steam box, wider or narrower than the button (left menu: 160 px buttons in 153 px boxes). In the console row, that 76 px tall box cut the top and bottom of the selected chip. The boxes are gone: each button is drawn alone, with its own highlight.
- Discover: “All consoles” with no title now shows the whole catalogue, sorted by title, page by page, instead of a message asking to pick a console. Games of unsupported consoles are left out, as for search. A single typed letter still waits for a longer title or a console.
- Checked on the test machine: no box around buttons, selected chip whole (52 px in the 54 px row), “All consoles” shows “!Clik!”, “#1 Anagrams”…; when scrolling, the page goes cleanly under Steam’s bar.

## 0.10.0-alpha.383 — EmuDeck's cloud sync shown (25 November 2026)
- When EmuDeck's cloud save sync is on, Settings › EmuDeck says so. It only runs for games started by EmuDeck (ES-DE, Steam ROM Manager), at the start and end of the game. Games started by ROMDeck save in the same folders but trigger neither upload nor download. ROMDeck only reads the `cloud_sync_status` switch from `settings.sh`, never the provider or the account.
- ROMDeck does not go through EmuDeck's launchers for its native emulators. Those launchers can install a missing emulator, open a blocking window (AutoMap for Ryujinx, Dolphin and Cemu) that Game Mode does not show, or start RetroArch as a netplay host. ROMDeck starts the emulators EmuDeck installed directly, with their settings. The launchers are only used for Xenia and Model 2, Windows programs that have to run through Proton.
- GameSourceHub feedback to the catalogue: the catalogue has no Sega Model 2 platform (nor Model 3); a real Model 2 game launch is still to be checked.

## 0.10.0-alpha.382 — EmuDeck's frames on request, retroarch.cfg always protected (25 November 2026)
- With EmuDeck installed, the RetroArch picture setting says “Picture: EmuDeck’s settings” instead of “RetroArch decides”, and a line explains that it keeps EmuDeck’s decorative frames and per-console shapes. By default the picture stays the same on every console (4:3 for home consoles).
- In that mode ROMDeck now also stops RetroArch from writing `retroarch.cfg` back on exit. Before, this protection only applied with the uniform picture.
- Checked on the test machine with EmuDeck 2.7.1: 2020 Super Baseball, started from its Steam shortcut, shows inside EmuDeck’s Super Nintendo frame; `retroarch.cfg` has the same date and fingerprint before and after the game.

## 0.10.0-alpha.381 — EmuDeck's Xenia Canary and Model 2 Emulator (25 November 2026)
- Xenia Canary (Xbox 360) and Model 2 Emulator (Sega Model 2) installed by EmuDeck are recognised. They are Windows programs that EmuDeck runs through Proton with its own launchers (`Emulation/tools/launchers/xenia.sh` and `model-2-emulator.sh`). ROMDeck goes through the same launchers, with the argument Steam ROM Manager and ES-DE give them: the game's path on the Z: drive for Xenia, the game's name for Model 2. A launcher whose program was removed is not offered.
- Xenia installed by ROMDeck stays the first choice; EmuDeck's is added as another copy, to pick for a console or for one game.
- Before starting a game through an EmuDeck launcher, ROMDeck checks that the Proton version it asks for is installed (Proton Experimental by default, or the one in its `.config` file). Otherwise the game does not start and its page says what to install. Before, the launcher hung on an error window that Game Mode does not show (test machine).
- New console: Sega Model 2. Its games (MAME-format .zip files) go into `roms/model2/roms`, the folder where Model 2 Emulator looks for them.

## 0.10.0-alpha.380 — Switch keys and firmware for EmuDeck's Ryujinx (25 November 2026)
- When the Switch is set to the Ryujinx installed by EmuDeck (`~/Applications/publish/Ryujinx`), ROMDeck installs the keys (`prod.keys`) and the firmware there, in `~/.config/Ryujinx`, the folder this copy reads. EmuDeck points its `~/Emulation/bios/ryujinx/keys` link there.
- Without a setting for the Switch, the Ryubing Flatpak still comes first, as before. EmuDeck's Ryujinx is only used when it is the only one installed. A Ryujinx run in portable mode (`portable` folder beside the program) is never targeted.
- “Check local BIOS” looks at the folder of the Ryujinx chosen for the Switch.
- Checked on the test machine with EmuDeck 2.7.1:
  - GameSourceHub's v22.5.0 keys and 22.5.0 firmware installed through the normal flow into `~/.config/Ryujinx`;
  - Balatro (Switch) launched from its Steam shortcut by EmuDeck's Ryujinx, game on screen;
  - the Switch setting was then put back on the Ryubing Flatpak.

## 0.10.0-alpha.379 — With EmuDeck installed, BIOS files and keys go to the console's emulator (25 November 2026)
- Seen by installing a real EmuDeck (2.7.1) on the test machine: its PCSX2 and Ryujinx copies come before the Flatpaks the PS2 and the Switch launch with. Games still launched with the chosen emulator, but:
  - “Check local BIOS” read the BIOS folder of EmuDeck's PCSX2 (`~/Emulation/bios`, empty) and said the PS2 BIOS was missing;
  - a PS2 BIOS installed from GameSourceHub would have gone to that folder, which the console's PCSX2 does not read;
  - Switch keys would no longer have gone to Ryubing (Flatpak), only to Eden.
- PCSX2's BIOS folder and the Switch emulator that receives keys and firmware now follow the emulator chosen for the console. Without a choice, the usual detection order applies. EmuDeck's Ryujinx has no key import yet; keys then go to Ryubing or Eden, as before.
- Checked on the test machine with EmuDeck: PS2 “✓ SCPH-70004…EUR · BIOS read by PCSX2 in its folder”, Switch “✓ prod.keys · Installed for Ryubing and Eden”.

## 0.10.0-alpha.378 — EmuDeck's Ryujinx, and updates left to EmuDeck (25 November 2026)
- Request: “if EmuDeck is installed, ROMDeck must work with it”.
- Ryujinx (Ryubing) installed by EmuDeck is found in `~/Applications/publish/Ryujinx`, the folder EmuDeck unpacks it into. Before, ROMDeck did not see it and offered a second installation from Flathub. A symbolic link is ignored.
- BigPEmu installed by EmuDeck in `~/Applications/BigPEmu/BigPEmu` is found by alpha.377's folder rule (test added).
- Updating an emulator installed by EmuDeck: ROMDeck leaves it alone and says so (“update it from EmuDeck (Manage Emulators)”) instead of only saying it is not a Flatpak.

## 0.10.0-alpha.377 — EmuDeck as installed on the test console (25 November 2026)
- Vita3K installed by EmuDeck is found: EmuDeck puts it in a folder, `~/Applications/Vita3K/Vita3K`, not in an AppImage. ROMDeck only looks inside such a folder when its name is exactly the emulator's, and only keeps an executable of the same name; a symbolic link is ignored. A Vita3K AppImage or AppDir still comes first.
- Settings › EmuDeck shows EmuDeck's version (“EmuDeck version: branch main, commit 52258a6”, or the release name when there is one). EmuDeck writes no version file: ROMDeck reads the git files of `~/.config/EmuDeck/backend` without running git, without leaving that folder, and reads nothing from `settings.sh` but its path lines. The diagnostic includes it.
- Checked on a copy of the layout surveyed on the test console on 25/11 (`"$HOME"/Emulation` paths, Azahar, Cemu, DuckStation, Eden, PCSX2, RPCS3 and shadPS4 AppImages, Vita3K folder). Test machine has no EmuDeck: nothing changes there.

## 0.10.0-alpha.376 — Discover filters and Home (25 November 2026)
- Discover and Library:
  - the “Advanced filters” button joins the panel's toolbar instead of taking its own row under the consoles: the first games move up by about 80 pixels;
  - the “previous” and “next” buttons for consoles, regions, languages, sources and genres only appear when they do something, instead of staying greyed out (Steam's controller navigation never stops on a greyed-out button).
- Discover:
  - the panel summary names the chosen console (“PlayStation · 1 active filter”) or says “No filter”;
  - the console row opens on the chosen console, even when it is far down the alphabet;
  - “Check the Store” becomes “Refresh the catalogue”.
- Home:
  - the “In the catalogue” tile counted the old imported catalogue (747) while Discover announced 130,009 games: it now shows “Games to discover” with Discover's figure;
  - “Recently added” says when the game was added (“added 19 h ago”) instead of “already played”;
  - the “Resume” and “Game page” buttons are quiet, like those of the grids;
  - the “Browse my library / Discover / Show tasks” row, which repeated the side menu, is removed.
- Checked on screen and with a virtual controller on the test machine.

## 0.10.0-alpha.375 — Visual pass on grids and game pages (25 November 2026)
- Covers: a square or wide cover (DS, PlayStation, Nintendo 64) no longer leaves dark bands. The same picture, blurred, fills the frame behind it, without cropping the cover. This applies to the grids and both game pages.
- Grids: each card's button is quiet and fits on one line; the cover and the title come first. In the library, the console is named in full (“PlayStation”, “Nintendo DS”) instead of its code.
- Library: the subtitle gives the total number of games, no longer those on the page.
- Discover:
  - the catalogue game count has its thousands separator (130,009);
  - the catalogue counters no longer show above a game page.
- Store game page:
  - only what the source provides is shown (developer, publisher, release, genres, modes, local players), otherwise one quiet line;
  - a version with no known size no longer shows “— download”.
- Library game page: “23 launches” instead of “23 launch(es)”, and the emulator's name (“Dolphin”) instead of its id.
- Checked on screen on the test machine.

## 0.10.0-alpha.374 — Fast library with 100,000 games, accurate BIOS check (25 November 2026)
- “All games” shows up without sorting the whole library for each page. With 100,000 games, measured on an ARM computer slower than the test console:
  - first page: 5 ms instead of 138 ms;
  - 500 pages down: 180 ms instead of 920 ms.
- Searches, filters (console, letter, missing, uninstalled, multiplayer) and “Recent” keep their former speed. Those are the cases where walking in order would be slower.
- An index is created when the database opens. No data changes, and the schema version stays 22.
- Consoles › “Check local BIOS” also reads the files ROMDeck placed for the emulator. Before, on the test machine, it showed “✕ prod.keys · absent” while GameSourceHub's keys were installed. It now reads:
  - for the Switch, Ryubing's and Eden's `prod.keys` and `title.keys` (“Installed for Ryubing and Eden”);
  - for the PS2, the BIOS in the folder PCSX2 reads, instead of an example name;
  - for the PS3, the firmware installed in RPCS3.
- The `prod.keys` note says GameSourceHub provides these keys.
- Checked on the test machine: padtest (PS2) started by ROMDeck. PCSX2 finds the BIOS (“BIOS Found: Europe v02.00”) in the folder chosen by alpha.372, and the program sets up the controller.

## 0.10.0-alpha.373 — Join started once, hint on the Steam page (25 November 2026)
- A DeckLink join does not start the Steam shortcut of a game that already runs, nor twice within 20 seconds. This is a precaution: a RetroArch starting again on its own, off the network, after the host closed was seen once on the test console and did not happen again on the test machine.
- Steam page of a ROMDeck game: under “Play online” and “Manage in ROMDeck”, the hint “From “Play”: Up to reach these buttons”. These buttons sit above “Play”, not on its right like Steam's own.
- Checked on two consoles with DeckLink: join with A on a friend's card (2 s); “A player joined your game” on the host; the guest's RetroArch closed 7 s after the host closed (C6).

## 0.10.0-alpha.372 — PS2 BIOS for EmuDeck’s PCSX2 (25 November 2026)
- An imported or downloaded PS2 BIOS goes to the folder that the PCSX2 started by ROMDeck reads. It used to go to the Flatpak PCSX2 every time.
- The folder is `[Folders] Bios` from `PCSX2.ini`, for example `~/Emulation/bios` with EmuDeck’s PCSX2 (AppImage), including on an SD card.
- The Flatpak PCSX2 is no longer required. A folder outside the home folder or a removable disk is refused. An existing BIOS is never overwritten.
- On an SD card without hard links (exFAT), the verified file is moved into place.

## 0.10.0-alpha.371 — Emulator settings, third lot (25 November 2026)
- PCSX2: 16:9 widescreen patches and renderer (automatic, Vulkan, OpenGL, software).
- DuckStation: widescreen hack, vertical sync, renderer.
- PPSSPP: full screen. Eden: console mode (docked or handheld).
- The keys were re-read in the test machine's real files. Same guarantees: controller only, preview, emulator closed, copy first, “Restore”.

## 0.10.0-alpha.370 — Navigation findings from the test console (25 November 2026)
- Game page: “Uninstall…” leaves the play bar. Down then A after “Play” could prepare an uninstall. With the sections folded, “File, saves and uninstall” stays a few presses away.
- Game page: after choosing a RetroArch core, the selection stays on that core instead of jumping elsewhere. The core already chosen is no longer greyed out.
- The line under the cores now says that, when joining a friend, ROMDeck redoes the controller preparation by itself.

## 0.10.0-alpha.369 — Controller navigation pass (25 November 2026)
- Discover, with no console chosen: “Last console” and the consoles that have games were on one line running off the screen (up to 2768 pixels on 1280). They wrap, and the d-pad moves from one line to the next.
- Settings: “Remove” a folder from the list needs a second press (“Confirm removal”).
- Full controller pass, tab by tab, on the test machine: Home, Library (right leads to the first game), Systems, Downloads, Settings (walked to the last button); no dead end left.

## 0.10.0-alpha.368 — GameDeck's review: console page, “Play”, library, a friend's arrival (25 November 2026)
- Console page (Systems): the emulator's settings come first. The launch command (executable and arguments) is folded under “Launch command (advanced)”. “Erase” on an argument needs a second press (“Confirm erasing”): one stray A erased an argument of the command.
- Game page: the first button is called “Play” (no longer “Set up and play via Steam”); it still asks for the players when needed. “Requirements and diagnosis” is folded when all is ready, and opens by itself when something is missing.
- Library: “State”, “Shortcuts” and “Letter” sit under “Advanced filters” (with the number of active filters), as in Discover. Only the search and the platforms remain before the games.
- Host of a RetroArch game: a “A player joined your game” notification when a friend arrives, as the guest is told when the host closes.
- Sizes: “about 0.0 GiB” becomes “290 KiB” or “12 MiB” for small games.
- Missing cover: the tile shows the console and the title, without “Cover unavailable” spelt out.
- Settings: a line says that handhelds and arcade keep their core's shape when home consoles are in 4:3.

## 0.10.0-alpha.367 — Joining with the host's core, even with prepared controllers (25 November 2026)
- Joining a friend who plays with another RetroArch core: when the game's controllers were prepared for its current core, ROMDeck refused to change the core (seen on the test console). For a join, it now undoes that preparation, takes the host's core, then prepares the same players again in the same order. DeckLink says so in one line (“controllers prepared again for 2 player(s)”). If the new preparation fails, the previous core and preparation come back, and the reason is given.
- Emulator settings whose key is absent from the file show the emulator's default value, marked “(default)”, instead of “Emulator's value”.

## 0.10.0-alpha.366 — Emulator settings, second lot: Flycast, melonDS, RetroArch core options (25 November 2026)
- Flycast (Dreamcast, NAOMI, Atomiswave): internal resolution (480p to 1920p), 16:9 wide screen, integer scaling, frames per second on screen. The setting names were re-read in the installed Flycast.
- melonDS (DS): screen layout (natural, vertical, side by side, hybrid), screen sizing (even, one screen large, one screen only…), swapped screens, integer scaling.
- RetroArch core options, on the console's page, once the core has run once. Nintendo 64 (Mupen64Plus-Next): renderer (GLideN64 or ParaLLEl-RDP) and the resolution of each. PlayStation (PCSX-ReARMed): doubled resolution and dithering. The options are written to the core's own file (`.opt`), with the same guarantees: preview, confirmation, RetroArch closed, copy first, “Restore”.
- Everything stays doable with the controller, without a keyboard.

## 0.10.0-alpha.365 — Emulator settings from ROMDeck, with the controller (24 November 2026)
- New: a console's page (Systems tab) has a “<emulator> settings” section for PCSX2, Dolphin, PPSSPP, DuckStation, Azahar and Eden (scale only for Eden). It holds the internal resolution, the picture shape, texture filtering, the frames-per-second counter and, depending on the emulator, vertical sync, full screen, frame skip, precise geometry (PGXP) or the 3DS screen layout. Everything is done with the controller, without a keyboard: A moves to the next value.
- Nothing is written without “Check the changes” (current value → new value) then “Apply”. Writing is refused while the emulator is open, or when its file changed since the preview. The file is copied before each change, and only the lines concerned are modified.
- “Restore the settings from before ROMDeck” puts the file back as it was before ROMDeck's first change, after a confirmation.
- A game's page has an “Emulator settings (<console>)” button that opens this section.
- When the emulator was never started, its settings file does not exist yet: the page asks to start it once.
- RetroArch games: home consoles (NES, Super Nintendo, Master System, Mega Drive, PlayStation, Saturn, Dreamcast, PC Engine, Nintendo 64…) are all in 4:3, as on a television of the time. Measured on the test console with alpha.364: the shape given by each core still made three widths (NES 1.28, Master System 1.52, PlayStation 1.33). Handhelds and arcade (vertical games) keep their core's shape. “Home consoles: 4:3 / core's shape” setting in Settings.

## 0.10.0-alpha.364 — The same picture on every console, Steam page block in its place (24 November 2026)
- RetroArch games: the same picture on every console, in the game's own shape, without decorative frame. Before, on a console with EmuDeck, the NES was stretched over the whole 16:9 screen, the Master System framed by EmuDeck's bezel and the PlayStation in 4:3. These differences came from per-core settings that RetroArch loads after ROMDeck's. For games ROMDeck launches only, those per-core settings are skipped. RetroArch also no longer saves its configuration when a ROMDeck game quits: your `retroarch.cfg` stays as it is, but a setting changed in RetroArch's menu during a ROMDeck game is not kept. The “Picture of RetroArch games” setting (Settings) hands the decision back to RetroArch. The rendering chosen per console (sharp, smooth, CRT) still applies.
- Steam page of a ROMDeck game: the ROMDeck block always sits between the game's image and the “Play” row. Before, it moved from one display to the next, sometimes under Steam's activity feed, off the screen. It is also a little more compact (description on two lines).
- Systems tab: the active filter carries a check mark, like the Library's.

## 0.10.0-alpha.363 — Ergonomics list, second lot: network play, home, game page, downloads (24 November 2026)
- Steam page of a ROMDeck game: a “Play online” button next to “Manage in ROMDeck”. It offers “Host a network game” and “Join a friend (DeckLink)”. Hosting checks network readiness then starts the game; when it cannot, the reason shows under the buttons. Before, it took four screens and three presses.
- Joining a friend who plays with another RetroArch core: ROMDeck installs that core from GameSourceHub, with the same checks as the Systems tab, takes it for this game only, then joins. DeckLink says so in one line. When GameSourceHub does not offer that core, or when this game's controllers are prepared for its current core, nothing changes and the reason is given.
- When the host closes a RetroArch game, the guest's RetroArch closes too, with a “The host closed the game” notification. Before, it stayed open alone without a word. Only that RetroArch is closed, and only after six seconds without a connection to the host. A RetroArch the player closed, or that never connected, is left alone.
- Home: a game already offered under “Resume” no longer shows again right below under “Recently added”. Titles wrap on two lines instead of being cut; the console and the launch count each have their own line.
- Systems tab: it opens on the consoles that have games. “All” stays one press away. A search that only finds a console without games still shows it.
- Downloads: failures can be put away, one at a time (“Put away”) or all together (“Put failures away (n)”). They leave the “to fix” count and stay visible under “All”. When “To follow” is empty while older failures wait, the tab says so.
- Library: “All games” no longer shows uninstalled games. They stay under the “Uninstalled (n)” filter.
- Game page: an “Uninstall…” button next to “Play” opens the uninstall section and puts the selection on “Prepare uninstall”. Nothing is removed without the preview and the second confirmation. In the Steam section, “Forget the link” and “Remove from Steam” sit under their own title, “Detach from Steam”.
- Header: the key hints are easier to read, and the “← Back” button is smaller (it repeats the B button).

## 0.10.0-alpha.362 — Ergonomics list: notifications, game page, game name (24 November 2026)
- Grouped notifications: messages that arrive during a game show on the return to Steam. Beyond three, they are grouped into one line per kind: ready to play, finished, failed. Before, only the first three showed and the rest were lost (the Master System's “Ready to play” never came).
- “Finished: RetroArch core installation” now says which core, and for which console (“FCEUmm · Nintendo Entertainment System”).
- Game page: opening a library page with the controller puts the selection on “Set up and play” as soon as it is available, instead of leaving it in the left menu. The selection is never taken back from a button the player already moved to.
- Game name DeckLink shows to friends: the same as the Steam shortcut (“Snow Bros. - Nick and Tom” instead of the file name “snowbros”, “Bubble Bobble” instead of “Bubble Bobble (USA)”). One name per launch, so one notification for the friend.
- Checked on two consoles through DeckLink, test machine hosting (alpha.361): Master System, arcade (Snow Bros.) and PlayStation (Bomberman World). The guest player's input is seen on the host. With the test console hosting this afternoon, these consoles and the NES are done both ways.

## 0.10.0-alpha.361 — Arcade and PlayStation: the requested BIOS is the one of the core that runs the game (24 November 2026)
- Fixed (seen on the test console): with MAME 2003-Plus as the console's arcade core, the preview refused Snow Bros. It asked for “stvbios.zip” and “namcoc74.zip”, which no source offers. FinalBurn Neo needs nothing for this game. The system files requested are now those of the core that will launch the game. When the console's core requires a file nobody offers, ROMDeck tries the console's other cores. It keeps the first one that requires nothing unavailable, for this game only, and says so in the preview.
- Fixed: PCSX-ReARMed runs on its built-in BIOS. It never loads OpenBIOS (`openbios.bin`), because it only looks for Sony BIOS names. For a game launched with this core, ROMDeck no longer downloads a useless BIOS, and the page no longer shows “not verified”: it says the core has its built-in BIOS. With SwanStation, Beetle PSX or DuckStation, the BIOS is still requested as before.

## 0.10.0-alpha.360 — PlayStation: GameSourceHub's SwanStation and Beetle PSX cores install (24 November 2026)
- Fixed (test machine): GameSourceHub publishes three RetroArch cores for the PlayStation, but ROMDeck accepted only PCSX-ReARMed. SwanStation and Beetle PSX (`mednafen_psx`) were refused with “Core not recognised or incompatible with the console”, because ROMDeck's table used a name (`beetle_psx`) that no libretro file carries. All three install now. The older names are still recognised for the settings that use them.
- Checked on two consoles through DeckLink, the test console hosts and test machine joins with one press:
  - PlayStation: Bomberman World, PCSX-ReARMed, battle mode, player 2 plays;
  - arcade: Snow Bros., FinalBurn Neo, Nick and Tom in the same place on both sides;
  - Master System: Bubble Bobble, in sync, the same end-of-game password on both sides.

## 0.10.0-alpha.359 — RetroArch network play: the host keeps player 1's place (24 November 2026)
- Fixed (two test consoles, NES, Bubble Bobble): after joining a game as a guest, a console that hosted next played player 2 in its own game. Its Start no longer got past the title screen. RetroArch saves its whole configuration on exit, the guest's place request included, which stayed in its `retroarch.cfg`. ROMDeck now states every place in the file it appends at launch: the places it does not request are marked “not requested”. A value left in the player's configuration no longer moves anyone. The player's `retroarch.cfg` is not changed.
- Checked on two consoles through DeckLink: NES (FCEUmm), the test console hosts, test machine joins with one press, both players act and both screens show the same state.

## 0.10.0-alpha.358 — Removal from Eden: readable version and named task (24 November 2026)
- Checked by the GameDeck session on the test console: first real removal. Mario Kart 8 Deluxe's 4.0.1 (5 files, 4.86 GB) is removed from Eden's NAND. The author's game shows its original version again, and its files are unchanged.
- Fixed: an update installed with no known version read just “Update”. The line now takes the version from the file name (“v1507328”).
- The tasks that install or remove an update or DLC in Eden have a readable name in Downloads. A notification says when they finish.

## 0.10.0-alpha.357 — Saves: the game's emulator folders first (24 November 2026)
- Fixed (seen by the GameDeck session on the test console): on a Switch game's page, “Saves of this game” offered the folders of every emulator (`saves / azahar`, `saves / Cemu`, `saves / dolphin`…). Reaching the uninstall took more than ten controller stops. As long as no folder is linked, the page now offers only the root and the folders named after the console's emulators (Eden, Ryujinx, yuzu… for the Switch; RetroArch for the consoles it runs). The others wait behind “Other folders (n)”.

## 0.10.0-alpha.356 — Remove from Eden an update or DLC ROMDeck installed (24 November 2026)
- New (request: “undo the tests once they are over”): under “Updates and DLC”, a Switch game's page lists what ROMDeck installed in Eden, even when GameSourceHub does not answer. Each line has “Remove from Eden”. Until now, nothing could take back an update put in Eden's NAND, such as Mario Kart 8 Deluxe's 4.0.1 on the test console.
- A preview says what goes: the files ROMDeck wrote itself in Eden, and the key lines it added. It also says what stays: a file that was there before ROMDeck, a file another add-on ROMDeck installed needs, and always the game itself. Removal is refused while Eden is open.
- After confirmation, the removal runs as a task shown in Downloads. Every file is checked first: a Switch content file is named after the start of its own SHA-256. If a single file has changed, nothing is removed. Eden's key file is copied before it is rewritten. The install record is archived, not deleted.
- New methods `preview_remove_game_supplement` and `remove_game_supplement` (RPC contract: 138).

## 0.10.0-alpha.355 — Mario Kart 8 Deluxe across two consoles: warn when Eden versions differ (23 November 2026)
- Checked between two test consoles (DeckLink, controller only): with the same Eden (v0.2.1) on both sides, two whole Mario Kart 8 Deluxe races in local wireless, without any error. With two different versions (v0.2.1 and master-1848b23121), whoever joined dropped after 44 s to 2 min, either way round.
- “Join” for an Eden game compares the host's announced version with this console's. If they differ, the join still happens, since Sniper Elite V2 and Zombie Army Trilogy did play across these two versions, but the player is warned: “local wireless games may break”. DeckLink 0.6.65 is needed to see the warning.

## 0.10.0-alpha.354 — The Switch host announces the right version (23 November 2026)
- Fixed (seen joining the test console from the test machine): hosting Mario Kart 8 Deluxe from the base `.nsp` announced “v0”, while Eden ran the 4.0.1 installed from the `.xci`'s page. Test machine, on 4.0.1, was then refused: “the host has v0”. The update installed in Eden now counts for every file of the same game, on the host side as in “Updates and DLC” and on the Steam page (alpha.351 only did so on the guest side).

## 0.10.0-alpha.353 — Switch network play without moving the player's files (23 November 2026)
- New (proposed by the GameDeck session after the Mario Kart 8 Deluxe diagnosis): during a network session, Eden keeps only its NAND and SD card in its list of game folders. So it no longer applies an update kept in the player's game folder (the player's 3.0.5) on top of the one ROMDeck installed.
  - The player's list is put back when Eden is closed, with the room settings. A list the player changed meanwhile is kept.
  - No file is moved or renamed.
- “Join” therefore no longer refuses when such an update is in a game folder. “Updates and DLC” still reports it and refuses to install over it.

## 0.10.0-alpha.352 — Steam page of ROMDeck games, as GameDeck does (23 November 2026)
- New (request: “the game page filled like GameDeck's”): the Steam page of a ROMDeck game shows a ROMDeck block. It gives the console, the emulator and its version, the game version, the source, the size, the players on the console, network play, the last session and the catalogue description.
  - The “Manage in ROMDeck” button opens the game's ROMDeck page, ready to play.
  - Usable with the controller: one press up from “Play”.
  - Nothing is added on other games' pages. ROMDeck and GameDeck each change this page on their own without getting in each other's way.
- The game's icon is set on its Steam shortcut when GameSourceHub publishes one, besides cover, banner, background and logo.
- An automatic shortcut (after an acquisition or a join) is no longer blocked by a player's own shortcut of the same name that launches an emulator (EmuDeck, Steam ROM Manager): ROMDeck makes its own beside it, named with the console. Seen on the test console: Mario Kart's base `.nsp` stayed without a shortcut because of EmuDeck's “Mario Kart 8 Deluxe”.
- Checked on the test machine: Mario Kart 8 Deluxe and 2020 Super Baseball pages; focus moves from “Play” to “Manage in ROMDeck”, and A opens the ROMDeck page. Eden's room settings are put back by themselves after the game closes (R12, seen natively).

## 0.10.0-alpha.351 — Switch: updates Eden finds by itself, right file to join (23 November 2026)
- Found on the test console by the GameDeck session: the author keeps a Mario Kart 8 Deluxe 3.0.5 update file in his game folder, and Eden applies it by itself, on top of the 4.0.1 installed by ROMDeck. The two versions mix and network races break.
  - ROMDeck finds such files in Eden's game folders and next to the game, and names them:
    - in “Updates and DLC”, a warning, and a refusal to install another update over it;
    - in “Join”, a clear refusal, with the file's name.
  - ROMDeck never moves the player's files.
- Fixed (alpha.350 still launched the `.xci`): an update installed in Eden counts for every file of the same game. Before, it only counted for the file it was installed from, so the `.xci` came before the base `.nsp`.
- Steam shortcut name: the catalogue title also loses its region (“007 - GoldenEye”, no longer “007 - GoldenEye (USA)”).

## 0.10.0-alpha.350 — Steam shortcut on every install, rooms of the right game and its version (23 November 2026)
Requests relayed by the GameDeck session.
- **Steam shortcut made on every install, with no gesture.** On the test console no acquired game had one: ROMDeck's page only made it if it saw the task end (plugin reload or update in between).
  - The backend now asks for it at the end of each acquisition.
  - At start-up, ROMDeck catches up games installed in the last 24 h that have none.
  - One creation at a time per game; an existing shortcut is never touched; same setting as before.
- **Shortcut name**: the catalogue title (“Mario Kart 8 Deluxe”), else the file name without its tags, no longer “Mario Kart 8 Deluxe [USA]”. The Steam page images follow the shortcut's creation, as before.
- **Eden public rooms**:
  - each room says what is played there (“Played there: Mario Kart 8 Deluxe (3), …”);
  - a room kept for another game no longer counts for this one, even with a member playing it (“ACNH Only” showed under Mario Kart);
  - a room naming this game under another id is recognised;
  - “all games” rooms count only when someone plays this game there;
  - the game version a room asks for (“Use Game Version: v4.0.1”) is shown, in orange when it differs from the update ROMDeck installed.
- “Join” for a Switch room takes the best file even without a shortcut: ROMDeck then makes that file's shortcut instead of launching another file of the same game.

## 0.10.0-alpha.349 — Switch: file with a built-in update detected, base file preferred to join (23 November 2026)
- Cause found by the GameDeck session in the test console's Eden log (Mario Kart 8 Deluxe): the player's `.xci` carries its own 3.0.5, and the 4.0.1 ROMDeck installed in Eden was added on top. Eden then ran the 4.0.1 program on 3.0.5 data, and network races broke.
- ROMDeck now reads how many titles an `.xci` or `.nsp` holds (game, update, DLC), from its content-metadata names, without any key.
  - “Updates and DLC” warns when the file already carries an update and refuses to install another over it, with the reason.
  - “Join” for a Switch room prefers, among the files of the same game, the one with the host's version, then one without a built-in update. Before, the first file found was used.

## 0.10.0-alpha.348 — Version announced to a friend fixed (23 November 2026)
- Fixed (seen on the test machine right after alpha.347): the version announced to a friend for a game acquired by ROMDeck read “1”, the acquisition task's format number, not the game's version. It stays empty when ROMDeck does not know the version; the exact release and file are still announced.

## 0.10.0-alpha.347 — Same version as your friend, shortcut made on join, RetroArch menu with the controller (23 November 2026)
- New (request: “tell each other which version you have, to take the same ones every time”):
  - the host announces where its exact file comes from (GameSourceHub game, release and file) in the version DeckLink shares;
  - when your console does not have the same file, “Join” says so, and the game's Discover page marks “Your friend's version” with “Get your friend's version”. The button prepares the acquisition of that very file, with the usual preview and confirmation.
  - DeckLink 0.6.63 is needed on both sides.
- “Join” without a Steam shortcut (R3, seen on the test console): ROMDeck now makes the game's shortcut itself, as after an acquisition (same setting), then goes on with the join. It never replaces an existing shortcut. Before, you had to leave DeckLink and go through the game page.
- RetroArch menu with the controller (request: emulator menus usable with the controller): Select + Start opens RetroArch's menu in games launched by ROMDeck (save states, disc, core options, quit). On test machine no combination was set, and Steam takes the Guide button. A combination the player already set in RetroArch is kept. Setting in Settings, next to the Nintendo buttons.

## 0.10.0-alpha.346 — Netplay refused up front for non-deterministic cores (23 November 2026)
- “Host” and DeckLink joins read the RetroArch core's info file (`savestate_features`). RetroArch only opens a netplay session for a “deterministic” core. Before, GoldenEye 007 (Mupen64Plus-Next) started on the test machine but never opened a room (“Core does not support netplay”). ROMDeck now says so before launching anything.
- Seen on the test machine: both RetroArch Nintendo 64 cores (Mupen64Plus-Next, ParaLLEl N64) are “serialized”, so they have no netplay. Two-console N64 would need a standalone emulator with a netplay server (RMG, simple64, gopher64); that is not integrated yet.

## 0.10.0-alpha.345 — Defects seen on the test console: Nintendo buttons, update list, rooms, Eden settings (23 November 2026)
Defects reported by the GameDeck session on the test console (R1 to R15).
- Nintendo buttons: the pad's A is now the Switch's, 3DS's and DS's A. In Mario Kart 8 Deluxe, “A” went back to the title screen. Applies to Eden, Azahar and melonDS when the game's buttons were not swapped. Setting in Settings, “Nintendo buttons: by label / by position”; it takes effect at the next controller preparation.
- Eden and Azahar settings restored after the game: the room's address, port and nickname, and Eden's network, go back to the player's values once the emulator is closed. A value the player changed in the meantime is kept.
- Updates and DLC:
  - own collapsible section, away from “Prepare uninstall”;
  - a readable label for each line, numbered when two lines look alike, with the source beside it;
  - host codes translated into sentences;
  - installed version that counts the updates ROMDeck installed, with a note that an update built into a `.xci` is not read.
- Public rooms: focus goes to the first room once loaded, one line per room.
- The red error banner closes by itself when you move on, or after 20 s.
- The platform filter counts games as the library shows them: a Switch update file no longer counts as a game.
- GameSourceHub: feedback to the catalogue on Neo Geo, PC Engine and Saturn system dependencies.

## 0.10.0-alpha.344 — Room list before playing, ping, players in this game (23 November 2026)
- New (request: a server list right before launching, as GameDeck does for its launchers): “Set up and play” shows “Play online: public rooms” for RetroArch, Eden, Dolphin and PPSSPP. It is the same list as on the game page: controller filters, choice kept per game, one press starts the game in the room.
  - Eden: each room says how many players are in **this game** (“5 in this game”), from the game each member announces; those rooms come first.
  - Each room's ping (green, orange, red, always with its value in ms), measured once the list is shown and kept for a minute; sort by ping.
- Dolphin: opening the room automatically is tried up to three times (test machine: the menu did not open while the screen slept).
- Checked between two test consoles: Dolphin NetPlay without a keyboard end to end (room opened by itself, joined by itself, game started from ROMDeck). On test machine: a public Mario Kart 8 Deluxe Eden room joined from the new list (5 in this game, 22 ms), the public game “Ads 4/8” joined in the game, then the same “communication error” as between our two consoles: the cut comes from Eden's local wireless on the test machine, not from ROMDeck or DeckLink.

## 0.10.0-alpha.343 — Dolphin NetPlay without a keyboard (23 November 2026)
- New (request: emulator menus usable with the controller): Dolphin's network play no longer needs a keyboard.
  - “Host”: ROMDeck opens the NetPlay room itself in Dolphin's window (Tools menu, Start NetPlay, Host tab, Host button).
  - “Join” (DeckLink or a public room): ROMDeck enters the room for the guest, the address being already filled in.
  - “Start the NetPlay game”, on the game page or in ROMDeck's quick access panel (··· button) while playing: ROMDeck presses “Start” in the room.
  - ROMDeck sends these keys only to this game's Dolphin windows. A failure is written to the session log, and the player can always finish by hand.
- Checked on the test machine (Dolphin 2609b, The $1,000,000 Pyramid): room opened by itself after “Host”, game started from ROMDeck. Guest side: to be checked between two consoles.

## 0.10.0-alpha.342 — Network name, typing from the phone (23 November 2026)
- New (request): Settings › “Network name”. It is the name the other players see in RetroArch, Dolphin, Eden, Azahar and PPSSPP rooms; empty, it is the Steam name.
  - With the controller, A on the field opens Steam's keyboard.
  - “Type on the phone (QR code)”: the phone opens a one-field page served by the console on the local network, for five minutes and once. Nothing leaves the local network, nothing is kept.
- Fixed (two test consoles, Mario Kart 8 Deluxe): in the game both players were called “Eden”, the default Switch profile name. ROMDeck gives it the network name while it keeps that default name, with a copy of the original profile.
- Mario Kart 8 Deluxe tests between two test consoles: DeckLink “Join” in one press, game room seen and joined, race start, on the local network and over the Internet. None of the four races reached the finish: the game's “communication error” after 2 to 4 minutes, with no capture and test machine not overloaded; remaining leads: different Eden versions, mixed game data on one console.

## 0.10.0-alpha.341 — Cores without network play, catalogue being prepared, Dolphin room (23 November 2026)
- Fixed (test machine, 1941 and A.P.B.): ROMDeck offered “Host” with the MAME 2003-Plus and Handy cores, which RetroArch refuses (“Core does not support netplay”): the game started without network play. The page now says so, and hosting is refused before anything starts, with the advice to choose another core.
- Fixed (found by the test console): while GameSourceHub prepares its catalogue, an update's preview showed the raw code “index_preparing”. ROMDeck retries by itself a few times, then says it plainly.
- Fixed (test machine, Wii): Dolphin's NetPlay window showed the game's whole folder and picked its first title (“240p-suite” instead of The $1,000,000 Pyramid). It now shows the hosted game only.
- Checked between two test consoles through DeckLink: Super Nintendo (2020 Super Baseball, Snes9x, guest's inputs seen at the host) and Wii (The $1,000,000 Pyramid, Dolphin, game started for two).

## 0.10.0-alpha.340 — NAOMI: a one-file ZIP is extracted (23 November 2026)
- Fixed (test machine, Capcom vs SNK): some sources publish a NAOMI game as a ZIP holding one converted file (`capcom_vs_snk.zip` → `cvs.dat`). ROMDeck kept it like a zipped arcade set, and Flycast answered “Unknown game”. That file is now extracted; a real multi-file arcade set stays a ZIP.
- Flycast network play (GGPO) tried with this second NAOMI game: same failure as with Akatsuki, “Verification mismatch”, between two Flycast 2.7 instances on one console with identical files. The block lies in Flycast.

## 0.10.0-alpha.339 — Scanned Switch game linked to the catalogue; host again at once (23 November 2026)
- Fixed (found by the test console, Mario Kart 8 Deluxe): a Switch game added by a scan was not linked to the GameSourceHub catalogue, and “Updates and DLC” answered “not linked to the catalogue”.
  - ROMDeck now links it by its title id: it looks the game up by name at GameSourceHub and keeps only the one whose updates or DLC carry the same base id. Without that evidence, nothing is linked.
- Fixed (test machine): “Host” right after closing the game, or after a plugin reload, refused “port 24872 already taken”: ROMDeck's previous room was still alive. ROMDeck now stops its own previous room, never one opened by hand.

## 0.10.0-alpha.338 — Eden rooms: another Eden version is no longer refused (23 November 2026)
- Fixed (found by the test console, Mario Kart 8 Deluxe): “Join” refused an Eden of another version than the host's (v0.2.1 against master). Yet these two versions met in local wireless on 22 November (Sniper Elite V2, Zombie Army Trilogy).
  - The version check stays for Azahar, whose room really refuses another version (Star Rush). Eden's version is still announced.

## 0.10.0-alpha.337 — Switch rooms: same game, not same file; more patient inspections (23 November 2026)
- Fixed (found by the test console, Mario Kart 8 Deluxe): “Join” on a Switch game required the host's very file. Test machine had the game as `.nsp`, the test console as `.xci`: refused as “not the same file (SHA-256)”.
  - Eden's local wireless needs the same game and version. The host now announces the title id and the version it runs, including an update installed by ROMDeck. The guest joins with any file of that game.
  - Another version is refused clearly (“the host has v…, this console v…”) with the way to match it: “Updates and DLC” on the game page.
- Fixed: the version of a “[title][USA][v0]” file was not read (three-letter region).
- Fixed (test machine, NAOMI): GameSourceHub reads the archive at its host to inspect it, which exceeded the 15 s given to every request (Capcom vs SNK, Street Fighter Zero 3 Upper, and N64 on the test console). The inspection now has 90 s; both NAOMI archives are inspected in 18 to 21 s.

## 0.10.0-alpha.336 — Install an update or a DLC alone into Eden (23 November 2026)
- New (request): from “Updates and DLC” on an installed Switch game's page, an update or a DLC is downloaded and installed alone into Eden, without touching the base game.
  - Pressing a line opens the preview: GameSourceHub's authorization, the game's emulator, the installed game's identity, a link ready at the host. “Download and install into Eden” starts a task followed in Downloads.
  - GameSourceHub does not certify these files. Before writing anything, ROMDeck checks the NSP it received: its tickets or metadata must name this base game, with the right kind (update or DLC). A file of another game is refused.
  - Installed like Eden's “Install Files to NAND”: contents copied into the NAND, never over a different file; title keys added the way Eden stores them, after a copy of the key file; a manifest of what was written.
  - A pack (“2 DLC”) is installed file by file, after all of them are checked.
  - The installed line is marked “installed by ROMDeck”.
- Fixed: the page sent the source's label (its display name) instead of its id; GameSourceHub answered “Invalid reference”.
- Checked on the test machine: Sniper Elite V2's update 5 (VikingFile), which Eden applies at launch (“Update (v0.5.0) applied”, game in 1.0.5); Trine 4's pack of 2 DLC installed, the game starts with it.
- Limits: Eden only (Ryubing later); NSP only; DLC present in the NAND but not yet seen in the game.

## 0.10.0-alpha.335 — Public Dolphin sessions joined from the game page (23 November 2026)
- New: a public Dolphin session (Dolphin's list) of the same disc, without a password and not started yet, can be joined from the game's page.
  - Dolphin opens with the session filled in: its traversal code (Dolphin's server finds the host, even behind a router), or its address when the host is direct. As from DeckLink, the game's controllers are the session's.
  - The code comes from the public list, read again by ROMDeck when joining; the page cannot choose it.
- GameCube and Wii games in `.rvz` or `.wia` are recognised in the list (disc id read in the header); before, only `.iso` files were.
- A password-protected session (Dolphin then publishes its code encrypted) or one already playing stays listed but is not offered.
- Limit: checked through the launch command and the real list; no open public session of our games, so the real join is not verified yet.

## 0.10.0-alpha.334 — Public RetroArch rooms behind the relay (23 November 2026)
- Fixed: RetroArch's public list announces rooms that go through its relay (the host is behind a router) as “connectable”. ROMDeck would have joined them at the host's address, which does not answer.
  - These rooms are now joined through RetroArch's relay, with their session number (`--mitm-session`). The page marks them “RetroArch relay”.
  - The session number comes from the public list, read again by ROMDeck when joining; the page cannot choose it.
- A host neither open nor relayed is called “unreachable”; before, it was wrongly blamed on the relay.
- Limit: checked on the real list (6 relayed rooms out of 26) and through the launch command; no relayed room of our games was open, so the real join is not verified yet.

## 0.10.0-alpha.333 — Azahar and melonDS follow the button swap (23 November 2026)
- Fixed (found by the test console, Mario Party Star Rush): “Set up players” offers to swap A/B or X/Y, but Azahar (3DS) and melonDS (DS) kept Nintendo buttons by position. A player who wanted to confirm with the bottom button could not.
  - Both emulators now apply the chosen swap, like RetroArch, PCSX2, Eden and Dolphin, and the players screen offers it for them (it did not show it).
- By default nothing changes: A stays the right-hand button, as on a Nintendo console.

## 0.10.0-alpha.332 — Switch title id read in the NSP (23 November 2026)
- Fixed (test machine, Sniper Elite V2): a Switch game whose file name carries no title id could be matched neither to its updates nor to Eden's public rooms.
  - ROMDeck now reads that id in the NSP header, without any key: the ticket's name (`<id>.tik`), or the `.cnmt.xml` metadata when present (with the version).
  - A few KiB are read, nothing is decrypted; an unexpected file gives nothing rather than a guess. XCI files are not read.
- Names such as “[title][US][v0]” and “[v0(…” are recognised too.

## 0.10.0-alpha.331 — Updates and DLC of an installed game (23 November 2026)
- Fixed: GameSourceHub 0.1.367 publishes its supplement contract as version 2; ROMDeck accepted only 1 and answered “This version of GameSourceHub does not offer this function” on every game. Both versions are accepted.
- New (request, 22 November): an installed game's page has an “Updates and DLC” section.
  - It lists that game's updates and DLC at GameSourceHub, whatever release carries them, newest updates first.
  - Each line is compared with the installed file: same base game or not, newer or already superseded. The identity comes from GameSourceHub or, failing that, from the Switch file name (`[0100…][vN]`).
  - A line made for another base game is shown but never offered. When the identity is missing, the page says so instead of guessing.
  - Nothing is downloaded when the list is shown. Pressing a line opens GameSourceHub's preflight, which says whether automatic installation is possible.
- Limit: installation into Eden or Ryubing is the next lot; GameSourceHub still allows it only for reviewed manifests.

## 0.10.0-alpha.330 — Azahar rooms: two consoles no longer carry the same name (23 November 2026)
- Fixed (found by the test console, Mario Party Star Rush): Azahar 2126.2 enters a room under the emulated 3DS's user name, kept in its system save, not under the “Direct Connect” box's nickname. Two fresh profiles are both called “AZAHAR”, and the room refused the second one (“Username is already in use”).
  - When preparing a room, ROMDeck replaces that name with the player's Steam name (10 characters at most), only while it is still “AZAHAR”.
  - A name the player chose is kept. A copy of the original save is made once, beside it (“config.romdeck-backup”).
- Limit: two consoles on the same Steam account carry the same name; then change one in Azahar › Configure › System.

## 0.10.0-alpha.329 — Azahar rooms: a valid nickname is always written (23 November 2026)
- Fixed (found by the test console, Mario Party Star Rush): Azahar's “Direct Connect” box refuses a nickname shorter than four characters and sends nothing. A fresh Flatpak profile had none, and the room stayed silent (“no answer from the room”), even with the same Azahar version on both sides. When preparing the room, ROMDeck now writes the player's Steam name, without accents and at most 20 characters, or “ROMDeck” when it is too short.

## 0.10.0-alpha.328 — Eden and Azahar rooms: a different version is told before launching (23 November 2026)
- Fixed (seen between two test consoles, Mario Party Star Rush): Azahar's room refuses a member of another version without a readable answer. ROMDeck started the game, then wrote “no answer from the room”.
  - ROMDeck now reads the version the emulator writes in its log at each start: that of the installation the game uses (Flatpak, AppImage or AppDir).
  - The host announces it to DeckLink.
  - Before anything is started, the friend joining sees: “Azahar version differs: the host has 2126.2, this console 2125.1.2…”, with how to pick the same copy.
  - Eden too.
  - A version still unknown (emulator never started) blocks nothing.
- Fixed (seen on the test console): “Join” right after acquiring a game answered “Create the game's Steam shortcut first”. ROMDeck does create that shortcut by itself, but only looked at finished tasks every 20 s. During an acquisition it now looks every 3 s, and the message says to try again in a few seconds.

## 0.10.0-alpha.327 — PSP over the Internet: a game hosted on PPSSPP's public relay (23 November 2026)
- New (request: “finish the Internet for PSP”): “Host over the Internet (PPSSPP public relay)” on a PSP game's page.
  - In ad hoc, the consoles send their data straight to each other once they have found one another, so a DeckLink tunnel cannot carry it.
  - PPSSPP can relay the whole game through a public “packet relay” server (aemu_postoffice). socom.cc, PPSSPP's default server, is one: PPSSPP's list gives it in relay mode.
  - The host and the friend joining from DeckLink both point PPSSPP at that server, for this game only. The player's settings come back when the game stops.
  - The game is announced to DeckLink as soon as it runs (`ppsspp-relay`), with no local port to wait for.
- “Host a network game” keeps the local network, with the host console's ad hoc server.

## 0.10.0-alpha.326 — One emulator installed twice: pick the copy per game (23 November 2026)
- Fixed (seen on the test console): at the player's request, ROMDeck installed Azahar 2126.2 as a Flatpak beside EmuDeck's older AppImage (2125.1.2). The Flatpak was never offered: ROMDeck kept one copy per emulator, EmuDeck's first. In “Emulator for this game”, each installed copy is now offered (“azahar · emudeck-appimage”, “azahar · flatpak”). The choice applies to that game only. Elsewhere the first copy found is still the one used, as before, and nothing is removed or replaced.

## 0.10.0-alpha.325 — The emulators' public rooms on the game's page (23 November 2026)
- New (request of 22/11): a game's page offers “Show public rooms” for its emulator, filtered on this game.
  - Sources: RetroArch (libretro's public list, by the game's CRC and the core), Eden (its service's public rooms, by Switch title ID), Dolphin (public sessions, by disc ID) and PPSSPP (public ad hoc servers).
  - Same look as GameDeck's server list: coloured pills by fill (open, almost full from 75 %, full), a grey pill and a dimmed row for a room that cannot be joined (password, other game, relay).
  - Filters that move to their next value with each press of A (game, places, not joinable, sort), kept per game, and 60 rooms at most.
- A on a room joins it the same way as a DeckLink game: RetroArch connects to the host, Eden enters the room by itself, PPSSPP takes the chosen ad hoc server for this game only.
- Safety: the list is loaded only on request (one-minute cache, bounded size and time), sending nothing about the player. Addresses stay in the plugin, and a room is read again from the public list when joining. A private address is never joined from a public list.
- Not yet: joining a public Dolphin session (traversal code), a RetroArch room behind libretro's relay, a password-protected room; Azahar has no public list.

## 0.10.0-alpha.324 — Azahar: the update box is really closed before the room (23 November 2026)
- Fixed (seen on the test console with alpha.323): Azahar's “Update Available” box answers neither the close request nor Escape (it only has “Yes” and “Ignore”). ROMDeck logged it closed while it stayed over the game. ROMDeck now checks after each try that the box is gone. For this box only, it presses Enter, which picks its default “Ignore” button. Any other box that stays open receives no key, and the room is not joined (“stayed open”).

## 0.10.0-alpha.323 — Azahar rooms: the update box and the room window no longer block the game (22 November 2026)
- Fixed (seen on the test console): with Azahar as an AppImage, the “Update … for Azahar is available” box opens over the game at every start. ROMDeck's shortcut went into it and the room was never joined; the controller did not close the box. Before entering the room, ROMDeck now closes Azahar's dialog boxes as their window's close button would (here “Ignore”), without touching the game window. Azahar's setting is not changed.
- Fixed (seen on the test machine): Azahar's room window (“… (1/8 members) - connected”) and the “Direct Connect” box stayed over the game, because Azahar ignores Escape. They are closed by the same close request; the player stays in the room (“Connected” in Azahar's status bar).

## 0.10.0-alpha.322 — Eden and Azahar rooms over the Internet, through DeckLink (22 November 2026)
- New (request: “through DeckLink over the Internet too, for everything”): a friend who is not on the same network joins an Eden (Switch) or Azahar (3DS) room hosted by ROMDeck through DeckLink's encrypted tunnel (0.6.58). The emulator's “Direct Connect” fields get the tunnel's local end (127.0.0.1 and its port), and ROMDeck enters the room by itself as on the local network. The room carries the whole local-wireless game: one tunnel per friend is enough.
- Not verified between two consoles at release time: verified by the tests (the tunnel's whole path, both ways).

## 0.10.0-alpha.321 — PSP: ad hoc game hosted by ROMDeck and joined through DeckLink (22 November 2026)
- New (request: redo through DeckLink the PSP game played by hand): “Host a network game” also works for a PSP game started with PPSSPP. The host's PPSSPP is the ad hoc server. The game is announced to DeckLink as soon as that server listens (TCP 27312), and the friend joins it with “Join” and the same file.
- PPSSPP has no launch option for this: for this game only, ROMDeck writes four settings of `ppsspp.ini` [Network] (WLAN, the ad hoc server on the host, the host's address everywhere, forced first connection). These are the settings that worked by hand between two test consoles (Street Fighter Alpha 3 MAX). The player's own values are noted first, then put back when PPSSPP stops. A value the player changed meanwhile stays theirs.
- Local network only for now: PPSSPP's ad hoc also links the players to each other directly; going through DeckLink's tunnel is still to do.

## 0.10.0-alpha.320 — 3DS: Azahar rooms hosted by ROMDeck and joined through DeckLink (22 November 2026)
- New (request: “other consoles too”): “Host a network game” for a 3DS game run with Azahar opens Azahar's room server (`azahar-room`, UDP 24872, local network) and announces it to DeckLink. Once the game has started, ROMDeck enters the room itself, on the host as for the friend joining from DeckLink, without a keyboard. The game's local play then sees the other consoles.
- Azahar is set up differently from Eden: its default “Direct Connect to Room” shortcut (“Ctrl+Shift”) has no key, so ROMDeck sets one (Ctrl+J) for a room. The Connect button is not the window's default, ROMDeck reaches it with the emulated keyboard. The nickname is the emulated console's name.
- Fixed: Azahar's room server is the same Flatpak application as Azahar, and the launcher refused the game (“org.azahar_emu.Azahar is already open”). The room server no longer counts as the running emulator. It is stopped with the game, sandbox included.
- Verified on the test machine (Azahar 2126.2, Mario Party: Star Rush): room opened by “Host”, “Azahar: room joined” 17 s after launch, DeckLink announces “Verified ROMDeck multiplayer session”. The two-console trial is still to do (the game must be on the test console).
- Reliability: a room record that became stale (server stopped elsewhere) is removed.

## 0.10.0-alpha.319 — Eden rooms: “Connection to room lost” no longer blocks the game (22 November 2026)
- Fixed (test console, guest in Zombie Army Trilogy): when the host left, Eden showed “Connection to room lost. Try to reconnect. — OK” over the game, and neither A nor B on the controller closed it (Enter on a keyboard was needed). After entering a room, ROMDeck now watches this game's Eden windows while it runs: it closes that message itself (title “Error”, OK only) and notes it in `netplay-data/eden-join.log`. Only the windows of the game's Eden process are touched.
- Verified on the test machine (Duck Game, room hosted by ROMDeck, room server stopped): message closed within seconds, game intact.

## 0.10.0-alpha.318 — A hosted game is announced to DeckLink even when the room listens before the game (22 November 2026)
- Fixed (test machine, Zombie Army Trilogy): Eden's room listened before the game counted as “running”. ROMDeck's single announcement then left without “running”, DeckLink ignored it and kept “no verified active session”: the friend saw “Not joinable”. ROMDeck now announces the game only once it runs with its session verified, and retries until then (for the usual watch period).
- Verified between two test consoles: **first Switch game in local wireless between two consoles**, Zombie Army Trilogy, joined through DeckLink with the controller alone. The friend enters the Eden room without a keyboard, finds the host's game under “Local Play”, and both players play the same mission. Eden logs: access point created on the host, connection and synchronisation on the guest.

## 0.10.0-alpha.317 — Eden rooms joinable through DeckLink; “Save then launch” no longer stays silent (22 November 2026)
- Fixed: an Eden room hosted by ROMDeck was never announced, and DeckLink said “Not joinable” (Duck Game, Trine 4 between two test consoles). Eden runs as `Eden.AppDir/AppRun`; the launcher looked for “eden” in the executable's name and ignored the host request. Verified: session published, then “Join” through DeckLink succeeded twice from the test console, controller only, with “Eden: room joined” and no keyboard (guest side of alpha.312's automatic join).
- Fixed: Eden starts in airplane mode with no network interface, and the games' multiplayer did not answer. When the player hosts or joins a room, ROMDeck turns Eden's airplane mode off and picks the interface of the default route (`[Services]`).
- Fixed: “Save then launch” stopped on “global settings already prepared for another game”, with no way out at the pad. When that other game is not running, ROMDeck first restores its original settings (backup), then prepares the requested game. A file changed by hand since then is still refused. Verified on the test machine: Duck Game launched while Trine 4 held Eden's settings.
- Fixed (test console, defect A): the launch dialog no longer closes until Steam really started the game. If nothing starts within 20 s, it says so and suggests what to do (Steam page, diagnostic).
- Measured: Trine 4 has no local wireless; its multiplayer is Nintendo's online play (error 2306-0520 under Eden).

## 0.10.0-alpha.316 — Steam shortcut: a game sharing its name with another plugin's game no longer blocks the launch (22 November 2026)
- Fixed (test console, “Rogue Heroes: Ruins of Tasos” on Switch): the author has the same game as a PC version, with a Steam shortcut made by another plugin. ROMDeck refused to create its own (“exact external shortcut”), and “Save then launch” launched nothing. ROMDeck now looks at what the same-named shortcut runs. If it runs an emulator or ROMDeck, it is this game: linking is offered, no duplicate. Otherwise it is another game: ROMDeck adds its own shortcut, named with the console (“Rogue Heroes: Ruins of Tasos (Switch)”), so nobody confuses them.
- Fixed: “Add to Steam” stayed greyed out, so unreachable with the controller, whenever a same-named shortcut existed. It is active and called “Add to Steam (separate shortcut)”.
- Not verified on the test console at publication; verified by tests.

## 0.10.0-alpha.315 — Switch: the key cap uses the newest key set (22 November 2026)
- Fixed (test machine, Trine 4): the firmware chosen by default was 21.0.0. ROMDeck read the version of GameSourceHub's first key set (20.4.0) instead of the newest (22.5.0) and capped the firmware too low. The cap now uses the newest of the key versions offered. The job started with that wrong choice was cancelled before anything was replaced: Ryubing's firmware is intact.
- Fixed: when a firmware or key set was imported again into another emulator, ROMDeck's local record did not note the change (“ryujinx” stayed for an import into Eden). The emulator now follows the latest import.
- Verified on the test machine with GameDeck rc672 (GameDeck defect 11): ROUNDS started with a fresh prefix, the game's network fix no longer opens a terminal; the game goes through GameDeck's `xdg-open` and reaches its menu.

## 0.10.0-alpha.314 — Switch: firmware and keys imported into Eden, the newest firmware the keys cover (22 November 2026)
- New: ROMDeck imports the firmware and keys GameSourceHub serves directly into Eden: `keys/prod.keys`, and the firmware as NCA files in `nand/system/Contents/registered`. It follows the Eden-specific import contract GameSourceHub publishes (`emulator_firmware_import:eden:v1`, `user_keyfile_import:eden:v1`). Prerequisites go to the game's emulator: Eden, or Ryubing when chosen. Until now everything went through Ryubing as a Flatpak, which the test console lacks.
- The former firmware is never deleted: it is set aside (`registered.romdeck-backup-<date>`) before the new one takes its place. A firmware imported into Ryubing no longer counts as installed for a game run with Eden.
- Instruction (“take the newest GameSourceHub offers”): when a firmware has to be chosen, ROMDeck takes the newest by default, but only among those GameSourceHub's newest key set can decrypt. Measured on the test console: firmware 23.5.0 with 22.5.0 keys stopped Ryubing (“Unable to decrypt NCA section”); 22.5.0 starts.
- Fixed: after a plugin restart, the Eden room server outlived its game. ROMDeck now records its process number and stops it 30 s after the game ends. Another process under the same number is never touched.
- Fixed: the game page said “prod.keys imported by the user” for keys that came from GameSourceHub; it now says “prod.keys present”.
- Verified on the test machine: firmware 22.5.0 downloaded (325 MiB) and imported into Eden in 25 s, 238 flat NCAs, the former one kept beside it. Eden starts Duck Game again (“Installed firmware: 22.5.0”).

## 0.10.0-alpha.313 — Switch: firmware and keys from GameSourceHub, nothing brought by hand (22 November 2026)
- Instruction: “GameSourceHub provides everything the consoles need”. For a Switch game, missing firmware and keys are now taken from GameSourceHub during the game's installation. ROMDeck downloads, verifies and imports them with the adapter the Systems tab already uses (Ryubing, then copied to Eden at the end of the installation). Keys come before firmware, whose import requires them. Until now, the firmware chosen for a game was refused (“client_adapter_import_required”).
- The `prod.keys` a game declares “to import yourself” is replaced by a key set GameSourceHub serves as a direct download: Eden's first, newest first. Valid keys already present (Eden or Ryubing) are kept and nothing is downloaded.
- Fixed (test console, 22/11): the “Switch firmware” group (ten firmwares) required a choice although Eden already had its firmware, which ROMDeck did not count. A firmware already in Eden or Ryubing now suffices (“nothing to download”). Otherwise ROMDeck takes the one it already installed, else the newest. The player can still choose another.
- If the import is not possible, the reason shows on the game page (for example “ryujinx Flatpak compatible non installé”).
- Verified on the test machine (Mario Kart 8 Deluxe): the group takes the already installed firmware 22.5.0 by default and the local keys are recognised; no prerequisite blocker remains. The game stays blocked by its only source (one catalogue site, with files on two hosters), see the next batch.

## 0.10.0-alpha.312 — Switch: entering an Eden room with the controller alone (22 November 2026)
- New (request): no keyboard is needed any more to enter an Eden room. Once the game has started, ROMDeck itself opens “Multiplayer › Direct Connect” (address, port and name already filled in), connects, accepts the “Game already running” warning, then closes the room window Eden opens in front of the game. The player stays in the room and gets the game back. This holds for the friend joining from DeckLink and for the host, who enters their own room.
- The keys go only to the windows of this game's Eden process, through the X server (no library, no external command). Nothing reaches any other application and the real keyboard state is not changed. ROMDeck presses nothing if the game's window does not appear. If the room refuses the connection, its message and then the “Direct Connect” window are closed to give the game back. Entering by hand (Ctrl+C) still works. The steps are written to `netplay-data/eden-join.log`.
- Measured in Eden's sources: `eden-cli -m` never creates its room member (`Network::Init()` is missing from that frontend), and the Qt window has no option to join at startup. The “Direct Connect” window is therefore the only way in.
- Verified on the test machine (Eden nightly 1848b23121, Mario Strikers: Battle League, room opened by “Host”): “Eden: room joined” 17 s after launch, without any key press; the game stays in front and the console is in the room (“1/8 members - connected”). The guest side between two consoles remains to be verified: two test consoles have no Switch game in common yet.

## 0.10.0-alpha.311 — DuckStation: no more update window over the game (22 November 2026)
- Fixed (test machine, “1 On 1”): DuckStation opened “Update Available” at launch, over the game, and the controller could not close it. ROMDeck's DuckStation profile (isolated, prepared by “Configure controllers”) no longer checks for updates at startup; the player's own settings are not touched. Profiles prepared before this version need preparing again. Verified on the test machine: the game starts directly.
- Verified on the test console by the GameDeck session: “Save then launch” starts the game again with alpha.310 (Mario Kart 8 Deluxe, 2 players), and Eden v0.2.1 joins the Eden room opened by the test machine (nightly).

## 0.10.0-alpha.310 — “Set up players” screen: three test console regressions (22 November 2026)
- Fixed: “1 controller(s) detected” with two controllers (two test consoles). Chromium only shows a controller in `navigator.getGamepads()` after a press; Steam's list (`ControllerStore`) now comes first.
- Fixed: an error during “Save then launch” was written on the page, behind the launch dialog, and the player saw nothing. The dialog now shows the action's message and errors itself. On test machine the launch succeeds, including when the Steam shortcut has to be recreated; the cause of the failure on the test console will show in that message.
- Fixed: after “Keep the current setup” (right-hand card), “down” stayed on the card and “Launch without changes” could not be reached. With no aligned control below, “down” now goes to the nearest one (checked with the pad on the test machine).

## 0.10.0-alpha.309 — Switch: Eden rooms through ROMDeck and DeckLink (22 November 2026)
- New: “Host a network game” for a Switch game run with Eden opens **Eden's room server** on the console (UDP 24872, private local-network room), announces it to DeckLink as soon as it listens, and stops it when the game closes.
- New: on the host and for a friend joining from DeckLink, ROMDeck fills in Eden's “Multiplayer › Direct Connect” fields: address (the console itself for the host, the host for the friend), port and Steam name. In the game: **Ctrl+C**, then “Connect”, then “OK”; the game's local wireless mode then sees the other consoles.
- Measured: `eden-cli --multiplayer` does not join a room (“Could not access RoomMember”, in nightly 1848b23121 as in v0.2.1); only Eden's Qt window does. Eden warns that joining a room during the game is discouraged; joining still works.
- Verified on the test machine: room opened by ROMDeck, Mario Strikers: Battle League started, in-game connection (“1/8 members - connected”), then “Quick Battle › Local Wireless” creates a room. The two-console test waits for the game on the test console.
- An unread Eden version no longer blocks the invitation: the room itself refuses an incompatible version.

## 0.10.0-alpha.308 — Dolphin netplay through DeckLink: controllers and nickname without preparation (22 November 2026)
- Verified between two test consoles: the Dolphin game hosted on the test machine is joined from DeckLink with the controller, the game starts on both sides, and the test console's player 2 changes their truck in Versus, seen on both screens (18 Wheeler, 11:17 UTC).
- Fixed: with no controller profile prepared for the game, Dolphin's session folder had only the default (keyboard) settings, and no controller responded, on the host or the guest. The session now gets ROMDeck's standard controls: controller N on port N+1, with both device names (the controller itself and Steam's virtual controller).
- Fixed: in the lobby everyone was called “ROMDeck”. Host and guest now take their Steam name (most recent account in `loginusers.vdf`), without accents: “Léa” becomes “Lea”.

## 0.10.0-alpha.307 — correct controller count; test console re-checks (22 November 2026)
- Fixed (test console): “5 controller(s) detected” with two controllers, despite alpha.304. The screen took the larger of two counts, and the backend's counted every kernel joystick: the controllers, their Steam virtual twins (28de:11ff) and the Pico. The count Steam gives the page now wins; the backend's, used only when the page gives none, leaves out Steam's twins and the Pico.
- Verified on the test console by the GameDeck session: GameCube with two controllers under Steam Input with alpha.306 (18 Wheeler, player 2's truck changes with controller 2).
- GameSourceHub feedback: “1944: The Loop Master” (arcade) shipped with a romset incomplete for FBNeo; Mario Kart 8 Deluxe has no acquirable source (follow-up of feedback to the catalogue).

## 0.10.0-alpha.306 — Dolphin: controllers respond under Steam Input too, locally and online (22 November 2026)
- Fixed (test console, GameCube with two controllers: no controller responded; reproduced on the test machine by turning on Steam Input for Xbox controllers): under Steam Input the game only sees Steam's virtual controllers, and Dolphin names a device after SDL (`SDL_GetGamepadName`): “Steam Virtual Gamepad”, whatever controller is behind it. ROMDeck's profiles named “Xbox 360 Controller”. Each control of the profile now targets both devices (Dolphin's `|` operator), since ROMDeck prepares the profile before the game, when the virtual controllers do not exist yet. Verified on the test machine with 18 Wheeler, with and without Steam Input: controller 1 reaches the menu, controller 2 picks player 2's truck in Versus. The network session reuses the same profiles.
- Dolphin profiles prepared before this version are flagged to be prepared again (“Configure controllers”).
- Dolphin network play: the game picked in the “Host” tab is kept from one session to the next; from the second time on, the host only has to press “Host”. Dolphin's window is still driven with the touchpad or a pointer.

## 0.10.0-alpha.305 — library with a controller; old Switch update hidden (22 November 2026)
- Fixed (test console): in the Library and Discover grids, “down” from a card with no card under it (short last row) left for the pagination; it now goes to the nearest card of the next row.
- Fixed (test console): “left” from the first column no longer jumps up to the menu when the menu sits above the content (narrow screen); it still goes there when the menu is on the left.
- Fixed (test console): a Switch update or DLC recorded before alpha.298 was still a library card. It is no longer listed; nothing is erased, neither the file nor the row.
- Verified on the test console by the GameDeck session: Eden for two (alpha.303), each controller drives its own player in Mario Kart 8 Deluxe.

## 0.10.0-alpha.304 — Dolphin netplay through DeckLink (22 November 2026)
- Fixed (test console): “5 controller(s) detected” with two controllers. In the test console's Steam UI the browser API reports no controller, and ROMDeck took the largest count among several Steam lists. It now takes the list of controllers Steam handles (`ControllerStore`), without the Pico.
- New: a Dolphin game hosted from ROMDeck is announced to DeckLink as soon as Dolphin listens (Tools › Start NetPlay › Host, UDP 2626). DeckLink's “Host a network game” opens the same window as “Open Dolphin to play online”.
- New: a friend joining from DeckLink gets Dolphin's window with **the host's address already filled in** (Connect) and their own session controllers; nothing left to type (finding from the night on the test console: address typed with a keyboard). Same checks as for RetroArch and Flycast: same file (SHA-256), same emulator, host on the local network. No Internet tunnel for Dolphin.
- Fixed: Dolphin's window opened for netplay has no game on its command line, and ROMDeck thought it closed: the hosted game was erased instead of announced. The game's session folder is now enough to recognise it. Verified on the test machine: 18 Wheeler hosted from Dolphin's window, room announced (“Network game open”, UDP 2626 verified).

## 0.10.0-alpha.303 — Switch (Eden): the profile targets the controllers Steam gives the game (22 November 2026)
- Fixed (test console, Mario Kart 8 Deluxe for two): when Steam Input wraps the controllers, Eden started by Steam only sees Steam's virtual controllers (28de:11ff), but ROMDeck prepared the profile with the physical controllers' id: no controller responded. SDL hides those virtual controllers from any program Steam did not start, ROMDeck's backend included. ROMDeck now asks SDL for them (`SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD`, the setting Steam gives its games) while it prepares an Eden profile. On a console where Steam leaves the controllers as they are (test machine), nothing changes. Not verified in game on the test console at release time.

## 0.10.0-alpha.302 — 4 players: the remap rewritten by RetroArch stays recognised (22 November 2026)
- Fixed: RetroArch rewrites the remap it loaded when the game closes (`remap_save_on_exit`, on by default), adding its own values around ROMDeck's line. ROMDeck took that for a change by the player: the profile turned “changed” and could no longer be restored or prepared again (test machine, Mega Bomberman, right after alpha.301). The profile stays recognised as long as the adapter line (Team Player, Super Multitap) is there, once, and the file holds only RetroArch settings.

## 0.10.0-alpha.301 — 4 players on Mega Drive/SNES: the adapter is finally plugged in; test console findings (22 November 2026)
- Fixed (Mega Bomberman, two test consoles, cause read in RetroArch's log): the remap that plugs in **Team Player** (Mega Drive) or the **Super Multitap** (Super Nintendo) was written to `<config>/remaps`, a folder RetroArch does not read: it reads `input_remapping_directory` from its `retroarch.cfg`, by default `<config>/config/remaps`. Without the adapter, the game showed four players but green echoed player 1 and controllers 3 and 4 drove nobody, locally as well as online. ROMDeck now reads that folder from RetroArch's configuration. **Games prepared for more than two players with alpha.297 to 300 need preparing again** (“Configure controllers”).
- Fixed: after “Confirm Steam removal”, nothing had the focus (the dialog and the “Remove from Steam” button both go away); “Add to Steam” now takes it.
- Fixed: Decky's file picker shows a link to a folder (EmuDeck's `~/Applications`) as a file; A picked it as the emulator instead of entering it. ROMDeck checks what was picked and, for a folder, reopens the picker inside it.
- Fixed: “Detect and configure automatically” saved the profile without showing it; the page said “No profile saved” until reopened. The profile now shows at once.
- “Prepare automatic installation” now explains the greyed-out choice (✓): the emulator is already on the console, nothing to install, “Detect and configure automatically” uses it.
- An uninstall called from outside ROMDeck's screen says that removing the Steam shortcut is the caller's job (`steamRemovalBy`) and gives its id (`steamAppId`): ROMDeck's backend has no access to Steam.

## 0.10.0-alpha.300 — 4 players online: session settings finally reach RetroArch (22 November 2026)
- Fixed (Mega Bomberman with 4, two test consoles, cause found in the real command line): RetroArch keeps only the **last** `--appendconfig` option. As soon as a controller profile was prepared, the command carried two, and RetroArch dropped the first one: ROMDeck's system file (BIOS folder, saves) and the network place request joined to it. The guest therefore never asked for places 3 and 4, and the host kept only place 1. The files are now joined into a single option, in order: system, controller profile, network.

## 0.10.0-alpha.299 — 4 players online: the guest asks for the free places (22 November 2026)
- Fixed (Mega Bomberman with 4, two test consoles): RetroArch assigns the host's **places**, not the guest's controllers, and refuses any request that includes a place already taken. The guest asked for places 1 and 2, already the host's: it got only one, and its second controller played nobody. The host now announces how many places it keeps for its players (DeckLink session), and the guest asks for the next ones (3 and 4 when the host has two players). DeckLink 0.6.54 is needed on both sides.

## 0.10.0-alpha.298 — Dolphin netplay with your controllers; test console findings (22 November 2026)
- Fixed: in a network game, Dolphin ignored the controller profile prepared by ROMDeck (it only reads its general configuration); the controller did nothing. “Open Dolphin to play online” now gives Dolphin a session folder (`-u`) whose controller settings are the game's; both consoles also start from the same settings.
- Fixed: a Switch update or DLC (title ID ending in something other than 000, e.g. `…800`) no longer shows up as a game; launching it gave “Game updates cannot be loaded directly”.
- Fixed: “Restore the previous configuration” puts the original lines back as they were (Eden's file came back with `key = value` instead of `key=value`).
- Fixed: the detected controller count counted each controller twice when Steam wraps them (7 instead of 3); only the controllers the game will see are counted.
- Fixed: with the multiplayer adapter (alpha.297), the profile capped RetroArch at the number of local controllers (`input_max_users`): in a network game, the other console had no place left. The profile now opens all of the adapter's places (4 with Team Player, 5 with the Super Multitap).
- The launch window puts “Save then launch” before “Save this controller profile”; “Repair prerequisites” is now “Open the … settings to fix it” (it opens the console's settings, it repairs nothing by itself).

## 0.10.0-alpha.297 — up to 4 players per console, online too (RetroArch) (22 November 2026)
- New: for a Mega Drive or Super Nintendo game with more than two players, ROMDeck plugs in the console's multiplayer adapter: **Team Player** (Genesis Plus GX, players 1 to 4) or **Super Multitap** (Snes9x, players 2 to 5). The game page already announced it (“up to eight players with Team Player”, “five with the Super Multitap”) without configuring anything. RetroArch applies that controller type only from a game remap: ROMDeck writes it, checks it and puts it away with the profile when you restore; a remap you made yourself is never overwritten. The choice follows the game's capacity, not the number of plugged controllers, so both consoles of a network game declare the same adapter.
- New: in a RetroArch network game, each controller prepared for the game on this console asks for its own place (`netplay_request_device_pN`). Before, a console brought a single controller, even with two players next to it.

## 0.10.0-alpha.296 — Flycast netplay: same settings on both sides (22 November 2026)
- Fixed: Flycast's settings (`emu.cfg`: plugged devices, created memory cards, analog axes sent) are part of the state compared between both consoles. For a network game, Flycast also gets an empty session settings folder: both consoles start from Flycast's defaults. Your usual settings come back on the next launch.

## 0.10.0-alpha.295 — Flycast netplay: memory cards in the session folder too (22 November 2026)
- Fixed: Flycast's settings file can send VMU memory cards and states elsewhere (on the test machine: `~/Emulation/saves/flycast`). A card already used on one side was enough to fail the check between both consoles. For a network game, both folders are the session's too.

## 0.10.0-alpha.294 — Flycast netplay: the session folder is really used (22 November 2026)
- Fixed: Flatpak forces its own `XDG_DATA_HOME` inside the sandbox whatever `--env` says: Flycast kept reading the game's memory from its usual folder, and the check between both consoles still failed. The session folder now goes through `env` when Flycast starts, as for RPCS3. Checked on the test machine: Flycast looks for its state in the session folder.

## 0.10.0-alpha.293 — Flycast netplay through Flatpak starts again (22 November 2026)
- Fixed: in alpha.292 the session data folder was also given to the `flatpak` command itself, which then could not find its installation (“app/org.flycast.Flycast … not installed”): Flycast did not start for a network game. The folder now only goes to the emulator (`--env` for a Flatpak). Checked on the test machine: the host stays waiting on UDP 19713.

## 0.10.0-alpha.292 — Flycast netplay: both consoles start from the same state (22 November 2026)
- Fixed (two test consoles): a Flycast network game stopped after 3 s on the guest (“Peer verification failed”). Flycast compares the game, the BIOS and the game's saved memory (NVMEM, EEPROM) between both consoles: the one that had already played the game had different memory. For a network game only, ROMDeck gives Flycast an empty data folder of its own; your saves are not touched and are used again on the next launch.

## 0.10.0-alpha.291 — the Pico no longer counts as a controller; your name in Dolphin's NetPlay (22 November 2026)
- Fixed (test console report): the Raspberry Pi Pico, ignored by emulators since alpha.290, was still counted by ROMDeck (“3 controller(s) detected” instead of 2) and could be given a player slot. It is removed from the count, the controller list and the button test.
- The Dolphin NetPlay window opened by ROMDeck carries your Steam name instead of “ROMDeck”.

## 0.10.0-alpha.290 — a USB device that is not a controller is no longer taken for controller 1 (22 November 2026)
- Fixed (seen on the test console, request “it must not be taken into account”): a Raspberry Pi Pico plugged in over USB (2e8a:00c0) was taken by emulators for a controller, ahead of the player's own. ROMDeck's launcher adds it to the list of devices SDL must ignore, after the one Steam already gives, for natively installed emulators as for Flatpak ones.
- Fixed: a Switch game's name kept leftovers of the file name when the title ID had lost its bracket (“SUPER BOMBERMAN COLLECTION v01002D4023E52000]”) or when the site name was written with a space (“Mario Strikers Battle League (nsw2u xyz)”). Applies to games added from now on; existing Steam shortcuts are not renamed.
- New: **“Open Dolphin to play online”** on a GameCube or Wii game page. Dolphin only sets up network games in its window: ROMDeck opens it (without starting the game), with the game's folder in its list and the network set for this session (direct connection, port 2626, your name). Tools › Start NetPlay, then Host or Connect. That window needs the touchpad or a mouse; the next launch is a normal one again.

## 0.10.0-alpha.289 — Eden: player 2 is really connected (21 November 2026)
- Fixed: Eden reads a setting flagged “default value” (`\default=true`) as its default, whatever is written. A fresh configuration file has `player_1_connected\default=true`, and player 2 is not connected by default: ROMDeck's two-controller profile wrote “player 2 connected” to no effect. The Eden profile moves to version 3 and clears that flag on every setting it writes. Eden puts it back on exit for values equal to their default: ROMDeck puts it back before each launch too, like “player N connected”. A version 2 profile is still recognised.
- Checked on the test machine (Mario Strikers Battle League, two controllers): Eden now connects player 2 (“Npad connected 1” in its log), and the second controller responds when bound to player 1. Still open: the game still counts a single controller on the “Single Console” screen; the cause lies in how Eden presents player 2 to the game, not in the controller binding.

## 0.10.0-alpha.288 — a way out of a modified controller profile; the Steam menu entry survives reloads (21 November 2026)
- Fixed (seen on the test console): when an emulator's controller file had been changed after ROMDeck prepared it, everything was refused — prepare, restore, launch, even with “Keep the current configuration” — and the buttons on the game page were greyed out. New **“Keep my controller settings”** button on the game page and in the launch window: ROMDeck leaves the file as it is, forgets its profile for this game (the copy taken before its first write stays in `controller-backups`) and the game launches with those settings. “Configure and play” can then make a new profile; “Restore” will then put back the kept file.
- Fixed: a PSP profile prepared before alpha.287 (first controller only) was considered “already saved”: “Save then launch” did not replace it, it had to be Restored first. The PSP profile moves to version 2; a version 1 profile is still recognised and restorable, and “Save” replaces it directly.
- Steam button menu: alpha.287's guard takes its layer back through a replaceable hook. After a ROMDeck reload, a layer buried under another plugin's is taken back by the new instance instead of staying silent; turned off, it lets the menu through. The chain is followed up to 4,096 levels (433 measured on the test console before the fix).

## 0.10.0-alpha.287 — PSP: every controller responds; the Steam menu entry no longer re-wraps (21 November 2026)
- Fixed: the PSP profile only bound the first controller PPSSPP saw. On the test console another USB device (a Raspberry Pi Pico) was that “first controller” and the player's pad came second: Bomberman responded to nothing. Every PPSSPP pad slot (10 to 13) now gets the same bindings (the PSP has one player). A profile prepared before this version is still recognised: “Configure and play through Steam” replaces it with the new one.
- Fixed: GameDeck, ROMDeck and now DeckLink each add their entry to the Steam button menu by wrapping the same Steam component. ROMDeck only checked the top of the chain: when another plugin wrapped on top, ROMDeck wrapped itself above it at the next check (every 15 s), the other did too, without end — the chain grew and every menu opening went through all of it. ROMDeck now finds its wrapper anywhere in the chain and no longer adds itself again.

## 0.10.0-alpha.286 — controllers answer in PSP games, and a PSP game launches again (21 November 2026)
- Fixed: under Steam's game mode, emulators that read controllers through SDL (PPSSPP in particular) received none while their window did not hold the focus: a PSP game stayed frozen on its first screen. ROMDeck now allows background controller events for the emulator it launches, and for it alone (Flatpaks included).
- Fixed: PPSSPP rewrites its controls file when it quits (its defaults added, ROMDeck's comment removed); the next launch was refused (“The controller profile changed…”). Only the bindings ROMDeck set now count; a binding really changed is still refused.
- Checked on the test machine: Bomberman (PSP) answers the controller up to the “Battle Game” menu, and opens an ad hoc group (“Host a Group (UMD vs UMD)”, waiting for players). Steam shortcut created by itself after the acquisition (alpha.281 feature).

## 0.10.0-alpha.285 — controllers answer in GameCube and Wii games (21 November 2026)
- Fixed: under Steam's game mode (gamescope), Dolphin's window does not hold the input focus, and Dolphin ignored every controller, player 1 included: a GameCube or Wii game stayed on its title screen. ROMDeck now launches Dolphin with background input, for that session only (the player's configuration is not changed).
- Checked on the test machine with two controllers: 18 Wheeler (GameCube) leaves its title screen with controller 1, and in Versus mode controller 2 picks its truck (“2P”). Same trial on Xbox (xemu, 007 Agent Under Fire): controller 2 leaves the title screen.
- Multiplayer trials (continued): on Switch with Eden, player 1 answers; player 2 is still to be confirmed. Ryubing 1.3.3 does not open Mario Strikers on the test machine.

## 0.10.0-alpha.284 — “ROMDeck Store” in Steam's menu (21 November 2026)
- Request: the menu opened by the controller's Steam button (Library, Store…) now shows “ROMDeck Store”, like “GameDeck Store”. The entry is on by default, existing installs included (once); Settings › Steam can still remove it, and that choice is kept.
- Stable order with GameDeck: “ROMDeck Store” goes after “GameDeck Store” when it is there, otherwise after “Library”, whichever plugin loads first. ROMDeck only adds its own entry and leaves the others alone.
- Checked on the test machine: “ROMDeck Store” shows under “Library” after the update.

## 0.10.0-alpha.283 — a Switch game prepared for several controllers no longer locks after its first session (21 November 2026)
- Fixed: after playing a Switch game prepared for several players with Eden, the next launch was refused (“The controller profile changed since it was prepared”), and preparing again or going back was refused too: the game stayed locked. Cause: when the game closes, Steam removes the controllers before Eden saves its configuration, and Eden writes that player 2 is unplugged (`player_1_connected=false`). ROMDeck now puts back that one value at launch, when the game page opens and before preparing or going back; any other change to its controller settings is still refused.
- Found during the multiplayer trials on the test machine (Mario Strikers: Battle League, two controllers). Still open: in game, Eden only receives player 1's controller; player 2 is not taken into account yet (being analysed).

## 0.10.0-alpha.282 — an open game is no longer announced “session inactive” (21 November 2026)
- Fixed: while a console hosted a game checked by ROMDeck, DeckLink showed the friend “Netplay network · session inactive · lobby adapter required”. ROMDeck now announces “session verified” (and “opening” until it is confirmed). Seen during the S4 trial with the test console (21/11, 18:16), which succeeded: the test console joined the test machine's game over the local network in 6 s, 10 to 12 ms round trip.

## 0.10.0-alpha.281 — fixes seen on the test console (21 November 2026)
Defects found with a controller on the test console by the GameDeck session, at the player's request.
- The “A Confirm · B Back · LB/RB Tab · LT/RT Page” bar no longer floats over the bottom of the page: it is in the header, without the “B Back” Steam already shows. The header is lower.
- The confirmation banner (“… added to the queue”) no longer covers the title and goes away by itself after 8 s.
- Downloads: “To follow” shows what runs, what just finished (15 min) and today's failures; old failures stay under “To fix”. The introduction is in plain words, and the raw exception (“ValueError…”) is no longer shown on the cards.
- After an acquisition, ROMDeck adds the game to Steam (the consent button says so: “+ add to Steam”; setting on by default; an existing shortcut is never changed). The acquired game's cover is kept even when its page was not opened.
- Library: A on “Library” goes straight to the first game. After a screen change (home → Discover, a console's choice, an acquisition), the controller gets an element instead of nothing.
- Game page: no more jargon (operation ids, network timings, “zip_directory”, “state candidate”); “Copy the provider diagnostic” stays for support. Sizes are named: “298.7 KiB download” in the Store, “512.0 KiB on disk” in the Library.
- Plurals written out (“7 games on this page”, “1 version available”); “Releases” becomes “versions”.
- Section labels read apart from their state (“Steam and DeckLink · no shortcut”).
- Systems: “Automatic emulator” instead of “To configure” for consoles without a custom profile; “Configure” buttons no longer overflow their card. Settings use the whole width; home tiles readable (12 px instead of 8–10); the row of consoles fades on the right to show it goes on.

## 0.10.0-alpha.280 — ROMDeck looks for its own updates (21 November 2026)
- New (like GameDeck): every 6 hours ROMDeck checks its repository for a new version, and says so once with a notification, never during a game. The notification opens ROMDeck; installing is one press in Settings › ROMDeck update.
- Setting “Check automatically (every 6 h)”, on by default.
- What stays manual, and why: ROMDeck does not run as root, and Decky Loader installs plugins with its own confirmation window. ROMDeck does not bypass it. GameDeck runs as root and installs on its own only a signed (Ed25519) version; our versions are verified by SHA-256.

## 0.10.0-alpha.279 — GameSourceHub 0.1.361: vikingfile resolved by the provider first (21 November 2026)
- GameSourceHub 0.1.361 answered our report from midday: it now resolves vikingfile links itself, through a qualified contract, and counts these games as downloadable. ROMDeck follows that contract first, as the author decided (“keep trusting GameSourceHub”). Its own resolver (alpha.277) is now only a fallback, when GameSourceHub's attempt fails or it publishes no contract. A human step announced by GameSourceHub is never bypassed by that fallback.
- Checked on the test machine: 007 - The World Is Not Enough (PlayStation) and A.S.P. (SNES) stay ready, resolved by GameSourceHub.

## 0.10.0-alpha.278 — 1fichier and FileKeeper (21 November 2026)
- New: the catalogue's 1fichier and FileKeeper links are supported. These hosters make every visitor wait (60 s for 1fichier, a few seconds for FileKeeper), then hand the link over through their own form. The preview reads the page only once: file name, deleted file, password, CAPTCHA or a free quota running. The wait and the form happen when the download starts, shown in the job (“Wait imposed by 1fichier: 62 s”) and cancellable. No CAPTCHA is bypassed, no password guessed.
- Safety: the 1fichier link must stay on 1fichier's storage; FileKeeper's may be on another server, but never on a private address. The file is then inspected and verified like any other download.
- Checked on the test machine: both previews ready with the announced wait; FileKeeper really resolved (5 s wait, resume accepted, 220 MB). 1fichier was not really downloaded: a free download blocks the connection for nearly 4 h, the test console included.
- Written from the contracts the GameDeck session sent (read-only, no file copied).

## 0.10.0-alpha.277 — games hosted on vikingfile install (21 November 2026)
- New: ROMDeck resolves by itself the vikingfile.com links GameSourceHub publishes without resolving them. On a sample of 16 consoles, it was the only source of 41 games (PlayStation, PS2, PSP, N64, SNES, GBA, DS, Wii, 3DS…), all refused until now (“this source’s link resolver is not supported”).
- How: two redirects read without downloading anything, from the public page to the file's link on vikingfile's storage (valid about 48 h, resumable). Each redirect is checked before it is followed. A link leaving vikingfile.com is refused: a missing file redirects to a look-alike domain. The file obtained is then inspected, verified and imported like any other download. The link is never written down or kept.
- Clear messages when it is not possible: file deleted, hoster rate-limiting, page asking for a step in a browser, hoster unreachable.
- Checked on the test machine: “A.S.P. - Air Strike Patrol” (SNES, vikingfile only) resolved, downloaded, extracted from its RAR archive, verified and imported; “007 - The World Is Not Enough” (PlayStation) ready, only waiting for the BIOS choice.
- Measurements and contracts taken from the information the GameDeck session sent on 21/11 (read-only, no file copied).

## 0.10.0-alpha.276 — pass: focus after a cancellation, network play wording (21 November 2026)
- Fixed: in Downloads, after “Confirm cancellation”, the focus landed on nothing, because the button vanished with the job. It now goes back into the job's card (“Resume after a new preflight”), else to the chosen filter. The same applies when the confirmation request expires after 6 s. Checked with a controller on the test machine with a 2.1 GB PS2 download.
- The game page no longer speaks of “local network” only: “Host a network game”, with RetroArch and Flycast, on the local network or over the Internet through DeckLink.
- Checked during the same pass: the Downloads tab stays steady during a transfer (3 updates in 10 s, no long task), and ROMDeck's quick access panel shows no defect.

## 0.10.0-alpha.275 — Flycast over the Internet with DeckLink (21 November 2026)
- New: Flycast games (Dreamcast, NAOMI, Atomiswave) also go through DeckLink's tunnel (0.6.40). Flycast network play (GGPO) expects a partner set in advance. Through the tunnel, each console sees that partner on its own machine: the guest starts with `server=127.0.0.1`, and DeckLink relays the packets between the two consoles.
- The tunnel also serves Flycast on the local network. According to Flycast's code, a host without a partner address sends its packets to its own machine: alpha.270's Flycast local network play therefore probably never worked between two consoles. It had only been checked on a single one. This will be confirmed with the test console.
- Checked on the test machine with Akatsuki Bk Ausf Achse (NAOMI), each half separately, as the two fixed ports do not fit on one console: the hosted game is announced to DeckLink and its Flycast sends its packets to the tunnel; the guest, started by the real ROMDeck join, sends its own to the tunnel. The full trial will be done with the test console.

## 0.10.0-alpha.274 — network play over the Internet with DeckLink (21 November 2026)
- New: a friend can now join a RetroArch game hosted by ROMDeck from another network, over the Internet. This is the option the author chose: the game goes through DeckLink's encrypted direct connection between friends (0.6.39). Nothing is public: no libretro lobby, no public IP address published, no port opened to the outside. ROMDeck starts RetroArch as a guest towards the local end of the tunnel (127.0.0.1), and only for RetroArch. The same game file and the same core are still required.
- Fixed: a hosted game never showed as “joinable” in DeckLink. ROMDeck only tells DeckLink when something changes, and RetroArch opens its game a few seconds after the launch. After “Host”, ROMDeck now watches that port for up to 90 seconds and tells DeckLink as soon as it listens.
- Fixed: RetroArch ignores the port given on the command line when a settings file is appended. It therefore always aimed at port 55435. The port is now also written in that file.
- Checked on the test machine with 007 Shitou: hosted game announced in under 5 s; a second RetroArch joined through the tunnel (“joined as player 2”, 141 KB from host to guest, 23 KB back). The trial between two real consoles is still to be done with the test console.

## 0.10.0-alpha.273 — search the whole catalog, Studio II with a controller (21 November 2026)
- New: in Discover, “All consoles” now searches a title in the whole catalog from two letters. Before, a console had to be chosen first, and the search showed nothing. Each card shows its console; games of consoles ROMDeck does not handle are left out. Checked on the test machine: “Crash” gives 20 games from six consoles, and the game page opens normally.
- New: the RCA Studio II plays with a controller. Its two ten-key pads follow the D-pad and stick (2, 4, 6, 8), then A (5), B (0), X (1), Y (3), LB (7) and RB (9); the second controller holds the second pad. As for the Oric, ROMDeck gives MAME its own controller file and leaves MAME's configuration alone. Checked through Steam with Space War: the controller passes MAME's warning, then X and Y act on the game.

## 0.10.0-alpha.272 — visual pass, lot 1: focus, B button, texts, checks (21 November 2026)
- Visual pass asked by the author, carried out with a controller on the test machine at 1280×800: six tabs, game pages, previews and dialogs. No cut button or overflow found. Tab changes measured at 8 to 45 ms to the first render, with no long task.
- Fixed: the “Set up the players” dialog put the focus on the “−” button, greyed out for a one-player game. The first focus of a dialog or card never goes to a greyed-out button any more.
- Fixed: in Settings, B on a preview (EmulationStation metadata, settings import, kept downloads or safety copies measure) left ROMDeck instead of closing the preview. B now closes it and gives the focus back to its button. The two measures had no way to be closed.
- Fixed: “Restore the previous version” replaced the installed version at the first press. It now asks for confirmation, like the update.
- Catalog game page: “Check compatibility, integrity and destination” showed “Install refused” and a long list of checks for nearly every game, the useful step being further down. The same press now prepares the authorised acquisition (a preview, nothing is downloaded), sums up the unavailable certified download in one line and moves the focus to the next step. For a PlayStation game, OpenBIOS chosen by default therefore shows from the first press.
- Fixed: texts left in French in Steam in English (“choisi :” of the BIOS choice, “Invitation impossible :”, the optional BIOS note, “destination”). A test now forbids this.
- “Check local BIOS”: the PlayStation showed “0 / 1 expected BIOS found” while a BIOS was there. Consoles where one BIOS is enough say so (“1 BIOS found out of 4 possible · one is enough”), and the PlayStation recognises its three regions and OpenBIOS.
- Game and console card buttons: their accessibility label gives the game's or console's name.
- GameSourceHub 0.1.359 fixed the Microdisc folder name (`oric_microdisc`): ROMDeck recognises both names.
- Measured and left: opening a game page takes about 60 ms on the test machine, mostly native work (style, layout), not ROMDeck's code (CPU profile). Another plugin's share was reported to its author.

## 0.10.0-alpha.271 — free PS1 BIOS, Oric, wide images (21 November 2026)
- New: a PlayStation game installs without a Sony BIOS. GameSourceHub 0.1.358 publishes OpenBIOS (PCSX-Redux, free software under the MIT licence), valid for every region. ROMDeck picks it by default when you do not already have a BIOS from the game's region, and says so on the page. A Sony BIOS from the right region stays more compatible: it comes first when installed, and you can always pick another one. Checked on the test machine: DuckStation starts 007 Racing (USA) with the published file, fingerprint included (“Using BIOS: OpenBIOS”, game started).
- New: Tangerine Oric console (Oric Atmos, through MAME), 812 games in the catalog. MAME's system files (`orica`, and `microdisc` for disks) install with the game. A tape loads by itself (ROMDeck types `CLOAD""` for you). A disk boots through the Microdisc controller. With a controller: D-pad and left stick for the arrows, A for Space, B and Start for Return. Your MAME configuration is not changed: ROMDeck passes its own controller file. Checked through Steam with 3D Fongus: the tape loads (6 minutes, as on the real machine), the title screen shows, the controller picks the difficulty and confirms. The disk version boots the Sedoric DOS. Limit: a disk without autostart waits for a program name typed on a keyboard.
- New: the wide images published by GameSourceHub (IGDB screenshots) become the Steam shortcut's banner and the background of the game page in Discover. An image role noted as missing before this version is asked again once, without waiting the usual week.
- Fixed while testing: MAME stopped on an Oric tape or disk (“Read-only file system”), because it opens these files for writing. The game folder is now writable for it, for the Oric only; the tape is not changed (same fingerprint after playing).
- Fixed while testing: MAME looks for the Microdisc file in an `oric_microdisc` folder, while GameSourceHub places it in `microdisc`. ROMDeck keeps a verified copy under MAME's name, in its own data. Reported to GameSourceHub.
- 90 consoles checked out of 97 recognised.

## 0.10.0-alpha.270 — local network play with Flycast (Dreamcast, NAOMI, Atomiswave) (20 November 2026)
- New: “Host a local network game” also works for games started with Flycast. ROMDeck turns on Flycast's network play (GGPO, UDP port 19713) through its settings, as host or guest. DeckLink shows the game only once Flycast's port is open. A friend joins it with the same file and Flycast; a RetroArch game never starts Flycast, and the other way round.
- Dolphin (GameCube, Wii) is not supported: its network play can only be set up in its own windows, with no command-line option.
- Checked on the test machine with Akatsuki Bk Ausf Achse (NAOMI): hosting from the game page through Steam, port open, game announced as verified, join accepted, a second Flycast synchronised (479 GGPO packets each way in 12 s), game closed when it stopped.

## 0.10.0-alpha.269 — local network play with RetroArch (20 November 2026)
- New: “Host a local network game” on the page of a game started with RetroArch (“Steam and DeckLink” group). ROMDeck starts the game through Steam as host (`--host`) with a setting that keeps the game private: no announcement in RetroArch's public lobby, no relay server, no NAT traversal. As long as RetroArch really listens on its port, DeckLink announces the game to your friends.
- New: a friend joins it from DeckLink. ROMDeck checks they have **the same file** (SHA-256 fingerprint) and **the same** RetroArch **core**, then starts the game through Steam as guest (`--connect`). Each refusal says why: different file, other core, address outside the local network, missing Steam shortcut.
- Local network only for now: the host's address must be private (192.168…, 10…, 172.16–31…). Play over the Internet, Dolphin and Flycast will come later.
- Fix found while testing: if RetroArch was already open, the launch was refused but the game was still announced. The session is now written only when the game really starts.
- Checked on the test machine: hosting from the game page, port open, game announced as verified, join accepted, a second RetroArch connected (“joined as player 2”, ping 9 ms), game closed when the game stopped.

## 0.10.0-alpha.268 — memory given back after heavy work (20 November 2026)
- ROMDeck's backend lives as long as Steam. After heavy work, it kept the memory it had used. Measured: reading a 15 MB EmulationStation gamelist left the process at 76 MB once everything was freed. ROMDeck now gives that memory back to the system at the end of each task (scan, import, acquisition) and after reading gamelists: 16 MB in the same measurement. On the test machine, the backend goes from 60 to 56 MB right after a scan, and ends at 62 MB instead of 66 MB after a series of jobs.
- Importing gamelists now reads them once instead of twice.
- Checked: no leak. Three rounds of scanning, 24 Discover pages and 169 game checks move memory by 0.4 MB.
- Code: a function that called itself inside another one (comparing Ryubing controller settings) moved to module level. A test now forbids this pattern, which creates a reference cycle at every call.

## 0.10.0-alpha.267 — Xenia's log kept (20 November 2026)
- Xenia wrote its log (`xenia.log`) in its own application folder, replaced at every emulator update: the log of a session that went wrong was lost. It now goes to `~/.local/share/Xenia/xenia.log`, next to the saves. The profile ROMDeck created the day before is updated when the plugin starts; a profile set by hand is not changed.
- BigPEmu (Atari Jaguar, Jaguar CD) was tried on the test machine: the official Linux archive installs correctly, but the emulator stops on a screen asking for the keyboard S key, then opens its menu without loading the game. It is therefore not offered: the Jaguar keeps its current emulator.

## 0.10.0-alpha.266 — Nintendo DS truly full screen, six more games checked (20 November 2026)
- Fix: melonDS was started without its full-screen option; the window kept its menu bar (File, System, View…) above the DS's two screens. ROMDeck now passes `-f`, and profiles ROMDeck already created are updated when the plugin starts. A profile set by hand is not changed.
- Checked on the test machine with another game on six consoles already validated, each acquired in Discover, added to Steam from its game page, then started from Steam: Nintendo 64 (GoldenEye 007), Game Boy Advance (007 Nightfire), Super Nintendo (3 Ninjas Kick Back), Nintendo DS (Chou Kowai Hanashi DS), Mega Drive (007 Shitou - The Duel), PC Engine (21 Emon). All show full screen.

## 0.10.0-alpha.265 — Xbox 360 with Xenia, games kept as folders (20 November 2026)
- New: the Xbox 360 has an emulator ROMDeck installs itself. Xenia is not on Flathub, so every Xbox 360 game in Discover was refused (“Compatible emulator not prepared”). ROMDeck now downloads the official Xenia Canary Linux archive (version and checksum pinned), takes only the executable and its licence out of it, and puts them in `~/Applications/Xenia.AppDir`. Xenia's saves and content stay in `~/.local/share/Xenia` (non-portable mode), outside the folder replaced by an update.
- New: an Xbox 360 game shipped as a folder (Live Arcade games: `default.xex` with its data) is imported whole, into `xbox360/<game name>/`, in one operation. Before, only `default.xex` was kept (Banjo-Kazooie: 1 file out of 38), and the game could not start. The game is named after its folder, and uninstalling it removes the whole folder, only when ROMDeck created it itself (marker file).
- Checked on the test machine: Xenia installed from ROMDeck, Banjo-Kazooie acquired in Discover (37 files), Steam shortcut created from the game page, game shown full screen from Steam, then stopped with no process left. 89 consoles verified out of 96 (Xbox 360 and Amiga 1200 added).
- Controller navigation pass over the six tabs: every element reached is visible, inside the page, and never hidden under the hint bar; the Systems grid reaches its 96th console. No control cut off on the screens checked.
- Atomiswave: the first 12 games in Discover are refused, because GameSourceHub only gives a hoster web page and no link to a file (hoster resolvers awaited).

## 0.10.0-alpha.264 — lighter public repository (20 November 2026)
- The 182 dated work reports (`docs/NN-….md`) leave the public repository, which goes from 427 to 245 files. The public documentation (guide, installation, consoles, architecture, validation, in French and English) stays; the reports stay in the working copy.
- No code change.

## 0.10.0-alpha.263 — Settings tab split out (20 November 2026)
- Code (audit R-17, step 4): the Settings tab leaves `page.tsx` for `settingsTab.tsx`, moved unchanged. Its context is generated by the TypeScript checker, as for Systems and the game pages. The four previews only this tab shows (settings import, gamelists, download and safety-copy cleanup) live with it; leaving the tab now closes them. `page.tsx` goes from 1,600 to 1,396 lines.
- Fix: when no EmulationStation gamelist is found, the focus went to "Import", greyed out; it now goes to "Cancel". Seen on the test machine.
- Checked with the controller on the test machine: lot 11's Settings journey replayed with the same result as before the split (jump to a section, measurements, settings export then import, update check; reaching the diagnostic fails as before, because of the test script). Gamelist preview then cancel. Test export file deleted afterwards.

## 0.10.0-alpha.262 — image rendering per console (20 November 2026)
- New (audit F-10): Systems › a console › "Choose a RetroArch core" › "Image rendering": Default, Sharp, Smooth or CRT. The choice applies to every RetroArch launch of that console, from ROMDeck as from Steam.
- ROMDeck passes its own file to RetroArch (`--appendconfig`, joined to the BIOS and saves file) and, for CRT, the `crt-easymode` preset shipped with RetroArch (`--set-shader`), in the language of the video driver in use (GLSL for `gl`, slang for Vulkan). The player's RetroArch configuration is never changed; "Default" hands control back to RetroArch. CRT is greyed out when no preset is found.
- Checked on the test machine with Cave Story (Mega Drive, Genesis Plus GX) launched by Steam: scanlines visible with CRT, softened edges with Smooth, launch command checked; choices browsed and applied with the controller; console put back on "Default" afterwards.
- Fix found at the same time: the four choices were stacked while the controller moves through them left to right; they are now on one row.
- New tests: preset by video driver, files and arguments, CRT left out without a preset, joined `--appendconfig` values, choice validated then removed, Steam launcher passing the rendering.

## 0.10.0-alpha.261 — EmulationStation gamelist import (20 November 2026)
- New (audit F-07): Settings › Local analysis › "Import EmulationStation metadata". ROMDeck reads the `gamelist.xml` files of ES-DE, RetroDECK, EmulationStation, or those kept next to the ROMs. It takes the titles, descriptions, dates, developers, publishers, genres, player counts, ratings and covers already scraped, and attaches them to the library games with the same file name.
- A preview gives the number of files found, games described, games recognised and covers before anything is imported. `gamelist.xml` files and images are never changed. "Remove imported data" undoes the import.
- The GameSourceHub catalogue's title and cover keep priority. A file name found in several consoles is only attached to the right console, otherwise it is left out. The imported title is searchable in the library.
- Imported covers load one by one when the card comes into view, never in a burst.
- Security: a gamelist with a DTD or entities is refused; files and images are size-bounded; a symbolic link or a path leaving the folder is refused; reading stays linear even on a crafted file.
- Found on the test machine: Decky's bundled Python has no XML module ("No module named 'xml.etree'"); reading is done without it, and a test now prevents any `xml` or `html` import in the backend.
- Checked with the controller on the test machine with test ES-DE gamelists (`megadrive`, `sega32x`, `gba`): preview "3 gamelists, 3 games described, 2 recognised, 1 cover" (the GBA game present twice is left out), import, title, cover, date, developer, rating and description on the card and the page, then removal; test files deleted afterwards.
- Database: schema 22 (`game_local_metadata` table), backup copy before migration.

## 0.10.0-alpha.260 — Amiga: games that open on the desktop (20 November 2026)
- Air Bucks and 1869 start on the Amiga desktop (Workbench): the game is launched from its icon, with the mouse. Checked on the test machine: the controller is already enough with PUAE. The left stick moves the mouse; an L2 double-click opens the disk, then the game; Air Bucks' title screen is reached. Nothing is automated.
- New: the page of an Amiga game run by PUAE shows these controls: mouse, left click, right click, virtual keyboard. They are read from the PUAE options RetroArch will really apply. If the player changed or turned off the stick mouse, the page says so.
- Fix: a game on several floppies or discs showed the size of its disk list (90 bytes for Air Bucks) instead of the game's. The page now shows the sum of the disks (2.0 MiB for Air Bucks, 4.0 MiB for 1869).
- Tests: two tests from the previous version wrote files into the project folder instead of a temporary folder; fixed. Those files were not in the published archives.
- New tests: default controls, global then core-specific options, mouse turned off, size of a game on several floppies.

## 0.10.0-alpha.259 — PS Vita: uninstalling also removes Vita3K's copy (20 November 2026)
- Fix: Vita3K installs a PS Vita game into its own folder at the first launch. Uninstalling the game in ROMDeck left that second full copy behind. The uninstall preview now announces it with its size, and the uninstall removes it.
- Saves, updates and DLC installed in Vita3K are kept. The copy stays when another library file holds the same game, or when Vita3K's folder holds another title or a symbolic link.
- Checked on the test machine: vitaSnake imported by ROMDeck, preview "Vita3K copy 1.9 MB", uninstall, copy removed, the game's Vita3K save kept; original state put back afterwards.
- New tests: copy found with its size, only the game's folder removed, another title or a symbolic link refused, copy kept when another file needs it.

## 0.10.0-alpha.258 — 1920×1080 display (20 November 2026)
- Visual pass at 1920×1080 on the test machine (the author allowed changing the VM's display). At this resolution Steam scales its interface by 1.42: the page gets 1353×761 points. Every tab, an installed game's page and a catalogue page were checked: no text cut, no button cut, no visible font under 12 points.
- Fix: the cards' "Show the game page" button (Library and Discover) overflowed its card, which cut its right edge; it looked shifted to the right. Steam gives its buttons a 160-point minimum width, more than the 125 a card leaves them. The button now fits the card, centred.
- Checked on the test machine at 1920×1080 then again at 1280×800: buttons centred (31 points on each side), nothing cut.
- New test: the rule that lets the button shrink to its card.

## 0.10.0-alpha.257 — Discover: Y keeps the chosen console (19 November 2026)
- Decision: the Y button in Discover clears the search, region, language, source, genre, the "with sources" filter and the sort, and keeps the chosen console as well as the console row's page. The toolbar button does the same and is now called "Reset filters" (instead of "Reset all").
- New: an "All consoles" choice at the start of Discover's console row, like "All platforms" in the library. It is now the way to clear the console.
- Y also acts when only the sort changed; it does nothing when only a console is chosen.
- Fix: Y pressed on an advanced filter choice (a region, for instance) closed those filters and left the controller without focus; the next press could leave ROMDeck. Seen on the test machine. The focus now goes to the kept console (or to "All consoles").
- New tests: what Y clears and keeps, the "All consoles" choice, the focus after Y, the English labels.
- Checked with the controller on the test machine (English interface): 3DO then the Canada region chosen, Y clears the region, keeps 3DO and puts the focus on it; "All consoles" clears the console; Y with no filter does nothing.

## 0.10.0-alpha.256 — full pass, lot 17: well-formed text to Decky (19 November 2026)
- Fix: a text holding half an emoji (for instance a player's name or a game title received in a DeckLink invite) made the call fail inside Decky's loader itself, before reaching ROMDeck, with a Python traceback. Seen on the test machine during the DeckLink 0.6.23 pass. Every argument sent to the backend is now cleaned of such half characters; a whole emoji is kept.
- New tests: the DeckLink invite and the search reach the loader as valid text; one single route to the backend.
- Checked on the test machine: settings export and import, empty library and Systems lists, call durations unchanged.

## 0.10.0-alpha.255 — full pass, lot 16: interrupted import, replacement and restore (19 November 2026)
- Fix: a save restore could stop halfway. When a folder sat where a file of the snapshot belonged, the error came only after other saves had been replaced. Everything is now checked before the first file is replaced: either all is restored, or nothing changes.
- Fix: a source file deleted during its import gave "No such file or directory". The message now says the file was removed during the copy and that nothing was installed.
- After "Prepare the restore", the focus goes to "Cancel", as for an uninstall (it stayed on the pressed button); the confirmation is right above.
- Checked with the controller on the test machine: a real restore of 33 files with the new check, pre-restore copy kept; next preview with the focus on "Cancel", confirmation reached, cancelled.
- Readable messages instead of "Technical error": file outside the allowed folders, format not supported by the console, interrupted replacement to check.
- New tests: import cancelled then resumed; full disk during the copy then resume; source removed; existing game never overwritten unasked; replacement keeping the previous version; hard stop between the two renames, game given back at the next start; two simultaneous imports; symbolic link refused; restore keeping the saves absent from the snapshot; full disk while staging; snapshot changed after the confirmation; hostile entry.

## 0.10.0-alpha.254 — full pass, lot 15: empty and error states (19 November 2026)
- Fix: with the interface in English, the "Diagnostic" section of a game page kept the suggested action in French ("· Réinstaller depuis une release GameSourceHub compatible…"). A separator glued before a backend message kept it from being found in the dictionary; fixed for every message.
- Fix: a list with no result (library filtered down to nothing, Discover without a chosen console) kept a page bar made of two greyed buttons, where the controller stopped when going down. It is no longer shown when there is nothing to page through.
- The controller plan's issues name who must act in words ("you", "the emulator") instead of the internal code.
- Checked on the test machine in English, screen by screen: library, Discover and Systems with no result, Discover without a console, the page of a game whose file is missing, tasks to fix; no clipped text. The same pass at 1920×1080 needs the test console.

## 0.10.0-alpha.253 — full pass, lot 14: every call measured (19 November 2026)
- The interface's 38 read calls were timed on the test machine through Decky's route: all under 30 ms, except the four that query GameSourceHub.
- Fix: a console's BIOS list (226 to 320 ms) and its RetroArch cores (210 ms) asked GameSourceHub for its entry point before each page, two round trips. They now reuse the one the catalogue screens already share.
- Measured after the fix on the test machine: BIOS 135 ms, cores 117 ms (one round trip, the network time to GameSourceHub's server); Atari 5200 page opened with the controller with its BIOS section.
- The empty lock left next to every downloaded file is removed once the download is done.
- New tests: one entry point for the lists of several consoles; no lock left behind; a 3,000-game library read in under 200 ms (page, search, filter, last page, recent).
- Repository description and topics updated for the forge.

## 0.10.0-alpha.252 — full pass, lot 13: cuts, full disk, restart during a task (19 November 2026)
- Fix: a download stopped during its final check (Steam restart, ROMDeck update or reload) could never finish. Every byte was already on disk, and the resume asked the server for the rest of a complete file: HTTP 416 on every retry, "The provider refused the request". The complete file is now checked in place, with no new call to the server. Without a checksum from the source, only the last 64 KiB are fetched again to prove the remote file did not change (test machine: 872 MiB fetched again before this fix). A partial file longer than the remote file is discarded and the download starts over.
- Fix: a task stopped by a ROMDeck restart showed as "Operation cancelled" although the player cancelled nothing. It now shows as "Interrupted by a restart", still resumable.
- Fix (audit B-08): looking up a provider's address (DNS) had no time limit and could hold a connection as long as the system insisted. It is bounded by the request's timeout, 10 s at most.
- Readable messages instead of "Technical error": not enough disk space (checked before the download), download folder removed during the transfer, file received differs from the expected checksum, file too large, transfer cut by the server, address not found.
- New tests against a real local server: cut in the middle of the file (resume at the right byte), server that stops answering, server ignoring the resume, cancel during the wait before a retry, full disk while writing then resume, folder removed, two downloads of one file, remote file changed between two attempts, existing file never overwritten, restart during a task.
- Checked on the test machine with real Dreamcast downloads: backend restarted at 31 % → "Interrupted by a restart", resumed at 59 MiB of 134, game installed; restarts right after the check → resumed in 5 s with no new download. A stop during the check itself (2 to 3 s) could not be targeted after the fix: covered by the tests.

## 0.10.0-alpha.251 — settings export kept in Documents (19 November 2026)
- The settings export is no longer written into the games' saves folder: it goes into "Documents/ROMDeck" (the Documents folder the system declares, else "~/Documents"), created when needed. Without a Documents folder, it goes into ROMDeck's data folder. A folder replaced by a symbolic link is not followed. Nothing is moved or deleted: an export already made in the saves folder stays there.
- "Import settings…" opens the picker in the folder of the last export.
- Checked with the controller only on the test machine: export written to "/home/deck/Documents/ROMDeck", import picker opened on that folder showing the exported file, B closes the picker.

## 0.10.0-alpha.250 — full pass, lot 12: filters with the controller, catalogue being rebuilt (19 November 2026)
- Fix: the library's "Letter" row could not be reached with the controller, going down or up. Its first button, "◀ Letters", was disabled on the first page, and Steam's navigation never stops on a disabled button: it skipped the whole row. The letter pager buttons now only appear when they can be used.
- Fix: while GameSourceHub rebuilds its catalogue it answers "rom_index_preparing" with a retry delay. ROMDeck only retried for the older "index_preparing" code, and never for Discover's lists: the page stayed empty with "temporarily unavailable". It now retries once after the given delay and, if the rebuild lasts, says so: "GameSourceHub is rebuilding its catalogue; try again in a few seconds".
- Journeys replayed with the controller only on the test machine: the four views of the DeckLink panel (Presence, Friends, Diagnostics, Privacy), the library filters (state, shortcuts, letter and its pages) and Discover's (console, region, sort, reset with Y).

## 0.10.0-alpha.249 — full pass, lot 11: settings within the controller's reach (19 November 2026)
- Fix: on/off options were out of the controller's reach. In Settings › Steam integration, "down" swung the focus between two switches and never went further (Advanced settings, Disk space and Updates could not be reached by going down), and the "Steam" button of the section bar found nothing to select there. Each option is now a button: A switches it, and its state ("On" / "Off") is written next to its name. Same fix for "Only for my emulator" in Systems.
- Journeys replayed with the controller only on the test machine: the whole of Settings end to end (47 stops), measuring kept downloads and safety copies, settings export, update check, diagnostic; resume from Home; the quick-access panel ("Open ROMDeck", "Resume" opening the game page ready to play without starting anything).

## 0.10.0-alpha.248 — in-game timers and backend measured, game page loading split (19 November 2026)
- No visible change for the player. Measurements on the test machine in addition to alpha.247: ROMDeck's process uses 0.02 % of one core at rest and in game, 0.10 % in game with its quick-access panel open (the panel checks the state every 2 s and stops when closed). When the plugin restarts, the old process stops in 7 ms with no thread left and the database closed.
- Main page split, third step (audit R-17): the loading of the library game page and of the Discover game page lives with them, called at the same moment as before; the main page is down to 1,556 lines. No loading belongs to a single part: the B button, closing a page and the screenshot viewer need it, so the state stays in the page.

## 0.10.0-alpha.247 — full pass, lot 9: timers and listeners measured (19 November 2026)
- No change for the player: check of ROMDeck's and DeckLink's timers, listeners and Steam subscriptions, measured inside Steam's interface on the test machine. At rest, ROMDeck keeps a job check every 20 s, one presence listener and one subscription to Steam launches; the open page adds the controller count every 10 s; in game, nothing more. After unloading, neither ROMDeck nor DeckLink leaves anything behind.
- Compiled interface: 694 KiB, with 2 Font Awesome icons out of the whole library (tree-shaking works) and 31 KiB of third-party notices.
- New tests: everything the plugin starts at load is stopped at unload; every listener added by the presence and the job tracking is removed.

## 0.10.0-alpha.246 — non-Latin titles (19 November 2026)
- Fix: to recognise an existing Steam shortcut, ROMDeck compared titles reduced to Latin letters and digits. A Japanese title kept only its digits: "ドラゴンクエスト3" could be linked to the shortcut "ファイナルファンタジー3". Letters of every script now count (half-width and full-width katakana compare equal); Latin accents are still ignored. Same fix for Discover's duplicate-title hints. Found by the GameDeck session, which had the same fault.
- "™", "®" and "©" are removed before Unicode normalisation: "Pokémon™" became "pokemontm" and no longer matched "Pokémon".

## 0.10.0-alpha.245 — full pass, lot 8: page parts own their state, RPC calls checked (19 November 2026)
- Fix: the GameSourceHub core list loaded for one console stayed on the next one (Mega Drive cores on the Super Nintendo page). Systems, the library game page and the Discover game page now keep what only they use (14 items), and what belongs to one console is cleared when another opens (audit R-17, second step).
- Every method called by the interface checks its arguments before it runs: identifiers and filters as bounded text, paths, bounded numbers and lists. Probed with hostile values, 51 of 109 methods let a raw technical error through ("OverflowError: Python int too large…", "'NoneType' object has no attribute 'strip'"). A malformed call, from another plugin for example, now gets "Invalid RPC parameter: rom_id".
- Checked on the test machine: the core fix, the readable refusal through Decky's real route, the controller non-regression journey (11 steps) unchanged.

## 0.10.0-alpha.244 — main page split, real emulator update and restore (19 November 2026)
- ROMDeck's main page is split (audit R-17): 2,652 lines brought down to 1,605, with Systems, the library game page, the Discover game page and the shared pieces in their own files. Nothing changes on screen; the controller journeys, the delay measurements and the visual pass were replayed on the test machine with the same results.
- Fix: the save copy made before an emulator update (alpha.229) copied nothing for 21 Flatpak emulators, RetroArch and Stella included, for lack of a known folder. RetroArch (saves and states, not its cores) and Stella have their folders; the other Flatpak emulators are copied from their configuration and data folders. Downloads also says when no save was found or the copy was skipped.
- Checked with the controller on the test machine: a real Stella update from Flathub (rolled back to the previous commit for the test), with its states copied before the update; a real restore of a save snapshot (33 files, current state copy kept, same content before and after).

## 0.10.0-alpha.243 — full pass, lot 6: saves with the controller, separate Downloads tab (19 November 2026)
- Journeys replayed with the controller only on the test machine: save folder linked, snapshot taken, restore preview (33 files checked) then cancel; emulator update check from Systems ("already up to date" for Stella; no update available on the test machine, an actual update remains to be replayed).
- The Downloads tab moved out of the main page (audit R-17) with its own data: its 2 s refresh now redraws only itself. The chosen view ("All", "To fix"…) is remembered from one visit to the next. Behaviour unchanged, checked with the controller.

## 0.10.0-alpha.242 — full pass, lot 5: BIOS, cancel/resume, uninstall, without neighbouring plugins (19 November 2026)
- New journeys replayed with the controller only on the test machine: Atari 5200 BIOS installed from Systems (preview, confirmation, file placed with the declared SHA-256); PlayStation game acquired with a BIOS choice, cancelled during the download then resumed where it stopped (41.9 % then 52.6 %), imported; uninstall preview then cancel; game launched through Steam with GameDeck and DeckLink unloaded.
- Fix: "Commodore Amiga 1200" disappeared from Discover's consoles as soon as a console was selected. The console list stays the same whatever console is chosen.
- Fix: after "Prepare uninstall", nothing held the focus any more. The focus now goes to "Cancel", never to the confirmation of a deletion.
- English interface: "candidat(s) documentaire(s)", "core(s) … compatible(s)", "Compilation" and "Sortie" were shown in French; a test now refuses any hard-coded French text outside the translations.
- DeckLink 0.6.22 checked after a real reboot of the test machine: presence published without opening the quick-access menu.

## 0.10.0-alpha.241 — full pass, lot 4: complete journeys with the controller (19 November 2026)
- Journeys replayed with the controller only on the test machine, from Discover to "Play": Atari 2600 console, game page, source choice, check, acquisition preparation, confirmation, job complete, console filter in the library, Steam shortcut, controller profile, launch through Steam ("3-D Genesis" under Stella). With GameSourceHub unreachable (timeout or refusal), Discover shows a clear message within 2 s and the library answers in under 0.3 s.
- Fix: after "Prepare the authorised acquisition", the focus landed on "Cancel this check", right under the new confirmation button; a second A press cancelled the check instead of confirming it. The focus now goes to the confirmation as soon as it appears.
- Fix: on a game page, "up" from "Back to results" put the focus on an invisible "Next" button of the hidden list, and "down" did not bring it back. Same fault in Systems, on "Edit the profile". The lists are no longer rendered at all behind a game page or a console.

## 0.10.0-alpha.240 — full pass, lot 3: foreign file names, queued remap, third-party notices (19 November 2026)
- A single file whose name is not UTF-8 (a Latin-1 or Shift-JIS name, common in ROM folders from elsewhere) made the whole scan fail: no game of the folder was imported. Such files and folders are now skipped and counted ("N skipped (non-UTF-8 name)"), and the rest of the folder is imported.
- A path too long (over 255 bytes for one name) chosen as a ROM, BIOS, save, install or download folder is refused with a clear message instead of a system error. Importing a settings file with a path too long is refused the same way.
- Controller remap requested in game: during the game, the process list is read every 3 s instead of every 0.75 s. A remap that cannot apply (shortcut removed, profile changed) is retried at doubling intervals, then given up after 6 tries; it stays shown with its error until "Cancel", and the panel no longer watches it every 2 s.
- "Play" shows "Launching…" as soon as it is pressed: the first launch, which creates the Steam shortcut, took nearly a second with only a greyed button to show for it.
- Third-party notices: `THIRD_PARTY_NOTICES.md` (`@decky/api` LGPL-2.1, `react-icons` MIT with the Font Awesome icons under CC BY 4.0), copied at the top of the compiled interface; `LICENSE` and these notices are now in the installable package.
- Measured on the test machine (1280×800): plugin ready in 32 to 41 ms, tab switch 8 to 52 ms, game page 19 to 25 ms, back 33 to 45 ms. Automated visual pass of the five tabs and a game page: no clipped text, no font under 12 px, nothing off screen outside scrolling rows.

## 0.10.0-alpha.239 — full pass, lot 2: the backend is never blocked, a leaner interface (19 November 2026)
- Requests that open a connection (Store, catalogue, system files, Flathub, artwork, plugin update) now have their own threads. Four slow GameSourceHub reads no longer leave the quick-access panel, the library or the presence on "Loading…" forever.
- The panel, the presence and the job tracking no longer wait on a busy backend: after 6 s, "ROMDeck is busy; trying again in a moment", then a new try.
- End of a burst of prerequisite jobs (a BIOS in several files) during a game: the game's preparation is computed once, after the last job and off the job's thread; nothing is announced any more once the plugin is unloaded.
- Downloads: an unchanged job list no longer redraws the whole page every 2 s, and the tab and the notifications share a single read of the jobs. The controller count follows the connections Steam announces instead of being read every 2 s.
- Two system-file import methods queried GameSourceHub without being recognised as network: found by a new test, fixed.

## 0.10.0-alpha.238 — imported PS Vita firmware, Amiga 1200 in Discover (19 November 2026)
- PS Vita firmware: the player copies into their BIOS folder the two update packages they downloaded from Sony's site, `PSVUPDAT.PUP` (system) and `PSP2UPDAT.PUP` (fonts). Systems › PlayStation Vita detects them (name in any case, plausible size, `SCEUF` header, no symbolic link followed) and offers "Install into Vita3K". ROMDeck then runs `Vita3K --firmware` for each missing package, without a shell and without opening Vita3K's interface, in a task followed in Downloads, then checks that the `os0`, `vs0` and `sa0` folders are filled. ROMDeck never downloads Sony's firmware itself.
- A PS Vita game's page now tells "firmware imported, not installed yet" (with the way to Systems) apart from "firmware missing".
- Discover offers "Commodore Amiga 1200" right after the Amiga: these are the AGA games of GameSourceHub's Amiga catalogue, read through its `flag=aga` filter. Pages, acquisition and installation go to the Amiga 1200 console; the platform check accepts GameSourceHub's Amiga games for this console, and for it only.
- Games on several disks named by letters ("(Disk A)" to "(Disk D)") also form a single game with its `.m3u` list, in order. Acquisition used to fail ("4 compatible files, no single choice"). Letters are read for floppy disks only, never for CDs.
- Checked on the test machine: the two packages copied into the BIOS folder are installed by ROMDeck in one task (`os0` 7 MB, `vs0` 106 MB, `sa0` 91 MB), vitaSnake's page warning goes away and the game reaches its menu through Steam. Discover shows "Commodore Amiga 1200" (128 games); "Air Bucks (AGA)" and "1869 (AGA)" (4 disks, A to D) are acquired, added to Steam and start under PUAE as an Amiga 1200 with all their disks. Limit: both games open on their disk's Workbench desktop and are started with the mouse; ROMDeck does not start the program for them.

## 0.10.0-alpha.237 — re-check of the 87 consoles, PS3 without a dialog, audit v3 (18 November 2026)
- Full pass through Steam on the test machine: one game per console, 87 consoles, with screenshots. No regression since the 16/11 pass; Atari 7800, Vectrex and Switch re-checked with the reference games (Asteroids, Armor Attack, Balatro).
- PS3: RPCS3 installed from Flathub asked at every start "Unofficial Build Warning… use this build anyway?", with "No" (quit) as the default button: impossible to get past with a controller. ROMDeck now starts it through `env -u FLATPAK_ID` inside its own sandbox, without a shell; the game starts directly.
- Presence for DeckLink: while a ROMDeck game runs, another application starting no longer announces "idle" (DeckLink forgot the running game). If another plugin cut ROMDeck's event listener (GD-DL-020), the end of a prerequisite task during a game is still announced, by the task notifier.
- The in-game panel receives the AppID Steam runs: it no longer walks `/proc` every 2 s, and the controller plan is kept for 5 s.
- The task list no longer occupies Decky's event loop; Steam artwork signatures stay in memory instead of being read again for every image.

## 0.10.0-alpha.236 — IPF disks under PUAE (18 November 2026)
- GameSourceHub 0.1.348 publishes `capsimg.so`, the library PUAE needs for IPF disks, as a member of an official archive (`rsn8887/capsimg` 1.2, SPS licence, non-commercial use). From Systems › Commodore Amiga › support files, ROMDeck downloads that archive, checks its size and SHA-256, extracts only the machine's Linux file, checks it again (size, SHA-256, ELF header), then places it in the BIOS folder, after a preview and confirmation, never overwriting a file already there.
- The page of an IPF game under PUAE without `capsimg` now says where to install it.
- Verified through Steam on the test machine: "Alien Breed 3D (Europe) (AGA)", which stayed on "insert disk", reaches its title screen under PUAE as an Amiga 1200.

## 0.10.0-alpha.235 — Amiga games from the Store: Kickstart per model, multi-disk games (18 November 2026)
- GameSourceHub 0.1.347 answers feedback to the catalogue: a single Kickstart is required, chosen by model (A500, A600 or A1200), and the one of the game's model is named from its title. ROMDeck preselects it ("the game's model"); the player can choose another one. Amiga acquisitions from the Store succeed again.
- A game shipped as several disks in one archive ("… (Disk 1).ipf", "… (Disk 2).ipf") installs whole into one folder, with a `<Title>.m3u` list that becomes the library entry. The disks do not show up as separate games, and uninstalling removes the whole folder. PUAE reads the list; Amiberry gets the first disk and all the others in its disk swapper.
- Under PUAE, an IPF game without the `capsimg` library is reported, without blocking, with the advice to choose Amiberry; request passed to GameSourceHub.
- Verified through Steam on the test machine: "Alien Breed 3D (Europe) (AGA)" acquired from the Store with the A1200 Kickstart, both disks installed, title screen under Amiberry as an Amiga 1200. Under PUAE the Kickstart is found but the game waits for its disk (IPF without `capsimg`).

## 0.10.0-alpha.234 — Amiga 600 and 1200 (18 November 2026)
- GameSourceHub puts every Amiga game under a single platform; its AGA versions carry the `aga` flag and "(AGA)" in their name. Amiberry now starts a game whose name carries "(AGA)" or "(A1200)" as an Amiga 1200, and "(A600)" as an Amiga 600, instead of the console's Amiga 500, then gives it that model's Kickstart when present. Same rule through a direct launch and through Steam.
- Reported to GameSourceHub: the acquisition preview of an Amiga game requires the A500 and A1200 Kickstarts and both CD32 ROMs at once, none of which is downloadable. Every Amiga acquisition from the Store is therefore refused until the player imports their own Kickstarts; ROMDeck does not bypass these requirements. GameSourceHub has no Amiga 600 or 1200 platform either, nor a filter by flag.
- Not verified in game: no A600/A1200 Kickstart on the test machine, and no acquirable Amiga game.

## 0.10.0-alpha.233 — PlayStation Vita with Vita3K (18 November 2026)
- Vita3K installs from Systems: it is not on Flathub, so ROMDeck downloads the official AppImage of a numbered, immutable build (`Vita3K-builds`, build 4377), checked by its size and SHA-256, then extracts it into `~/Applications/Vita3K.AppDir`, like Eden. Once extracted, the AppImage no longer updates itself.
- PS Vita games (`.vpk`) launch in full screen through Vita3K's plain frontend, without its full interface or its first-run wizard. At the first launch Vita3K installs the game; afterwards ROMDeck runs it directly by its title ID (read from the `.vpk`'s `param.sfo`) instead of reinstalling it every time. Another version of the same game is reinstalled. Same rule for a direct launch and through Steam.
- The page reports, without blocking, a missing PS Vita firmware or font package in Vita3K: homebrew starts without them, many commercial games do not.
- Installing portable emulators (Eden, Vita3K) is shared: same check, same atomic extraction, same backups.
- Verified through Steam on the test machine: Vita3K installed by ROMDeck, "vitaSnake" (free homebrew, GPL-3.0) installed at the first launch then run with `-r GRZB00002`, game menu in full screen. The PlayStation Vita becomes a verified console (87 of 96). The GameSourceHub catalogue does not offer any downloadable PS Vita version yet.

## 0.10.0-alpha.232 — six more emulators (18 November 2026)
- New emulators, offered after the existing ones for each console (the automatic choice does not change) and installable from Systems: **VICE** (C64, VIC-20, Commodore 16/Plus 4), **Amiberry** (Amiga 500, 600, 1200 and CD32), **SameBoy** (Game Boy, Game Boy Color), **bsnes** (Super Nintendo), **BlastEm** (Mega Drive) and **puNES** (NES). GameSourceHub knows all of them; the Flathub packages and their options were checked.
- VICE runs the program of the machine (`x64sc`, `xvic`, `xplus4`) in full screen without bars, and gives a VIC-20 cartridge the option of its address (`.20`, `.40`, `.60`, `.a0`, `.b0`). Amiberry starts without its interface, with the console's model and, when present, the player's Kickstart (`-r`, and `-K` for the CD32), through a direct launch as through Steam.
- An emulator chosen explicitly in Systems installs next to the one already detected; only the automatic choice keeps the emulator in place.
- SameBoy is not offered for a zipped game, which it cannot open; a profile forcing it is blocked before launch with "This emulator cannot read this file format".
- Vita3K is no longer offered for installation: it does not exist on Flathub. A Vita3K already installed is still detected.
- Verified through Steam on the test machine: C64, VIC-20 ("A.E.") and Plus/4 under VICE, CD32 ("Arabian Nights", Kickstart passed through Steam) under Amiberry, Game Boy under SameBoy, Super Nintendo under bsnes, Mega Drive ("Cave Story") under BlastEm, NES ("Nova the Squirrel") under puNES. The Commodore 16 / Plus 4 becomes a verified console (86 of 96).
- Not kept: DeSmuME and Snes9x as Flatpaks (window with menus, no full-screen option), simple64 (end of life, replaced by gopher64). Amiga 500 under Amiberry: without a Kickstart, its AROS ROM leaves a commercial IPF game on a grey screen; the Amiga keeps its "launchable but not verified" status.

## 0.10.0-alpha.231 — HTTPS on CachyOS and SteamOS, console names (18 November 2026)
- On CachyOS (test console), no HTTPS connection worked: catalogue, downloads, covers and the plugin update failed with "CERTIFICATE_VERIFY_FAILED". The OpenSSL shipped with Decky Loader looks for its certificates in `/usr/lib/ssl`, which exists on Ubuntu but not on CachyOS, SteamOS or other Arch-based systems. ROMDeck then uses the system's certificate store (`/etc/ssl/certs/ca-certificates.crt`, `/etc/ssl/cert.pem`…), still verifying the certificate and the host name. A test checks that no connection goes another way.
- Discover, at 1920×1080: the chips of the "Consoles" row were cut down to two letters ("3D", "N"…). They keep their width and the row scrolls.
- Console chips carry the name from ROMDeck's registry, not the catalogue's ("Entex Adventure Vision" instead of "Entext Adventure Vision").

## 0.10.0-alpha.230 — changelog in English (18 November 2026)
- `CHANGELOG.en.md`: English translation of the whole changelog, from the alpha.1 reconstruction to this version. The English README and documentation link to it; language switch at the top of both changelogs.

## 0.10.0-alpha.229 — documentation in English (18 November 2026)
- All published documentation exists in English: installation, supported consoles (generated like the French version), architecture, GameSourceHub, roadmap, validation, contributing, security and index. Language switch at the top of each page; a test checks that every French page has its English version. The changelog stays in French.

## 0.10.0-alpha.228 — guide and gallery in English (18 November 2026)
- `docs/USER-GUIDE.md`: user guide in English, with the interface's English labels; `docs/GALLERY.en.md`: gallery in English. The English README links to them; language switch at the top of the French and English pages.

## 0.10.0-alpha.227 — README in English (18 November 2026)
- `README.en.md`: full English version of the README, with its banner and its consoles table (generated and checked by the gate like the French version); language switch at the top of both pages.

## 0.10.0-alpha.226 — status badge (18 November 2026)
- README: the version badge ("invalid", the badge service does not read this repository's prereleases) becomes a "status: experimental alpha" badge linked to the releases page.

## 0.10.0-alpha.225 — new identity and a clearer repository (18 November 2026)
- New original logo (a cartridge with a d-pad and buttons, in the interface's colours), as an icon, a horizontal logo for dark and light backgrounds, and a banner; the old logo reused an existing game character.
- README rewritten: banner, badges (version kept up to date automatically), animation of controller navigation, highlights, table of working consoles by manufacturer (generated from the code and checked by the gate), screenshot grid, how-it-works diagram, four-step installation, buttons, FAQ.
- Full gallery (`docs/GALLERY.md`): eleven screenshots of the current version and the animation.
- `docs/CONSOLES.md` sorted by manufacturer, with a "Verified" column.
- Lighter repository root: `CONTRIBUTING.md` and `SECURITY.md` move to `docs/`, the Rollup configuration moves to `scripts/`.

## 0.10.0-alpha.224 — controller focus when Steam does not have browser focus (18 November 2026)
- Controller focus recovery: ROMDeck no longer relies on browser focus alone. On some machines (test console), no Steam window keeps it a few seconds after a mouse click, while the controller still drives Steam; ROMDeck then refused to put the selection back. It now asks Steam's navigation, and never takes over while a side menu is open.

## 0.10.0-alpha.223 — save backups before an emulator update, settings export (18 November 2026)
- Before updating an emulator, ROMDeck copies its saves into an archive (`save-snapshots/before-emulator-update/` in its data), never deleted automatically. The task shows the number of files copied (F-08).
- Settings › Export or import settings: a file with the folders, the options and each console's emulator profile. Import first shows what will be applied and what is refused on this machine (missing folder or executable), then asks for confirmation (F-12).

## 0.10.0-alpha.222 — covers without a catalogue, library-only mode (18 November 2026)
- "Libretro covers for games without a catalogue" option, off by default: a game without a catalogue entry shows the cover published by thumbnails.libretro.com based on its file name (No-Intro naming). The names of those games are then sent to that server; a missing cover leaves the drawn tile (G-04).
- "Library only" option: hides Discover; ROMDeck then only manages local games, while emulators and BIOS stay installable from Systems (F-11).
- The installable archive no longer contains the README screenshots.

## 0.10.0-alpha.221 — public repository, without GameSourceHub, DeckLink optional (18 November 2026)
- New README: "experimental project" warning, screenshots of the current version, features, how it works, what ROMDeck does not do, installation, controller buttons, independence from the other projects. Published documentation rewritten and reorganised: guide, installation, supported consoles (generated from the registry, 85 of 96 consoles verified), architecture, GameSourceHub, roadmap, validation.
- The source archive now only contains the product, its tests and its documentation: work notes, session logs and feedback between projects stay out of the release, and the archive check enforces it.
- With no catalogue configured, Discover explains what GameSourceHub is and offers "Use this catalogue" or "Continue without a catalogue" (G-01). Systems explains how to install a core from RetroArch when there is no catalogue (G-02). A test checks that startup, scan, library, requirements, local BIOS, controllers and the Steam shortcut work without a catalogue and without any network connection (G-03, G-05).
- Game page: without DeckLink installed, the group is called "Steam" and the multiplayer block disappears (I-01).
- Settings: the two-line jump bar no longer hides the section reached or the selected setting.
- Discover goes back to the last console every time the page is opened, not only when the plugin loads.

## 0.10.0-alpha.220 — presence for DeckLink, Steam integration and quick filters (18 November 2026)
- DeckLink: ROMDeck announces the state of its games itself with the `deck-presence:update` event. The announcement is sent at load, in answer to `deck-presence:request`, when Steam reports a ROMDeck game starting or stopping, and when a BIOS, emulator or core installation ends during a game. Nothing is sent on a timer. The content is what DeckLink already receives by RPC, without path or session; joinability is never "ready" in an event (E-01).
- Option: Steam collections "ROMDeck · <console>", off by default. Only shortcuts managed by ROMDeck are put in them; a game added by hand stays, and your own collections are never touched. Turning it off removes only these collections (R-14).
- Option: "ROMDeck" in the Steam button menu, under Library, off by default. If Steam has changed that menu, nothing is added (R-15).
- Library: quick filters without a keyboard, "Never played", "Added this week", "Multiplayer (2 players or more)" and a letter from A to Z (R-21).

## 0.10.0-alpha.219 — notifications, remembered Discover, library check (18 November 2026)
- Steam notifications when a task ends: "Ready to play: <game>" after an installation, and failures. They cover installations, imports, emulators, BIOS and checks, never the scan or catalogue refreshes. During a game they wait for the return to Steam. A launch stopped by ROMDeck (missing BIOS, modified profile…) is announced too (R-09, F-03).
- Discover reopens the last console and the last filters. With no console chosen, it offers "Last console" and the consoles that have installed games. A console removed from the catalogue is forgotten (R-07).
- Controllers dialog: a short first screen (players, controller type, mode, "Launch" first). Tests, calibration, buttons, reusable profile and identification are under "Advanced options" (R-12).
- Settings › Scan: "Check my library" recomputes the fingerprint of the games installed by ROMDeck and lists those that changed or disappeared. Nothing is modified or deleted (F-04).
- Ready storage: the RetroDECK folders (`retrodeck/roms`, `bios`, `saves`) and ES-DE (`ROMs`) are offered like EmuDeck's, internally and on the SD card (F-05).
- DeckLink, game page: "Check network readiness" replaces "Prepare an invitation". Invitations will come with verified rooms (R-20).

## 0.10.0-alpha.218 — game page and Settings with the controller (18 November 2026)
- Library game page: cover, title, console, last session and "Play" at the top. The rest is arranged in four collapsible groups: requirements, emulator and controllers, Steam and DeckLink, file and saves. Only the first is open; open groups are remembered. The file path moves to "File and source" (U-01, R-19).
- "Play" launches directly through Steam when the controllers dialog would change nothing: a ROMDeck profile already prepared and unchanged for the connected controllers, or an emulator without a ROMDeck profile with a single controller. Otherwise "Configure and play" stays the main button. "Resume" on Home goes all the way to the game in that case. The Quick Access panel always opens the page without launching anything (R-06).
- Controller: LB/RB switch tabs. LT/RT go to the next or previous page of the selected filter list, otherwise of the results. Y resets Discover's filters. A help line at the bottom of the screen recalls the buttons (R-10, U-02, U-03).
- Discover: "Check the Store" sits next to "Reset all", above the grid. Library: pagination shows "Page x / y" and the number of games (U-02, R-08).
- Settings › Folders: each ROM, BIOS or saves folder is a row, with its state and "Remove". "Add a folder" opens the Steam picker; typing a path is still possible. Each change is saved at once, and a refused folder is refused on the spot. The first BIOS folder, where ROMDeck installs, can be chosen (O-03).
- Yes/no settings are Steam toggles: keep downloads, unfinished downloads and old versions in the clean-up, "Only for my emulator" (O-02).
- Game saves: a single section for all emulators, with "Put everything in ~/Emulation/saves" (O-04).
- Advanced settings: catalogue refresh frequency, image cache size and the limit of the full fingerprint during the scan. The image cache now respects its size; the oldest images are removed beyond it (O-01).
- Store: when the domain of a direct link is not allowed, the preview offers "Allow the domain … published by GameSourceHub", then runs the checks again (O-05).
- Systems: "Save profile" sits just under the executable and arguments, and is only active after a change (U-09).
- "Remove from library" is a neutral button that says "no file deleted". "Prepare uninstall" says "deletes the game file · saves kept" (U-06).
- Secondary text enlarged to at least 14 px, for reading from a distance on a TV (R-11).

## 0.10.0-alpha.217 — controllers: Switch and Wii verified in game (18 November 2026)
- A game whose ROMDeck controller profile is prepared for Ryubing, PCSX2, Eden, melonDS or Azahar launches again after the first session. These emulators rewrite their configuration on exit, and the Steam launcher refused the next launch ("controller profile modified"). It now only checks the settings written by ROMDeck.
- Switch / Ryubing: the page reports when player 1 is on the keyboard, which is Ryubing's default setting. "Configure controllers" then binds the controller. It must be plugged in during preparation.
- Switch / Eden: the controller works. Eden received a controller identifier that could not match, and button numbers it does not read. An Eden profile prepared with a previous version is marked to be redone.
- Verified on the test machine, through Steam: Balatro under Ryubing and under Eden (game started, tutorial), and a Wii disc game under Dolphin with the per-game profile (title screen passed, Wiimote pointer on the right stick).

## 0.10.0-alpha.216 — audit: controller, Steam and coexistence (18 November 2026)
- A button disabled during an action stays the same button and keeps controller focus. It used to be replaced by text, and focus had to be recovered afterwards (R-01, GD-).
- In-game panel: if the last launch through Steam was stopped by ROMDeck (missing BIOS, modified controller profile, emulator already open…), the reason is shown, with "Open the page". In Game Mode, desktop notifications are not shown (R-05).
- The in-game panel polls ROMDeck every 2 s during a game, and every 10 s otherwise (R-18).
- Steam: besides the cover, ROMDeck sets the hero, the logo and the wide capsule when GameSourceHub provides them (R-13). An image already set by another plugin (SteamGridDB…) or by you is kept, never overwritten (C-03).
- Coexistence: ROMDeck no longer takes focus back when another plugin has a window open or a control active (C-02). It no longer writes into Steam's shared scroll container (C-04). The plugin moves to `api_version` 2, with pinned Decky dependencies, and reports Steam components that cannot be found after a Steam update (C-06).
- Text: the last hard-coded French labels (Player, Controller, Choose…, available) follow Steam's language. The gate check now catches them (R-04).
- "Check local BIOS" shows a list (present / missing) instead of raw JSON (U-04). "Check SHA-256" on a game larger than 256 MiB becomes a task, with progress and cancellation (U-05).
- GameSourceHub page: screenshots are behind "Show screenshots (n)", and their images only load when opened (U-07). Downloads: "Cancel…" asks for confirmation and recalls that resuming stays possible (U-08).
- Interface translation: nodes added at the same time are no longer walked several times (P-07).

## 0.10.0-alpha.215 — audit: backend performance and robustness (18 November 2026)
- A BIOS installation, a BIOS import or a RetroArch core no longer waits behind two long downloads: these short tasks have their own queue (R-16).
- In-game panel: the process list is read once per refresh, instead of up to twelve times with a full availability computation for each recent game (P-02).
- Opening a page no longer computes the same game's availability three times in parallel: simultaneous requests share a single computation (P-03).
- Library: a file seen present is checked again only once a minute, instead of waking an external disk on every page (P-04).
- Library search about 7 times faster on a large collection (20,000 games: 160 ms → 21 ms). Multi-disc detection now only applies to the files concerned (P-05).
- "Find the file" and reattaching a moved game work for disc images too large for a full fingerprint (CD, DVD). They are recognised by their size, their beginning and their end, and the page says so. Database at version 21, backed up before migration (B-02).
- Store update: the installed game is no longer read twice in full before the download. Its recorded fingerprint is reused as long as the file has not changed (B-05).
- Detection of installed emulators is reused for 5 s if their folders have not changed, and redone as soon as an emulator is installed or updated (B-10).
- Settings › Disk space: new "ROMDeck backups" section. It measures old copies of the database and old versions of updated games. Database copies beyond the three most recent can be deleted. Old game versions only if you include them, and never during an unfinished update. Everything happens after confirmation. Game saves and emulator settings are only counted (B-11).
- Plugin startup no longer reads the header of every Atari 800 disk. That preparation happens in the background for Steam shortcuts, and at launch from ROMDeck (B-12).
- Library scan: an animated bar and the number of files replace a percentage that meant nothing (B-15).
- The old direct download path `download_release` is no longer exposed to the interface, and refuses a version without SHA-256 (B-16).

## 0.10.0-alpha.214 — audit fixes, continued (18 November 2026)
- A ROMDeck display error no longer takes down the page or the Quick Access menu shared with other plugins. A message is shown, with "Retry" (C-01).
- Downloads: the tab counts up to 100 tasks, no longer at most 30 (B-07).
- The progress of a download or installation is no longer written to the database for every 1–2 MiB block, but at most four times per second (B-08).
- The loop that applies controller remaps requested in game no longer wakes up constantly with no pending request (B-09).
- An imported BIOS is read once for its fingerprints, no longer up to three times (B-06).
- The Switch firmware extraction bar goes all the way (B-13).
- "Update already applied" no longer hides another real problem, such as an offline installation folder (B-14).
- Verified on the test machine: page and Library shown; Downloads "All (100)".

## 0.10.0-alpha.213 — GameSourceHub 0.1.345 (18 November 2026)
- GameSourceHub 0.1.345 adds the artefact's source (`source`) to the hoster resolution request. ROMDeck alpha.211-212 refused this contract, and Switch games through Pixeldrain could no longer be acquired. ROMDeck accepts this field if it equals the artefact's source, and passes it on unchanged.
- Share pages that the resolver marks `fallback_page` / `downloadable: false` are no longer taken as a target.
- Verified on the test machine: the acquisition preview of Balatro (Pixeldrain) is ready again.

## 0.10.0-alpha.212 — fixes from the 17 November audit (18 November 2026)
- Robustness, controller and coexistence fixes:
  - two simultaneous requests for the same cover no longer get in each other's way (R-02, GD-);
  - calls that read the disk, the database or the network no longer block the rest of ROMDeck while they run (R-03);
  - a `metadata.json`, `.exe` or `.conf` placed outside a console folder no longer shows up as a game (B-01);
  - changing the saves folder removes the Flatpak emulator's access to the old folder (B-03);
  - a missing `readelf` is reported before a RetroArch core is downloaded, no longer after (B-04);
  - an action on a page no longer reloads the page twice, nor the Store filters (P-01).
- Verified on the test machine: the Library loads (24 games); the Switch Store gives 1,336 games, or 440 with "Downloadable by ROMDeck".

## 0.10.0-alpha.211 — Switch games from the Store (17 November 2026)
- GameSourceHub 0.1.342-0.1.344 (answer to feedback to the catalogue): ROMDeck now downloads games whose link is a hoster page that GameSourceHub resolves itself (Pixeldrain, GoFile, MultiUp, MediaFire, Rootz). The resolution contract is followed exactly, and the resulting file is validated as before. A link that needs an account, a cookie or a human step stays refused.
- Store: "Downloadable by ROMDeck" only shows games with at least one direct or resolved link (440 Switch games, against 1,336 that sometimes only have pages).
- A Switch firmware already installed by ROMDeck is recognised again, and can be chosen without a new download. Its integrity check failed on its 238 files.
- Game titles and Steam shortcut names no longer include the uploader tags of Switch files (`[0100…]`, `[v0]`, `(site.com)`).
- Verified on the test machine: Balatro (Switch, 83 MiB on Pixeldrain) is downloaded, imported, then launched from its Steam shortcut under Ryubing, up to the title screen.

## 0.10.0-alpha.210 — DS, 3DS and N64 controller (17 November 2026)
- "Input" pass over the standalone emulators, games launched through Steam on the test machine. Mesen, mGBA, Stella, Flycast, Ryubing, openMSX and MAME react to the controller. gopher64 (N64), melonDS (DS) and Azahar (3DS) did not: by default their configuration binds no controller, or only the keyboard.
- New controller profiles for melonDS and Azahar ("Configure controllers" on the game page). ROMDeck binds the Steam controller in their configuration, Nintendo buttons by position, after a restorable backup. Only its own keys are checked and restored, because these emulators rewrite their file on exit.
- The game page and the Steam shortcut also report "controller to configure" for gopher64, melonDS and Azahar.
- Verified on the test machine:
  - the three test benches react to A once the profile is prepared;
  - after rollback, the original configurations are back.

## 0.10.0-alpha.209 — the controller responds in Dolphin (17 November 2026)
- 3-minute sessions launched through Steam on the test machine. Picture and sound hold on RetroArch, DuckStation, xemu, gopher64, Dolphin and PCSX2. The controller responds on the first three, not in Dolphin or PCSX2:
  - their original configuration binds player 1 to the keyboard (Dolphin) or to nothing (PCSX2);
  - the game page and the Steam shortcut now report it ("controller to configure");
  - the advice given says what "Configure controllers" does for each emulator.
- Dolphin: ROMDeck's controller profile never had any effect.
  - Dolphin ignores controller bindings passed on the command line. It only reads them from its configuration or from a profile named by the game's settings.
  - Dolphin 2509 and later (SDL3) also name the Steam controller "Xbox 360 Controller" instead of "X360 Controller".
  - ROMDeck now writes one Dolphin profile per player, with the controller name of the installed version. It names it in the settings of that game only (`GameSettings/<ID>.ini`, `[Controls]` section); the file is backed up if it existed, and the global configuration is not modified.
  - The identifier is read from the image: ISO, RVZ, WIA, GCZ, CISO, WBFS, or the first disc of an `.m3u`.
  - Rollback puts the game's settings back as before.
  - If Dolphin moves from SDL2 to SDL3, ROMDeck fixes the name in its profiles.
  - An old profile stays flagged until it is redone.
- Verified on the test machine (Dolphin 2609b):
  - 18 Wheeler goes from "Press the A Button to create a new file" to the title screen;
  - 7 Sins (PCSX2, ROMDeck profile) gets to the tutorial;
  - both profiles were then removed, and the original configuration is intact.

## 0.10.0-alpha.208 — covers added after installation (17 November 2026)
- A game installed before GameSourceHub had its cover never got one on Steam: the entry kept by ROMDeck was only updated by opening the game's Store page. When the Library opens, ROMDeck now checks these games again, at most 4 each time and each at most every 12 hours. It immediately sets the covers found on their Steam shortcut, wherever the game is in the list.
- Verified on the test machine: GameSourceHub 0.1.339 gives a cover to "AcroJet" (PC-98, feedback to the catalogue). On opening the Library, the cover arrives on its Steam shortcut.

## 0.10.0-alpha.207 — in-place Xbox conversion (17 November 2026)
- Converting a Redump Xbox game to XISO (at import and with "Convert for xemu"): on ext4 and XFS, ROMDeck removes the video partition at the start of the file in place (`fallocate`, `FALLOC_FL_COLLAPSE_RANGE`). It no longer writes a second 7.4 GB copy, and the operation takes an instant. The result is validated as before (XDVDFS signature, exact size).
- Elsewhere (btrfs, overlay…), or if the file is shared with a kept download, ROMDeck keeps the verified copy. The preview's space estimate takes it into account.
- Verified on the test machine's ext4 with a synthetic Redump image: collapse in 0.015 s, valid XISO of the expected size, game data at the right position. No new full Xbox download for this test: the content produced is the same as with the copy, already verified in game (alpha.192 and 198).

## 0.10.0-alpha.206 — space really freed (17 November 2026)
- Since import by link (alpha.204-205), a kept download and the installed game can share the same files. Download clean-up now only announces and counts the space really freed. It shows separately the part still used by installed games.
- The uninstall preview likewise distinguishes the size removed from the library and the space freed.

## 0.10.0-alpha.205 — multi-file games attached without a copy (17 November 2026)
- CUE/BIN games downloaded by ROMDeck (PS1, PC Engine CD, PC-FX…) are also attached to the library by links when it is on the same disk, like single files since alpha.204. Publishing the game's folder stays atomic.
- Verified on the test machine, with downloads kept temporarily:
  - "1 on 1 (Japan)" (PS1, 7z from a catalogue site): the library's `.bin` and `.cue` share their inode with the extracted files;
  - "Alshark" (Sega CD, CHD): same for a single file.
  - After clean-up, the games stay installed.

## 0.10.0-alpha.204 — disk space at installation (17 November 2026)
- A game downloaded by ROMDeck is no longer copied into the library when it is on the same disk as the downloads: it is attached by a link, after its SHA-256 is checked as before. For an Xbox game this avoids a 7.4 GB copy and the time it takes. Imported personal files are still copied.
- The acquisition preview computes, from the sizes announced by GameSourceHub's inspection, the space needed at the busiest moment: extracted content, the XISO of a Redump Xbox game, and the final copy if the library is on another disk. It blocks before the download if that space is missing, and shows it otherwise ("Space needed: about 14.2 GiB…" for Agent Under Fire).
- Verified on the test machine: downloads kept temporarily, "Galaxy Invaders" (Gamate) installed; the library file and the extracted file share the same inode (two links). After clean-up, the game stays installed.
- GameSourceHub 0.1.337: nothing new for ROMDeck (PS Vita, feedback to the catalogue and feedback to the catalogue unchanged).

## 0.10.0-alpha.203 — security review of the 17 November additions (17 November 2026)
- Save folders (emulators and RetroArch): the characters `;`, `:`, `=` and `"` are refused. The path is used as a Flatpak permission, where `;` separates entries and `:` gives an access mode: a folder named `/x;/` would have opened the whole file system to the emulator.
- A save folder chosen inside the old one is refused: the copy would have descended into what it was writing. Folders inside a Flatpak were already refused.
- Default folders: they are validated before any folder is created (EmuDeck's come from a file the player can modify).
- Reviewed with no defect: download clean-up and deletion after installation (task folders only, links refused, `rmtree` without following links), Xbox conversion, Studio II assembly, xemu's writable data, Steam launcher.

## 0.10.0-alpha.202 — default folders without loss (17 November 2026)
- "Use the default folders" no longer replaces the folder lists (ROMs, BIOS, saves): the default folders go first, and those already configured stay after them. Their games, BIOS and saves are therefore still scanned and found. Installed games are never moved.
- Verified on the test machine: keyboard input in an arguments row only modifies that row.

## 0.10.0-alpha.201 — multi-line fields (17 November 2026)
- Fixed: "one per line" fields were single-line fields. Emulator arguments, ROM folders, BIOS folders, save roots and allowed domains lost their line breaks at the first change, and their values got stuck together (for example `runorg.mamedev.MAMEsupracan-rompath…`). Each value now has its own field, with "Clear" and "Add a line", usable with the controller. Saving is unchanged.
- Checks of the evening, with no code change:
  - Flycast writes the VMU of a never-launched game into the chosen folder;
  - Dolphin's writes in the old NAND come from its crash recovery, run before its configuration is read;
  - the new Settings can be browsed with the controller without losing the selection;
  - an old `.part` from a catalogue site resumes on the test machine;
  - feedback to the catalogue sent (PC-98 covers).

## 0.10.0-alpha.200 — configurable saves: Dolphin and Flycast (17 November 2026)
- Dolphin: GameCube memory cards (GCI folders per region and `.raw` files) and Wii memory (NAND, which holds Wii saves and installed channels) move to `<folder>/dolphin-emu`. Keys `GCIFolderAPath`/`BPath`, `MemcardAPath`/`BPath` and `NANDRootPath`, from Dolphin's source. Dolphin's save states have no setting and stay where they are.
- Flycast: VMU and save states in `<folder>/flycast/{saves,states}` (`Dreamcast.VMUPath`, `Dreamcast.SavestatePath`). System memory (`dc_nvmem.bin`) and NAOMI data stay in Flycast's folder.
- Same guarantees as in alpha.199: copy of the configuration, copy of the files without overwriting, nothing deleted, Flatpak permission added then removed when reverting, emulator must be closed.
- Settings: each configurable emulator shows all its folders. The others say why they are not, from their source: PPSSPP fixes its memory card in `~/.config/ppsspp` on Linux; RPCS3, Cemu and Azahar store saves with the installed games; Ryujinx has no setting; xemu saves into its virtual hard disk.
- Verified on the test machine: Dolphin configured (16 files copied), GameCube game launched through Steam, NAND written in the new place. Flycast configured (4 VMUs copied), game launched; no VMU write during the test (homebrew).

## 0.10.0-alpha.199 — configurable saves per emulator; resuming old downloads (17 November 2026)
- Settings › Folders: for DuckStation (PS1) and PCSX2 (PS2), "Use <saves folder>/<emulator>" puts memory cards and save states in `…/saves` and `…/states` (EmuDeck layout). "Go back to the emulator's folders" restores its own folders.
- ROMDeck only changes these two folders in the emulator's configuration, after keeping a copy of it. It copies existing files without overwriting or deleting anything, and refuses if the emulator is open (it rewrites its configuration on exit).
- For a Flatpak emulator, ROMDeck gives it access to the chosen folder (user Flatpak permission, like EmuDeck), then removes it when reverting. Without it, PCSX2 could not open its memory cards. The setting also applies when the emulator is opened outside ROMDeck.
- Verified on the test machine: PCSX2 set to `~/Emulation/saves/pcsx2`, "7 Sins" launched through Steam, memory cards opened from the new folder. DuckStation set likewise.
- The other emulators stay shown with their own folders (their configuration does not name saves with a simple key).
- Downloads interrupted before alpha.197 (with no recorded size): they resume too, on the 64 KiB overlap check alone.

## 0.10.0-alpha.198 — converting already installed Xbox games; full re-check (17 November 2026)
- Page of an Xbox game installed in full Redump format: new "Convert for xemu" button. After a preview (size before and after, free space), ROMDeck writes the game partition next to the file, validates it, then replaces the file in one go and updates its fingerprint. The path does not change, and Steam shortcuts stay valid. Verified: "Agent Under Fire" (USA) converted (7.8 GB → 7.4 GB), launched from its Steam shortcut up to the title screen.
- Re-check through Steam of the 76 supported consoles after alpha.191 to 197: no regression.

## 0.10.0-alpha.197 — resuming downloads without a validator (17 November 2026)
- A download interrupted or cancelled on a host that sends neither ETag nor SHA-256 (a catalogue site behind Cloudflare) now restarts from where it stopped, instead of starting again from zero.
- Resume safety: the total size is recorded at the first download, and the 64 KiB before the break are requested again from the server. They must be identical to those already received and the size must be the same; otherwise the partial file is discarded and the download starts from the beginning. Archives keep their CRC check at extraction.
- Verified on the test machine: "007 Racing (USA)" (257 MiB, from that same site) cancelled at 92 MiB, then resumed: progress continues from 92 MiB, the archive extracts without error and the game is installed.

## 0.10.0-alpha.196 — where the other emulators' saves are (17 November 2026)
- Settings › Folders: under RetroArch saves, list of the folders where installed standalone emulators keep their saves (DuckStation, PCSX2, Dolphin, PPSSPP, RPCS3, Ryujinx, Cemu, Azahar, Flycast, xemu, MAME), with their number of files and size. Only folders present on disk are listed; ROMDeck does not move them.

## 0.10.0-alpha.195 — location of RetroArch saves (17 November 2026)
- Settings › Folders › RetroArch saves: shows where RetroArch saves today (read from its `retroarch.cfg`), and lets you choose a folder, by default the saves folder (`~/Emulation/saves`). Games launched by ROMDeck, directly or from Steam, then save in `<folder>/retroarch/saves` and `…/states`, as with EmuDeck.
- When changing folders, existing saves and states are copied there: nothing is overwritten, nothing is deleted, the old location keeps its files. The player's `retroarch.cfg` is not modified (ROMDeck overlay), and RetroArch opened outside ROMDeck keeps its own setting. Clearing the field goes back to RetroArch's setting.
- Verified on the test machine: 33 files copied to `~/Emulation/saves/retroarch`. After "Neo Turf Masters" launched through Steam, its FBNeo save is updated in the new folder, the old copy staying intact.

## 0.10.0-alpha.194 — only the game remains after installation; default folders (17 November 2026)
- After a successful installation (game, update, BIOS or firmware), ROMDeck deletes that task's download folder: archive, extracted files, lock. Only what the game uses remains. After a failure or a cancellation, the files are kept for resuming. Setting "Keep downloads after installation", off by default.
- Default folders: at startup, settings that are still empty take EmuDeck's if it is installed, otherwise `~/Emulation/roms`, `~/Emulation/bios` and `~/Emulation/saves` (created if needed). Folders already configured never change. Settings › Folders shows these default folders, with "Use the default folders".
- New setting: temporary downloads folder (for example on the SD card). Empty, it is ROMDeck's data folder. The disk space clean-up examines both.

## 0.10.0-alpha.193 — download clean-up (17 November 2026)
- Settings › Disk space: ROMDeck measures the downloads it keeps after import (archives, extracted files, resumes), then deletes them on confirmation. By default only downloads already imported are offered; unfinished ones (whose resume would restart from zero) must be included explicitly.
- Never touched: downloads in progress (active task or locked file), a folder that would contain a library game or a placed BIOS, and anything outside ROMDeck's download folders. The library, BIOS and saves stay intact: import always copies the game.
- Clean-up only acts if the folders have not changed since the preview. On test machine: 116 folders, 44.2 GiB freed, library intact.

## 0.10.0-alpha.192 — Xbox with xemu (17 November 2026)
- Xbox: GameSourceHub 0.1.334 publishes the MCPX ROM, the flash ROM (`Complex_4627.bin`) and the `xbox_hdd.qcow2` disk image. The disk is a file xemu modifies (saves, settings). ROMDeck copies it into the xemu Flatpak's data folder, and only checks it at installation. A disk already present is kept as it is, never replaced.
- Every Xbox launch, direct or from Steam, uses an xemu configuration specific to ROMDeck (`romdeck-xemu.toml` in xemu's data) that names these three files. The player's `xemu.toml` is not modified.
- Fixed: the xemu configuration generated by ROMDeck (controller profile) wrote `[files]` and `[window]`, which xemu 0.8 ignores. It now uses `[sys.files]`, `[display.window]` and `[display.ui]`.
- Fixed: the Steam launcher slipped the added arguments (overlay, controller profile) between `-dvd_path` and the game's path.
- Preparing an Xbox game requires one file per role (MCPX, flash ROM under either name, disk) and also looks for the disk in xemu's data.
- Xbox games: GameSourceHub publishes full Redump dumps (video partition first), on which xemu stays on a black screen. At import, after the fingerprint check, ROMDeck keeps only the game partition (XISO format, which xemu reads). The copy is done by the kernel, can be cancelled, and is preceded by a free space check; the result is validated before installation. A game already installed in Redump format is reported when the launch is prepared.

## 0.10.0-alpha.191 — Super A'Can, Studio II, Amiga CD32, Neo Geo CD (17 November 2026)
- Two new consoles with MAME, whose BIOS GameSourceHub 0.1.332 now publishes: Funtech Super A'Can (`supracan.zip` and the `umc6650.zip` device set, both required before launch) and RCA Studio II.
- Studio II: GameSourceHub publishes a single dump (`boot0.rom`) to be split. ROMDeck checks it by SHA-256, splits it into its four ROMs, checks each by SHA-1, then places the `studio2/` folder in one go. On error, nothing is written. An existing folder is never overwritten, and a ROM modified afterwards is reported. An unknown assembly form is refused, so the raw dump is never installed instead.
- Amiga CD32 playable with no ROMDeck change: GameSourceHub 0.1.332 publishes both kickstarts. "Arabian Nights" verified through Steam with PUAE.
- Neo Geo CD playable: GameSourceHub 0.1.333 makes the BIOS acquirable, and ROMDeck now launches the disc through FBNeo's `neocd` subsystem (`--subsystem neocd`). Without it, the core answered "Romset is unknown". "Neo Turf Masters" verified through Steam up to the game menu, with the controller.
- Verified through Steam on the test machine: "Sango Fighter" (Super A'Can, intro) and "TV Arcade I - Space War" (Studio II, started in MAME). The Studio II is controlled with two keypads that MAME binds to the keyboard only (keys Q/W/E/A/S/D/Z/X/C and left Alt); a controller binding remains to be done.

## 0.10.0-alpha.190 — download from a silent host (17 November 2026)
- A download shows "Connecting to <host> · <file>" from its start. A host that does not answer no longer leaves the previous step on screen: the PS1 night failures of 16/11 showed "Setting up the launch profile" while it was the game that was not downloading from its catalogue site (cause established in the test notes, which alpha.186's automatic resume covers; a first draft wrongly blamed the BIOS).

## 0.10.0-alpha.189 — Game Master, Adventure Vision, PV-2000 (17 November 2026)
- Three new consoles with MAME, whose machine sets GameSourceHub 0.1.330 now publishes: Hartung Game Master, Entex Adventure Vision and Casio PV-2000. Each one is verified through Steam.

## 0.10.0-alpha.188 — Super Cassette Vision (17 November 2026)
- The Epoch Super Cassette Vision console is back: GameSourceHub 0.1.329 publishes the full MAME set. "Astro Wars II" is verified through Steam.

## 0.10.0-alpha.187 — complete CUE/BIN uninstall, CoCo (17 November 2026)
- Uninstalling a CUE/BIN disc now removes its whole folder (`.bin` tracks included), no longer just the `.cue`. The preview announces the real size.
- Steam: the notification at launch also covers an emulator never configured (DuckStation, Cemu wizard), besides a missing BIOS.
- New Tandy Color Computer console (cartridges, MAME `coco3`), verified through Steam. Pass over the remaining consoles of the catalogue; feedback to the catalogue and 73.

## 0.10.0-alpha.186 — improvements, MAME consoles, PS1 multi-disc (17 November 2026)
- Downloads: a passing break resumes the `.part` file on its own (three attempts, "Connection interrupted · resume n/3"). The preview reports a host known to be slow (GameSourceHub 0.1.326) and says why an archive could not be inspected (0.1.328).
- Library: removal of a missing or uninstalled entry, without touching any file; pinned source chosen from the list of the game's real sources; multi-disc game shown only once, with its discs and an uninstall of the whole set.
- Home: "Recently added" row, and the cards carry the console's name.
- Multi-disc: CUE/BIN archives, installed in one folder per disc, now have their `.m3u` (caught up when the page is opened for games already installed). Verified with Ace Combat 3 (PS1, 2 discs) in DuckStation.
- Steam: a game blocked by a missing BIOS is announced by a notification instead of an emulator closing without showing anything.
- New MAME consoles: Gamate, CreatiVision, Game.com and Astrocade, with their machine set published by GameSourceHub and added to the `-rompath`. Verified through Steam. Super Cassette Vision left out (incomplete set).
- Saturn playable again with the BIOS now published by GameSourceHub. Re-check of the 67 consoles with no regression, details of the improvements in the test notes. Remaining French texts translated.

## 0.10.0-alpha.185 — multi-disc games (17 November 2026)
- Store page: a game published on several discs shows as "Game on N discs". "Prepare the N discs" checks each disc (`.chd` file preferred, the same BIOS for all), then a single consent installs them all; each disc stays a verified acquisition.
- After installation, ROMDeck creates the disc list `<Title>.m3u` (PS1, Sega CD, Saturn, PC Engine CD, PC-FX) and adds it to the library. Disc entries show "(Disc N)". Uninstalling a disc updates the list.
- Verified on the test machine: two 3DO discs installed at once, list read by Beetle PCE Fast. The 3DO core does not read `.m3u` files: each disc is launched separately.

## 0.10.0-alpha.184 — FDS, PC Engine CD and Satellaview playable (17 November 2026)
- With GameSourceHub 0.1.324, the BIOS of these consoles installs with the game. Verified through Steam: PC Engine CD (System Card 3.00), Satellaview (BS-X), FDS (Adian no Tsue).
- FDS with Mesen: the BIOS is copied into Mesen's Firmware folder if missing there (never replaced), and Mesen inserts on its own the disk side the game asks for, which a controller could not change.

## 0.10.0-alpha.183 — standalone MAME: Arcadia 2001 and PV-1000 (17 November 2026)
- MAME (Flatpak) now handles consoles besides arcade: each console names its MAME machine and its cartridge slot.
- New consoles **Emerson Arcadia 2001** (49 games in the Store) and **Casio PV-1000** (13), installed and launched through Steam in full screen (3D Bowling, Amidar).
- Game & Watch and the MAME BIOS machines (Apple II, Coco, Dragon, Gamate, SCV, Astrocade…) are waiting for their files from GameSourceHub.

## 0.10.0-alpha.182 — EmuDeck consoles: MSX, MSX2, Atomiswave, recognised folders (17 November 2026)
- New MSX and MSX2 consoles with openMSX (Flatpak), installed from the Store. The free C-BIOS starts cartridges without a system ROM. openMSX opens in full screen without its configuration window, in a folder specific to ROMDeck: the player's `~/.openMSX` is not touched. Verified: Antarctic Adventure (MSX), Aleste (MSX2).
- New Atomiswave console with Flycast and its BIOS `awbios.zip`; the player's ZIP romsets are recognised. The Store's archives (raw dumps) are refused at the preview and reported to GameSourceHub.
- Scan: EmuDeck's 29 folder variants (`megadrive`, `sfc`, `tg16`, `famicom`, `cps2`, `n3ds`…) are attached to their console.
- Preview: a 7z archive with no recognised member, for a console using ZIP romsets, is refused before the download instead of failing after.
- Review of the EmuDeck consoles in ROMDeck: the test notes.

## 0.10.0-alpha.181 — wider GameSourceHub catalogue (16 November 2026)
- Store: GameCube, Master System and Game Gear showed no game when the console was requested by its ROMDeck identifier (`gc`, `sms`, `gg`), which GameSourceHub 0.1.323 no longer accepts. Requests now always carry the GameSourceHub identifier (1,433, 537 and 1,131 games).
- Acquisition preview: if GameSourceHub requires no BIOS but launching through ROMDeck needs one that is missing, a warning says so before the download (Satellaview without `BS-X.bin`).
- Verified on the test machine: performance on 94,925 games, all requests under 0.6 s once cached. feedback to the catalogue (BS-X, PC Engine CD, Wii U test discs).

## 0.10.0-alpha.180 — reliable in-game remapping, verified pinned source (16 November 2026)
- Quick Access menu: the ROMDeck panel recognises the game launched from Steam. In-game controller remapping was out of reach, because the panel did not see the running game.
- Page: the pinned source only accepts a GameSourceHub identifier (`source:…`), an empty value or the current value. A typo silently blocked updates.
- Verified on the test machine:
  - installing Supermodel from Flathub;
  - `vice_xplus4` core from GameSourceHub and automatic configuration of the C16;
  - remap queued during the game then applied on exit;
  - diagnostic of a game without private data.
- FDS: missing BIOS contract for Mesen, reported to GameSourceHub.

## 0.10.0-alpha.179 — up-to-date "Resume", Steam covers caught up (16 November 2026)
- Home: games launched from the Steam library show up in "Resume". The launcher, which reads the database without writing to it, leaves an event file that ROMDeck takes in (date and number of launches).
- Steam shortcuts: a cover published after the shortcut was created is applied when the library opens, at most 4 per visit, for shortcuts managed by ROMDeck only (Nova the Squirrel lacked one).
- Verified on the test machine:
  - two simultaneous downloads, one cancelled without disturbing the other;
  - library filters and search;
  - page tools.
- Multi-disc PS1 games and ECM archives are reported to GameSourceHub.

## 0.10.0-alpha.178 — updates already applied, up-to-date launch state (16 November 2026)
- Store updates: an update already installed says so clearly ("Update already applied: the installed version 1.0.6a…") instead of two technical gaps in version and fingerprint.
- The warning about separate updates and DLC is translated and describes the current behaviour; the anti-French test also covers long texts.
- Steam launcher: after a version requirement is removed, the next launch puts the launch state back to "ready" instead of leaving "blocked".
- Verified on the test machine:
  - BIOS import refused on fingerprint;
  - version requirement blocking the Steam launch, then removed;
  - DeckLink activity during and after a game;
  - Store filters, sorting and pagination.
- Reported, not changed: GameSourceHub publishes manufacturers' BIOS as redistributable (decision awaited).

## 0.10.0-alpha.177 — Sufami Turbo playable (16 November 2026)
- Sufami Turbo: a cartridge in SNES format (`.smc`, `.sfc`) launches with Snes9x without `STBIOS.bin`, as GameSourceHub announces. ROMDeck allowed its download but blocked its launch. A raw `.st` cartridge keeps the BIOS requirement. Verified on the test machine: "Gekisou Sentai Car Rangers" acquired, Steam shortcut, title screen.

## 0.10.0-alpha.176 — update through Decky Loader, uninstallable import, offline mode (16 November 2026)
- Plugin update: it failed on every normal Decky installation ("Permission denied", the plugins folder belongs to Decky Loader, which runs as root). The update is now handed to Decky Loader's installer, with the official archive and its published SHA-256. Decky checks the archive, asks for confirmation, installs and reloads ROMDeck. Verified on the test machine: 174 → 175 in 8 s, library intact. A version already installed is no longer offered.
- Settings: section shortcuts work in English ("Updates" did nothing); "Storage", "Folders", "Analysis" and "available" are translated.
- Local import: the copy ROMDeck creates in its installation folder can be uninstalled by ROMDeck, and the source stays intact. A ROM left in place stays the player's.
- Library: a game whose file has disappeared, or whose folder was removed from the settings, shows as "missing" instead of staying "present".
- Discover, GameSourceHub unavailable: a console missing from the offline cache explains it, instead of showing "No game for these filters".
- Controllers: RetroArch's capacity follows the console and its official adapters (Mega Drive 8, SNES 5, NES 4, handhelds 1…), instead of 16 everywhere.
- Verified on the test machine: core chosen per game (Genesis Plus GX ↔ PicoDrive), two players in reversed order then rollback, import and refusal of the duplicate.

## 0.10.0-alpha.175 — Mesen full screen everywhere, Atari 800 playable (16 November 2026)
- Mesen: SNES, Game Gear, GB, GBC, Master System and PC Engine show in full screen, without a menu bar. Mesen's AppDir kept its bar despite `--fullscreen`; MesenCE's plain binary is now preferred, and generated profiles migrate to it. Custom profiles are not modified.
- Atari 800: games are no longer refused for "no usable BIOS". The atari800 core provides its free OS (Altirra), and this exception also applies to the core of an already configured profile (likewise for a5200 and FreeChaF).
- Atari 800: a DOS disk holding a BASIC program starts directly. ROMDeck turns on the core's BASIC for that game only (per-game options file, without touching global settings). "Adventure Island" stayed on the DOS menu.
- Open points of the test notes re-checked on the test machine.

## 0.10.0-alpha.174 — downloads without waiting, update of the right emulator (16 November 2026)
- Downloads: each acquisition waited about 30 s before the first byte. The host publishes an IPv6 address that never answers, and each address got the whole timeout. Now each attempt has 3 s, except the last, and the IPv6 and IPv4 families alternate. Verified on the test machine: 3 s before the first byte instead of 30. This also applies to the catalogue, GameSourceHub, RetroBIOS and the plugin update.
- Emulator update: the preview is about the console's configured emulator, no longer the first Flatpak found (PS1 and NES announced RetroArch). A non-Flatpak emulator is reported as such. The installed version is shown; it stayed empty because of a non-existent `flatpak` option. Verified with a real Dolphin update.
- Discover: when GameSourceHub is unavailable and no cache exists, the error banner shows; before, only "Consoles 0–0 / 0" appeared.
- Verified on the test machine: repairing, removing and adding back a Steam shortcut; linking then forgetting an external shortcut without modifying it; cancelling a download at 30 % then resuming it from the partial file.

## 0.10.0-alpha.173 — library and saves: nothing gets lost (16 November 2026)
- A moved game keeps its identity: at the next scan, the missing entry is linked to the identical file instead of leaving a bare duplicate and an orphan. A file coming back to its old path no longer makes the whole scan fail (identifier collision).
- Saves: restoring a snapshot rewrites its files without deleting those it does not contain. It used to replace the whole folder and could erase a ROM stored next to its saves (mGBA, melonDS) or the saves of other games in a shared folder. Library ROMs are no longer copied into snapshots, and internal `.romdeck-*` folders are no longer offered.
- Uninstall: the preview names the game by its catalogue title.
- Verified on the test machine: round-trip move, uninstall from the interface (file and Steam shortcut removed, saves kept), diagnostic without private data.

## 0.10.0-alpha.172 — reliable resumes, gallery with the controller (16 November 2026)
- Resuming an acquisition: if GameSourceHub publishes a new hint between the preview and the confirmation (preferred archive member), the resume redoes the preview once instead of failing on "the preview has changed". On test machine, the nine tasks to fix are resumed (eight verified imports, Nightfire 3DO rightly refused).
- Enlarged Store screenshot: "previous / next screenshot" buttons and position ("2 of 6") to browse the gallery with the controller without closing it.
- Labels: "Show/Hide advanced filters", "· N active", screenshots' alternative text.
- Full journey with the virtual controller verified on the test machine: stable focus between column and content, back on the same card after a page, windows closed with B.

## 0.10.0-alpha.171 — Store page: warnings from the first preview (16 November 2026)
- GameSourceHub 0.1.316's hints (preferred archive member, image too large for the console, cartridge without a header) are also read from the inspection answer: on a never-inspected artefact, the first preview missed them because they only appear in the preflight afterwards. Verified in the interface: "Warning · Cartridge without a header…" on a 7800 cartridge.
- Last labels translated: confirmation of the certified download or of the update, plugin update header ("Install {version}", "from {repo}"), controller identification ("Player N · press A"). The anti-French test also covers Confirmer, Installer, Choisir, Supprimer, Ajouter, Préparer, depuis.

## 0.10.0-alpha.170 — interface fully in Steam's language (16 November 2026)
- Visual pass over the ROMDeck interface with Steam in English (tabs, game page, Store page, preview, system page), with screenshots: the last labels left in French are translated ("Configurer", "Suivant", "Effacer", "Annuler", "oui/non", "Enregistrer", "Profil actuel", "Releases répertoriées", "Sortie", "artefact(s) · état", "Informations source", number of controllers detected, artwork format).
- The backend message translator now translates any exact dictionary entry, even without an accent or indicative word: "Profil de lancement" stayed in French.
- New test: no French text outside translation in JSX, ternaries or templates.

## 0.10.0-alpha.169 — adopting GameSourceHub 0.1.316 (16 November 2026)
- Arcade: `romsetConformance` (FinalBurn Neo and MAME 2003-Plus DATs compared with the set) chooses the conforming core. If the console uses another core, that one is installed if needed and selected **for this game only** ("Romset conforms to MAME 2003-Plus: this core will be used for this game only"); with no conforming core, the acquisition is refused with the number of missing files per core.
- `mediaConsistency.platformMismatchSuspected`: an image larger than the console's medium ("007 Nightfire" on 3DO, a 1.4 GiB ISO for a CD) blocks the acquisition.
- `cartridgeHeader.headered: false` (Atari 7800): "Warning ·" in the preview, without blocking (known cartridges start).
- `archive.preferredMember`: the exact member named by GameSourceHub is extracted; the local GoodTools rule stays the fallback.
- Core catalogue: Beetle SuperGrafx installed by ROMDeck from GameSourceHub; "1941: Counter Attack" (SuperGrafx) starts and plays under Steam.
- Verified on the test machine with real previews (3DO blocked, 7800 warned, 1941 arcade → MAME 2003-Plus for this game, NGP → `Cool Cool Jam (J) [!].ngc`).

## 0.10.0-alpha.168 — Mesen in full screen (16 November 2026)
- Mesen consoles (NES, SNES, GB, GBC, SMS, Game Gear, PC Engine) launch with `--fullscreen`. A test machine note claimed this mode gave a black picture under gamescope; re-checked with the screen awake, the game shows in full screen without a menu bar (NES, GB, GBC, PC Engine). Mesen's AppDir variant ignores the option for SNES and Game Gear: the menu bar stays, the game stays visible.
- Exact migration of generated Mesen profiles; a custom profile is not modified.
- Wii U (Cemu): "Configure and play" creates the minimal `settings.xml` if missing. Otherwise Cemu opened its "Getting started" wizard, driven with the mouse, which a controller cannot get past; an existing file is never modified. Verified on the test machine: the wizard is gone and Cemu starts the title (the homebrew App Store then stays at 0 fps: it depends on the Aroma environment of a real Wii U).
- PS3: first launch confirmed after RPCS3's precompilation (~6,600 variants, about 10 min, progress shown): game at 60 fps.

## 0.10.0-alpha.167 — visual pass: full screen, arcade, Atari ST, search (16 November 2026)
- PS1 (DuckStation), PS2 (PCSX2) and 3DS (Azahar) launch in full screen: their menu and status bars stayed on screen. Existing generated profiles are migrated identically (a custom profile is never modified); the Switch profile generated without `-f` is caught up too. Verified under gamescope: display without any emulator interface.
- Arcade: MAME 2003-Plus crashed (segfault) because it could not write `hiscore.dat` in its system folder; only `<BIOS>/mame2003-plus` is granted write access. GameSourceHub romsets with the old naming ("1941") run under this core while FBNeo refuses them.
- Atari ST: a `tos.img` imported by the user is now passed to Hatari (`--tos`), which always kept EmuTOS. For an IPF image without TOS, a non-blocking warning recommends it (two IPF originals stay on the EmuTOS desktop, an STX game starts).
- Library: search also covers the displayed title (catalogue); "3D Monster Maze" or "Crash Landing" were only found by the file name without spaces.
- Verified through Steam on the test machine, with screenshots: commercial Switch under Eden (Mario Strikers), PS2 (7 Sins), NAOMI (character select), CD-i (disc started), GameCube (18 Wheeler), ZX81 (3D Monster Maze), Atari 7800 (Asteroids), arcade (1941), Atari ST (The Addams Family).

## 0.10.0-alpha.166 — Switch firmware invisible to Ryujinx (16 November 2026)
- The Switch firmware installed by ROMDeck for Ryujinx/Ryubing was laid out as flat `<id>.nca` files; Ryujinx only reads `<id>.nca/00` folders and saw no firmware (empty "Using Firmware Version:", "TimeZoneBinary system title not found", a dialog instead of a commercial game).
- Installation now produces the Ryujinx layout. At startup, a firmware laid out flat **by ROMDeck** (and only by it) is rebuilt with hard links, without copying; the old tree is kept as `registered.romdeck-backup-<date>`.
- "Switch firmware" check and firmware copy to Eden: both layouts are recognised; Eden still receives flat `<id>.nca` files.
- Verified on the test machine: after migration, Ryubing 1.3.3 announces firmware 22.5.0 and loads "Mario Strikers: Battle League v1.0.0"; the `spacenx` homebrew still crashes (libnx 2345-0018), regardless of the firmware.

## 0.10.0-alpha.165 — Wii: DOL executables refused by Dolphin (16 November 2026)
- Dolphin 2609a refused the Wii homebrew "240p Test Suite" without explanation ("Failed to init core"): its DOL reader checks every section padded to 32 bytes, and this file ends 12 bytes too early. The DOL reader rejects it without logging anything.
- At launch through Dolphin (direct or Steam shortcut), such a DOL is copied to `data/derived/<id>.dol` with the missing zero padding; the original is never modified. Verified on the test machine: "Wii GX Ver. 1.20" home screen through Steam.

## 0.10.0-alpha.164 — CUE/BIN discs for every CD console (16 November 2026)
- A CUE/BIN archive is imported with all its tracks for every console whose format accepts `.cue` (PC-FX, PC Engine CD, Saturn, Sega CD, 3DO, CD-i, Neo Geo CD, PS1…), no longer only for the PS2. The PC-FX only imported the `.cue` and the BIOS saw an audio CD; a PS1 CUE+BIN archive was refused ("2 compatible files").
- Each track is extracted under the exact name the CUE refers to ("BATTLE HEAT.BIN") even if the archive writes it differently: Linux is case-sensitive. Verified on the test machine: "Battle Heat!" (PC-FX) starts through Steam (intro video).
- The disc is published in its own folder; the CUE is the library entry and its BIN tracks do not become separate games at the scan. The PS2 keeps its rule (single BIN launched by PCSX2).
- GoodTools archives: between two verified dumps, the `[!]` original wins over its `[a1][!]` variant ("Baseball Stars Color").
- Steam launcher: deprecated escape sequence fixed in the template (no change in behaviour).

## 0.10.0-alpha.163 — consoles without a game: real acquisition and launch (16 November 2026)
- GoodTools archives ("Cool Cool Jam (J) [!].ngc", "[b1]", "SAMPLE"): the verified `[!]` dump is chosen; otherwise bad dumps, hacks, trainers and trial versions are set aside and a single remaining member is kept. Two regions stay an ambiguous choice and are refused. Every Neo Geo Pocket acquisition used to fail.
- Installing a system dependency takes exactly the context of its preview (console included): "System asset preflight requires its console context" on Odyssey².
- SuperGrafx: Beetle PCE Fast is no longer offered (it does not emulate it: white screen); Beetle SuperGrafx and Beetle PCE are recognised.
- PC Engine CD (`syscard3.pce`) and Saturn (`sega_101.bin` / `mpr-17933.bin`): BIOS required; its absence blocks the launch with a clear message instead of an emulator that closes at once. The 3DO is not concerned: Opera started a disc without any BIOS file.
- Verified through Steam on the test machine: Odyssey² ("4 in 1 Row"), Vectrex ("Armor Attack"), 3DO ("20th Century Video Almanac"), PC-FX (BIOS menu), CD-i (Philips menu); feedback to the catalogue completed.

## 0.10.0-alpha.162 — full emulator pass on the test machine (16 November 2026)
- Steam launcher: it now applies the same BIOS layers as a direct launch (`launch-layers.json`: RetroArch system folder, Flycast's `BiosPath`/`ContentPath`, read-only access to the BIOS root). NAOMI starts from Steam.
- PlayStation (DuckStation): ROM passed as a positional argument (the `-exe` option no longer exists) and first-run wizard disabled in the ROMDeck profile.
- New "emulator initial setup" check (DuckStation, Cemu): non-blocking, it reports the wizard to complete once.
- Nintendo DS (melonDS) and GBA (mGBA) saves: only the game's folder is granted write access for these Flatpaks (the save is written next to the ROM); "Unable to write to DS save" is gone. Same rule for Switch `.nro`/`.nso` homebrew opened for writing by Ryujinx.
- Sega Pico: Genesis Plus GX is no longer offered (it does not emulate the Pico); a known RetroArch core that does not handle the console blocks the launch with "choose another core".
- Amstrad GX4000: raw `.bin` cartridges are wrapped at launch in a derived CPR container (the original is not modified), with cap32 options specific to that game for the 6128+ model. Barbarian II starts.
- Real pass through the Steam shortcut on about fifty consoles, results and remaining limits in the test notes; feedback to the catalogue (FBNeo romset, 7800 cartridge without a header).

## 0.10.0-alpha.161 — Atari ST playable with Hatari (16 November 2026)
- Hatari (Flathub `org.tuxfamily.hatari` 2.5) added as an emulator that can be installed and configured automatically for the Atari ST (`run org.tuxfamily.hatari --fullscreen {rom}`). The Store offered no preparable emulator for this console.
- The Flathub package ships EmuTOS (`tos.img`, `etos256us.img`…): the original TOS becomes optional for this package only, at launch as at acquisition. A native Hatari keeps the TOS requirement.
- Verified on the test machine: installation by ROMDeck (preview then confirmation), acquisition of "10th Frame" (IPF image), "Ready to play", real launch (CAPS library present, disk inserted in A:, followed through the Flatpak scope).

## 0.10.0-alpha.160 — backend messages in Steam's language (16 November 2026)
- The roughly 700 messages produced by the backend (launch state, BIOS/emulator/controller checks, installation refusals, task progress, Store errors) show in English when Steam is not in French: exact translations and 69 patterns for composed messages (`src/i18n_en_backend.ts`).
- A translator limited to the ROMDeck page replaces recognised texts at display time; it is inactive when Steam is in French. Values inserted into a message (emulator name, version, file) stay intact, and a message nested in another is translated too.
- Test: every French backend message (literal, f-string or check label) must have its translation; rendering verified on real test machine messages.

## 0.10.0-alpha.159 — adopting GameSourceHub 0.1.314/0.1.315 (16 November 2026)
- Store filters specific to the chosen console: regions, languages, sources and genres come from `facets?platform=` (SNES: 15 regions instead of 18, each with its number of games); cache per revision and console; fallback to the global filters with an older GSH.
- Maximum search length read from the bootstrap (`queryMaxLength`), 150 by default.
- System references: GameSourceHub's short summary (`userSummary`) first when Steam is in French; technical note labelled by its language (`noteLanguage`).
- Filter counters and labels ("Languages 1–8 / 11", "Sort") follow Steam's language.
- feedback to the catalogue and 58 resolved on the GameSourceHub side, adopted.

## 0.10.0-alpha.158 — the whole interface in Steam's language (16 November 2026)
- Library, game pages, Discover and Store pages, Systems and BIOS references, Settings, controller preparation and Steam/DeckLink now follow Steam's language (about 750 English labels, `src/i18n_en_ui.ts`). Store regions and release dates are localised too ("March 4, 1994").
- Verified on the test machine (Steam in English): no French text left on the Library, Discover, Systems, Settings and Downloads tabs.
- Still in French: messages produced by the backend (launch state, checks, refusal reasons), translated in the next step.
- Tests: `tests/test_i18n.py` covers every key; source tests rely on `tests/i18n_source.py` (rebuilt French view).

## 0.10.0-alpha.157 — Steam language, first step (16 November 2026)
- Request: labels follow Steam's language. Language read from `LocalizationManager` (then the browser's language): French if Steam is in French, English for any other language.
- Translated in this step: navigation, Home, Quick Access panel (resume, in-game controller remapping), Downloads (types, states, phases, ages, error summaries), message and error banners, missing cover.
- The other screens (Library, Discover, Systems, Settings, pages) stay in French for now; they will be translated screen by screen. A test blocks any `t('…')` key without an English translation.
- Verified on the test machine (Steam in English): "Home | Library | Discover | Downloads | Systems | Settings", "Your emulation space", "Unreadable provider response · 20 h ago".

## 0.10.0-alpha.156 — diagnostics: privacy verified, "not verified" state explained (16 November 2026)
- A "launchable but not verified" game now lists its requirements that are present but not certified (Switch keys and firmware) in "Diagnostic to fix", the game report and the codes sent to DeckLink; before, the list was empty (Mario Strikers, Eden).
- The author of each point is named in French (you, ROMDeck, GameSourceHub).
- Privacy verified on the test machine: the diagnostic archive and three game reports contain no path, title, URL, IP address or token.
- Compatible with DeckLink 0.6.5, which shows these codes in French.

## 0.10.0-alpha.155 — Store search and filters (16 November 2026)
- A search longer than 150 characters no longer causes "GameSourceHub refused the request (HTTP 422): reopen the page": it is truncated to the provider's limit, with normalised spaces.
- Empty list with advanced filters: explanation (regions, languages, sources and genres are shared by all consoles) and a "Remove advanced filters (keep the console and the search)" button.
- Search/pagination sweep: no duplicate between pages, safe offset and size bounds, library robust to special characters; feedback to the catalogue (facets per console, `_` wildcard, 150 limit).

## 0.10.0-alpha.154 — sweep of pages and consoles (16 November 2026)
- Systems: the technical notes of BIOS references provided by GameSourceHub (in English, sometimes very long) are presented as "Provider note (English)" and limited to three lines; feedback to the catalogue.
- Read-only sweep on the test machine: 74 games × 8 page reads and 6 reads per console, with no error and no call over 4 s; GameSourceHub 0.1.310 reviewed, Store unchanged.

## 0.10.0-alpha.153 — readable Downloads (16 November 2026)
- Retried tasks show "Retried" and "New acquisition created after preflight", instead of the raw `retried` state, a frozen percentage and the old error.
- An interrupted (resumable) task is counted and listed under "To fix".
- Progress labels in French ("Import vérifié", "Téléchargement vérifié", "Catalogue GameSourceHub actualisé"…), including for tasks already recorded.
- An error whose message is already in French is shown as is instead of "Technical error"; "Installation folder not configured" and "Invalid setting" summarised in French.
- RPC robustness sweep (empty, very long or wrongly typed arguments): no hang or crash reachable from the interface.

## 0.10.0-alpha.152 — readable error messages, false "missing files" (15 November 2026)
- An action's errors show their real message: Decky passed them on under the sole label "Python Exception". Common technical messages (unknown console, refused location…) are summarised in French, the exact text stays under "Technical detail".
- Store: only network failures are announced as "temporarily unavailable". Unconfigured address, incompatible server, changed catalogue, stale reference or answer refused for security each have their message and what to do.
- Library: a file still present that the scan no longer recognises as a game (ScummVM data file such as `sky.dsk`, `.smc` outside a console folder) is no longer counted or shown as "Missing file". It is hidden without being deleted; files installed or managed by ROMDeck are never hidden this way. Schema v20 (`backup-v19` backup before migration).
- GameSourceHub 0.1.308 reviewed: changes limited to its administration console, ROM contract unchanged.

## 0.10.0-alpha.151 — GameDeck feedback GD- (15 November 2026)
- After a confirmed uninstall, the page closes and the selection goes back to the game's card in the list; if the card has left the filtered list, the selection goes to the next game, or the previous one at the end of the list, once after the reload (not on later page changes).
- GD- verified: covers already shown whole (`object-fit: contain`), operation phases set by the action itself, "present" state read from the live library.
- Compatible with DeckLink 0.6.3 (ROMDeck v2 contract unchanged).

## 0.10.0-alpha.150 — adopting GameSourceHub 0.1.307 (16 November 2026)
- Required BIOS found directly by their identifier (the Amiga Kickstarts were beyond page 39); a BIOS without a downloadable source is explained without an extra request. Amiga preview: 22 s → 7 s.
- Systems: "Only for my emulator" option for references (PS2: 10 PCSX2 BIOS instead of 191 mixed entries).
- Readable BIOS group names ("Regional BIOS", "Switch firmware"…).

## 0.10.0-alpha.149 — full pass: requests, messages, visible feedback (16 November 2026)
- Acquisition previews: the same operation no longer asks again for the catalogue or GameSourceHub reference pages (Amiga: 248 → 29 requests, over 30 s → 22 s).
- System dependencies and unresolved links explained in French, with a separate technical detail.
- Result messages and errors stay visible when the page is scrolled (they appeared off screen for actions at the bottom of Settings).
- Full audits on the test machine: 69 Store consoles, 73 games, 80 console details; GameSourceHub feedback to the catalogue.

## 0.10.0-alpha.148 — Systems detail and more accurate previews (15 November 2026)
- Systems: the detail shows the console's current profile and pre-fills the fields; RetroArch tools only appear for consoles that use it (no longer on the Switch).
- Direct installation: no more contradictory "no BIOS/firmware required" message when a required firmware group is declared (Switch).
- Acquisition messages translated ("not verified", "not established", "direct link / to resolve").

## 0.10.0-alpha.147 — complete and readable system references (15 November 2026)
- Systems: reference lists (BIOS, firmware, utilities, keys, support files) are paginated. Before, only the first 24 were shown, out of 191 PS2 BIOS and 247 PS1 BIOS.
- Dates, acquisition modes, redistribution and system file locations shown in French instead of technical codes.
- GameSourceHub feedback to the catalogue (shaders classified as BIOS, "edge|emulation" source label).

## 0.10.0-alpha.146 — navigation pass, Quick Access panel (15 November 2026)
- Controller: from the last row of games, "down" finally reaches the pagination ("Next" could not be reached in the Library and the Store); "up" from the pagination goes back to the games.
- Quick Access panel: "Resume: <last game>" opens its page directly, ready to play; summary "N games in the library · missing files" instead of the misleading cache counter; the menu closes properly when ROMDeck opens.
- Checks: Store identifiers of the 37 linked games still valid; mutual DeckLink Internet friend added on the test machine side.

## 0.10.0-alpha.145 — Steam no longer shifts, play at the top of the page (15 November 2026)
- ROMDeck scrolls inside its own page: browsing a long page with the controller no longer pushes Steam's header out or brings its button bar up to the middle of the screen, and the selected element stays visible above that bar.
- Local page: "Configure and play" and "Configure controllers" are just under the game's state (one press from "Back"); SHA-256 checks, the pinned source and import are grouped in "File and source".

## 0.10.0-alpha.144 — background of long pages, consistent local page (15 November 2026)
- The dark background now covers the full height of long pages; it turned grey below the first screen, because the root stayed at screen height in the Steam panel.
- Local page: DeckLink and Uninstall sections framed like the others (red border for uninstall).

## 0.10.0-alpha.143 — uninstalled games distinct from missing files (15 November 2026)
- Schema 19 (automatic v18 backup): a confirmed uninstall marks the game "Uninstalled"; it no longer counts in "Missing files" and is no longer offered to "Find the moved file". A scan or a reinstall clears the mark. "Uninstalled" filter in the Library.

## 0.10.0-alpha.142 — find a moved file, user guide (15 November 2026)
- Missing games: "Find the moved file" looks for an identical file (same SHA-256) in the ROM and installation folders, then links it to the game on confirmation, without copying, moving or deleting anything. RPC contract 87.
- Documentation: user and controller troubleshooting guide in French (`docs/GUIDE-UTILISATEUR.md`), linked from the README.
- Fix: the "Missing file · nothing was deleted" badge (alpha.140) was wrong for a game uninstalled by ROMDeck; it becomes "Missing file" and the page explains the possible causes.

## 0.10.0-alpha.141 — adopting GameSourceHub 0.1.303/0.1.304 (15 November 2026)
- Titles: typed tags (disc, region, language, revision, annotation) and GameSourceHub's source name used on the cards; identical variants become distinct ("Virtual Console", "Final Fantasy IV").
- BIOS: the provider status "no external file required" is accepted if it is justified file by file; the reasons (built-in replacement, documented case) are shown.
- feedback to the catalogue to 52 resolved by the provider and adopted (feedback to the catalogue, the test notes).

## 0.10.0-alpha.140 — missing files viewable, lighter Library (15 November 2026)
- Home: "Missing files · view" opens the list of games whose file has disappeared (view only).
- Library: "State" filter, pages of 24 games (page 2.2 times shorter), the library's real platforms (51 on the test machine) paginated by 12 instead of a fixed list of 12 consoles.

## 0.10.0-alpha.139 — Resume leads to the game (15 November 2026)
- Home: "Resume" opens the page with focus on "Configure and play" when the game can be launched (one press instead of seven); verified with the controller on the test machine up to the launch through Steam and a clean stop.
- Local titles: version numbers keep their dots (`…-1.20` instead of `…-1 20`), applied at the next scan.

## 0.10.0-alpha.138 — Systems, Downloads and Settings panels (15 November 2026)
- Downloads: types and states in French, no more "failed · failed", readable age, technical errors summarised with the detail kept, filters on one line.
- Systems: state per console (configured profile, number of games), All / With games / Configured profile filters, "Configure" or "Edit profile" buttons, console name in the detail.
- Settings: the six section jumps fit on one line and lead to the first control of their section.
- Verified with the controller on the test machine.

## 0.10.0-alpha.137 — faster Store search and pages (15 November 2026)
- Search and pagination reuse the GameSourceHub bootstrap for up to 5 min when pages are pinned to a revision; a changed revision is detected (409) and navigation restarts from a fresh bootstrap. One server request instead of two per search (about −0.4 s).
- Recent pages kept for 2 min (24 at most): reopening in 50 ms instead of 400, with revalidation by a single request. "Loading the page…" while waiting instead of a false "no synopsis provided".

## 0.10.0-alpha.136 — BIOS choices usable with the controller (15 November 2026)
- BIOS to choose without a GameSourceHub title show the expected file name (`iplrom.dat`, `scph7000.bin`…).
- Order: already installed first, then the matching region. Long groups paginated by 8 (PS1: 105 members, all kept up to 160); the header recalls the chosen BIOS.
- Controller: after "Prepare the acquisition", focus on the first BIOS to choose; after a choice, automatic move to the next group, then to "Consent". Verified with the pad on X68000 and PS1.
- GameSourceHub feedback to the catalogue.

## 0.10.0-alpha.135 — already installed BIOS easy to spot in choices (15 November 2026)
- Acquisition: in a group of BIOS to choose (X68000 IPL/font, PS1, PS2…), members already placed by ROMDeck and intact (size + SHA-256) are marked "already installed, fingerprint matches" and listed first; none is selected automatically.
- Check on Intellivision, X68000, PS1 and Lynx: alpha.134's "managed BIOS listed by GSH" exception only applies when there is no required dependency or group.
- DeckLink 0.6.2 released alongside (LAN friends visible in "Friends"); ROMDeck contract unchanged.

## 0.10.0-alpha.134 — controller journey Store → acquisition (15 November 2026)
- Acquisition: a BIOS placed by ROMDeck, with a matching fingerprint and listed by GameSourceHub for the exact emulator context (even as optional), satisfies a console with required firmware. A file that is merely present, modified or not listed stays blocking. Unblocks A.P.B. (Lynx/Handy) on the test machine; real acquisition with no duplicate or overwrite.
- The acquisition plan shows the "local BIOS" proof used.
- Controller: after "Prepare the allowed acquisition", focus goes to "Consent…" (or to the source choice, or to "Cancel"), instead of going back to the top of the release.
- Page: formatted release date; year only for an IGDB date known to the year (31/12 midnight); `release_year` projected.
- GameSourceHub feedback to the catalogue (Lynx/Handy BIOS listed as optional).

## 0.10.0-alpha.133 — faster Store opening (15 November 2026)
- Store facets cached per catalogue revision (15 min at most) and bootstrap shared for 10 s between status and facets: facets 1.8 s → 0.33 s, consoles shown 450 ms after opening on the test machine.
- GameSourceHub feedback: feedback to the catalogue (facet latency, no ETag); feedback to the catalogue corrected (the `title_tags: []` came from the client).

## 0.10.0-alpha.132 — distinguishable Store cards, adopting GSH 0.1.302 (15 November 2026)
- Store: each card shows a "regions · tags · original name" line; the original name only appears if the title is duplicated on the page (e.g. four SNES "Final Fantasy II"). Two lines at most, aligned buttons; verified natively.
- Adopting GameSourceHub 0.1.302: contract unchanged, feedback to the catalogue (PS1 disc tag, lost SNES tags).

## 0.10.0-alpha.131 — DeckLink readiness, theme tokens, Flatpak guards, focus recovery (15 November 2026)
- GD-: Decky registry and QAM panels verified stable over three native reloads; no code change needed.
- GD-: the colours of `styles.css` go through local `--rd-*` tokens (text, surfaces, borders, focus, warning, danger, main action, disabled) with identical values; a `prefers-contrast: more` mode only changes ROMDeck. Computed style identical on the test machine (123 elements, 0 differences).
- GD-: "Play together · DeckLink" section in the page and `get_decklink_invite_readiness` RPC: Steam shortcut, launchable game, versions and network mode checked per game, without ever announcing a possible invitation as long as no room adapter is qualified.
- The Steam shortcut launcher (`romdeck-launcher`) also refuses a second `flatpak run` of an application already open (code 75, notification); verified natively on the test machine with Flycast.
- The "Prepare an invitation" button keeps controller focus after its RPC (focus loss found during the native run).
- General fix: every action run through `perform` remembers the focused control (id, or `romdeck-*` classes + label, or a unique class if the label changes) and focuses it again after the RPC if nothing has focus any more; no guessing when ambiguous, cancelled by any new input. Verified in Chromium and natively ("Check SHA-256").
- Flatpak controller configuration guard verified natively with Dolphin: `emulator_running` during the game, configuration unchanged.

## 0.10.0-alpha.130 — per-player controllers, Flatpak tracking, controller navigation, bounded unload, GSH 0.1.296 to 0.1.301 (15 November 2026)
- Re-validates the full player journey: creating and confirming the managed Steam shortcut, controller preparation, launch through `romdeck-launcher`, BIN passed to PCSX2 and launch history updated.
- Qualifies GameSourceHub 0.1.295's historical assets for Lynx/Handy, Intellivision/FreeIntv and X68000/PX68k: five downloads hashed and imported transactionally, then three runtimes active for six seconds with no residue.
- Replays these three titles through their real Steam shortcuts: APB reaches its Lynx title, Advanced D&D reaches a dungeon view after controller input, and 177 shows then leaves its X68000 keyboard prompt with the A button alone.
- Adds a per-game profile for PX68k that turns on RetroArch's Joy2Key sub-device, maps A to Space and places the remap in `config/remaps/PX68K` without modifying the global configuration.
- Accepts only the deterministic expansion of the remap that RetroArch writes at first launch, so drift detection and transactional rollback still work after a real session.
- Adds a per-player visual layout in the controllers wizard: physical port, Steam/SDL identity and emulated type are chosen on the same card.
- Allows mixed Switch profiles (Pro Controller or a pair of Joy-Con per player) and Wii profiles (GameCube, Wiimote, Nunchuk or Classic Controller per player), with schema 15 storage and compatibility with old global profiles.
- Validates on the test machine two pads, a Ryubing `ProController + JoyconPair` profile, a Dolphin `GameCube + Wiimote/Nunchuk` profile, then their exact rollbacks.
- Replaces text acronyms with large SVG silhouettes suited to the chosen type (Pro Controller, Joy-Con, GameCube, Wiimote and Nunchuk), with no image dependency or embedded brand logo.
- Adds a live test per player through the Gamepad API: buttons, d-pad, triggers, stick clicks and axes light up in the wizard before the launch.
- Adds persistent `A ↔ B` and `X ↔ Y` presets in schema 16; their transactional writing is only enabled for the Ryubing and Dolphin writers that were really validated.
- Validates on the test machine the mixed Ryubing then Dolphin remaps, including order `[1,0]`, re-reading the exact CLI layer and rollback with no residue.
- Replaces the two presets with a bijective button-by-button editor: each emulated A/B/X/Y button picks a physical button with no duplicate, with an immediate reset.
- Extends transactional button writing to PCSX2 and DuckStation, then validates their real files on the test machine and their exact rollbacks.
- Adds visual axis calibration, a rumble test, plug/unplug detection, and a reusable couch profile per console/emulator without any private device identifier.
- Adds fine per-player settings in schema 17. Ryubing really applies dead zone, Y inversion and rumble; the other adapters stay at non-destructive measurement until their exact fields are qualified.
- Extends the editor to the isolated RetroArch and RPCS3 layers. RetroArch writes the four RetroPad buttons in its `--appendconfig`; RPCS3 writes buttons, dead zone, vertical inversion and rumble multipliers in its named YAML profile.
- Validates at runtime A.P.B./Handy with the RetroArch layer really present in the process, then `basicwater.fake.self` with RPCS3 logging the enriched SDL profile and its exact values.
- Projects to DeckLink the bounded per-player layouts, permutations and settings, without path, GUID, device name or other private data.
- Adds the PPSSPP, Cemu 2.6 and Eden SDL3 transactional writers: button remapping, Cemu/Eden per-player profiles, backup, drift detection and exact rollback. xemu keeps its isolated auto-bind until a reversible per-game remapping format is available.
- Really validates on the test machine the PSP game Cornell Box in PPSSPP, the Homebrew App Store RPX in Cemu and SpaceNX in Eden with their generated profiles; the three units stay active, their runtimes recognise the configurations, and their stops/rollbacks leave no residue.
- Adopts GameSourceHub 0.1.296's review without reopening the already fixed PS2 BIOS group; keeps the mandatory local inspection of 7z/RAR whose remote directory is not published.
- Adopts GameSourceHub 0.1.297: keeps up to 64 safe members of the remote 7z directory, their declared sizes, the truncation and the inspection scope, with the new bounded budget of 135168 bytes. These hints never replace hash, staging, inspection or local extraction.
- Adds to the in-game Decky panel a per-player A/B/X/Y editor for the active ROMDeck profile. No global hotkey or Steam patch is installed.
- Schema 18 only persists the pending permutation. It is applied transactionally after the emulator has exactly stopped, never while it runs, then becomes active at the next session; cancellation and a bounded error are visible.
- Adds to the in-game panel an eight-second passive test: silhouette of the chosen type, live buttons and axes, with no profile change and no Steam Input write. ROMDeck actions are neutralised during the measurement; buttons use the Gamepad API or official Decky events when Steam hides the pad from the browser.
- Adds a Gopher64 1.2 transactional writer for N64: controller detection through the official CLI, SDL assignment of P1 to P4, exact enabling of the ports, refusal of absent devices, backup, drift detection and byte-for-byte rollback.
- Qualifies this writer on the test machine with Gopher64 1.2.1: virtual pad visible, P1 profile re-read in the native configuration, N64 fixture launched in an active unit, then targeted stop, rollback and the game back to RetroArch/Mupen64Plus-Next. The fixture's capture stays black and is not proof of gameplay.
- Adopts GameSourceHub 0.1.298/0.1.299: a `known_unusable_link` produces no destination, while a `direct=false`/`requires_resolution=true` container is resolved before any file inspection. Deferred provider inspection stays at zero bytes and the binary payload obtained is inspected locally after download.
- Fixes the manual Store refresh: a GameSourceHub origin now uses a fresh ROM Discovery bootstrap and its link quality revision, instead of being read as an old JSON catalogue file. Installations and the local library stay intact.
- Adopts GameSourceHub 0.1.300/0.1.301 and its v2 link policy: an ambiguous provider failure keeps the candidate delegated to the client, without becoming a ready target or a global exclusion.
- Strictly validates `clientResolution`, keeps human challenges first and exposes a specific block when the client resolution capability is not implemented. ROMDeck invents no universal resolver and does not disclose the original URL in its public plans.
- Checks coexistence with 495 tests, RPC contract 84/84, TypeScript, Python compilation and Rollup build.
- Passes to Flycast the managed BIOS and the content folder per launch (`config:Dreamcast.BiosPath/ContentPath`), without writing `emu.cfg`.
- Tracks Flatpak emulators by their `app-flatpak-<id>-N` scope (`.flatpak-info` fallback) instead of the `flatpak` executable, which is never the living process: the "close the emulator before modifying its configuration" guard now protects Flatpak profiles too.
- Refuses a second `flatpak run` of an application already open instead of creating an instance out of ROMDeck's reach; accepts a launch unit that ended successfully when the application's scope is alive.
- Gate: 506 Python tests, RPC contract 84/84, TypeScript, Python compilation and Rollup build; real Flycast replay on the test machine.
- Controller navigation (GameDeck feedback GD- to 007): a direction aimed at a control outside ROMDeck, or received while another Steam window is active, is no longer captured; the menu follows its real geometry (column, or row under 850 px); scheduled focus recoveries are cancelled by any new input or on unmount.
- Fixes `focus()`, which considered `<body>` as focus already acquired and therefore did not recover an active page without focus outside the Steam tree.
- Bounded unload (GD-): total deadline of 3.5 s, new tasks refused, pools stopped without unbounded waiting, SQLite closed only with no living worker, durations per phase logged. Measured at 1 ms at rest on the test machine.
- Gate: 516 Python tests (including Chromium scenarios of the real `controllerNavigation.ts`), RPC contract 84/84, TypeScript, Python compilation and Rollup build.

## 0.10.0-alpha.129 — atomic PS2 CUE/BIN bundles (14 November 2026)
- Recognises PS2 CD images described by a CUE and one or more BINs in ZIP/7z/RAR archives.
- Strictly validates the ASCII CUE, its relative paths, its tracks and the exact presence of the referenced BINs.
- Extracts only the linked members and publishes the complete bundle by atomically renaming a folder; the CUE is never visible without its tracks.
- Launches the BIN for a single-track PS2 disc (PCSX2 2.8.2 refuses 7 Sins' CUE) while keeping the CUE; multi-BIN sets keep the CUE as their entry.
- Migrates only old CUE entries managed by ROMDeck to their single BIN, preserving identifier, controller profile and Steam link.
- Refuses traversals, links, missing members, multiple descriptors, collisions and unexpected side formats.
- Reuses the already downloaded 7 Sins payload after a fresh preflight and resume, without downloading its 215 MiB a second time.
- Really validates 7 Sins up to the main menu with EUR BIOS, Vulkan and a virtual Xbox controller; the game is recognised as `SLES-53297`.

## 0.10.0-alpha.128 — PS2 BIOS choice kept in the acquisition (14 November 2026)
- Fixes the provider acquisition journey, which lost `systemAssetAlternativeGroups` and wrongly reduced `required=null` alternatives to independent optional dependencies.
- Shows the main BIOS group with the controller and requires exactly one explicit choice before any acquisition.
- Prepares only the selected BIOS; ROM1/ROM2 stay optional sidecars and AetherSX2 is never substituted for PCSX2.
- Binds the choice to the confirmation token and to the bounded resume so it is validated again on a fresh preflight.
- Corrects feedback ROM44: GameSourceHub 0.1.295 published the group correctly, the defect was on the ROMDeck side.

## 0.10.0-alpha.127 — Mesen launch visible in Steam (14 November 2026)
- Removes `--fullscreen` only from Mesen profiles generated by ROMDeck: on MesenCE 2026.08.11/test machine, Steam recognised the running game but Gamescope only received a black picture.
- Migrates the two exact old ROMDeck profiles to the visible profile, without modifying custom commands.
- Keeps `--donotsavesettings`, the transactional controller profile and the real launch through a Steam shortcut.
- Validates Nova 1.0.6a up to the title, menus, level select, level 1 and movement with the controller; the direct backend launch stays a diagnostic tool, not the player journey.
- Records the systemic GameSourceHub PS2 defect observed on 7 Sins, Black and Bully: all dependencies optional and main BIOS group missing.

## 0.10.0-alpha.126 — client preparation for GameSourceHub 0.1.295 (14 November 2026)
- Keeps the local import contract received with `409 system_acquisition_unavailable` and presents the refusal as a remote unavailability, not as a ban on using an authorised local dump.
- Reuses the controller picker, staging, format/hash checks, import without overwriting and the existing runtime validation for BIOS, firmware, keys and support files.
- Accepts the PCSX2 main BIOS group as a mandatory choice among alternatives, without making ROM1/ROM2 mandatory or accepting an AetherSX2 profile.
- Wires in the first qualified update manifest: a `sup:` reference only gets an install button if a single managed base, version, SHA-256, source, payload and `whole_file_replace_v1` are all checked again.
- Downloads the update after confirmation, keeps a timestamped backup, replaces atomically, preserves the game's saves and replays a fresh preflight on resume.
- Leaves the human CAPTCHA limited to the GameDeck PC journey: no ROM CAPTCHA action is invented.

## 0.10.0-alpha.125 — DeckLink network multiplayer capabilities (14 November 2026)
- Distinguishes local multiplayer from the selected emulator's network multiplayer.
- Adds Eden `Local Wireless`/`eden-room` and keeps Ryujinx `LDN`/`ryujinx-ldn` as distinct transports.
- Passes to DeckLink the network mode, the session state, the need for an adapter and the game/emulator version constraints.
- Never declares a game joinable on the mere presence of a capability: no room, address, passphrase, key, path or command is exposed.
- Explicitly refuses an unknown session transport and keeps the closed refusal as long as a real room is not verified.

## 0.10.0-alpha.124 — GameCube alias end to end (14 November 2026)
- Normalises the provider identifier `gamecube` to `gc` before Dolphin is detected or prepared.
- Keeps this canonical identity in the asynchronous task and its durable resume request.
- Avoids the "Unknown system" RPC exception in the GameSourceHub acquisition journey.
- Adds a regression covering the real path through the acquisition preview, besides the old certified preview.
- Stabilises acquisition confirmation: volatile inspection traces and durations no longer change the token, while material facts stay bound.
- Makes extraction resume idempotent in the dedicated staging: an incomplete regular member is extracted again, without touching the library or accepting a link or an abnormal destination.
- Lets a Store resume recognise an already installed ROM only after local equality of size and SHA-256; manual import behaviour and any different content stay protected by the overwrite refusal.
- Accepts a local firmware as a requirement only when it is managed, re-hashed and verified for the adapter; a PCSX2 asset marked not verified stays refused.

## 0.10.0-alpha.123 — separate provenance for GSH294 add-ons (14 November 2026)
- Projects separately the artefact's `sourceIdentity` and the release's `baseSourceIdentity`.
- Preserves an artefact's unknown state instead of making it inherit its base's origin.
- Refuses a drift of base identity between selection and preflight.
- Shows these two provenances without turning them into proof of integrity or compatibility.

## 0.10.0-alpha.122 — GameSourceHub 0.1.294 source identities (14 November 2026)
- Projects published source identifiers with their labels without recycling `origins` as a technical filter.
- Adds the explicit choice, usable with the controller, when a release has several origins.
- Binds the `source:…` ID to add-on lists, preflights, confirmations and job resumes.
- Refuses unpublished identifiers instead of inventing an alias from a display name.

## 0.10.0-alpha.121 — GameSourceHub 0.1.293 ROM add-ons (14 November 2026)
- Adds a separate journey, fully usable with the controller, to list then preflight a release's update/DLC references without promoting them to base ROMs.
- Binds each choice to the game, the release, the revision and the exact source identifier returned by GameSourceHub; an ambiguous identity offers no preflight.
- Exposes neither a payload URL nor a download/install action. Provider permission, availability, integrity, base/result version and adapter stay shown separately.
- Respects `private, no-store` for lists and preflights and keeps the 0.1.293 operation/trace in redacted diagnostics.
- Replays Horgihugh/Switch in production: 15 references, HTTP 200 preflight, acquisition allowed but download not ready, and automatic installation refused by five structured blocks.

## 0.10.0-alpha.120 — GameSourceHub 0.1.292 system contract (14 November 2026)
- Distinguishes the four effective system asset types, the accepted filters and the empty legacy filters; `utility` now answers cleanly with an empty page.
- Projects `systemAssetDeliveryContractVersion=1` up to the public plan to explain that the metadata endpoint does not serve the bytes directly, without cancelling an allowed external acquisition.
- Keeps local validation, import by adapter and runtime verification mandatory; no permission, fingerprint or compatibility is inferred from the new field.
- Replays Wii U/Cemu on 0.1.292 with the expected `409 system_acquisition_unavailable` refusal, without any `utility` call in the dependency search.

## 0.10.0-alpha.119 — adopting GameSourceHub 0.1.291 (14 November 2026)
- Waits, with a bound, for `downloadIndexPreparation.ready` before preflights and keeps `503 index_preparing` retryable.
- Consumes the 0.1.291 validation diagnostics and distinguishes cancellation without headers from an HTTP stream interrupted after the response.
- Removes the false Wii U 422 by no longer probing the `utility` type, absent from the provider's certified system types.
- Replays Wii U/Cemu as `409 system_acquisition_unavailable` and PS2/PCSX2 as `409 system_emulator_mismatch`, with correlated traces and no workaround.

## 0.10.0-alpha.118 — local multiplayer and exact system context (14 November 2026)
- Keeps the canonical platform in every dependency preflight so Wii U/Cemu and the other assets receive a complete provider context.
- Validates on the test machine four simultaneous Steam controllers, a reordered four-player Dolphin profile, its ready state and its exact rollback.
- Re-validates the per-game Switch choice between Eden and Ryubing without mixing up their keys, firmware or runtime certifications.

## 0.10.0-alpha.117 — clean release (14 November 2026)
- Takes the alpha.116 matrix and fixes with no functional change.
- Removes from the published source the temporary black image produced by the Toolkit test and now ignores these local captures.

## 0.10.0-alpha.116 — real matrix and controller diagnostics (14 November 2026)
- Fixes the labels of 409s: a wrong game, a wrong source or a refused emulation context are no longer presented as a temporary failure.
- Makes operation + trace copyable with the controller in the Store, BIOS/firmware/keys and Libretro core previews.
- Routes generic PS2/Switch provider assets to the import adapters really implemented (PCSX2/Ryujinx), including from the Systems page.
- Qualifies GBA, Wii, Wii U, Dreamcast, Atari 7800, C64, PS2, PS3 and Xbox in production, and probes fifteen more families without downloading a new game.
- Confirms the ready GBA/Wii/Dreamcast/Atari 7800/C64 acquisitions and records the still incomplete system contracts for Wii U, PS2, PS3 and Xbox with their exact traces.
- Validates the real resolver as a bounded HTTP 400 refusal, a real packaging 409, the installed historical cores and the Switch firmware preparable for Ryujinx.

## 0.10.0-alpha.115 — GameSourceHub API traces (14 November 2026)
- Sends `X-GSH-Client: romdeck`, the exact version and a stable operation UUID on Discovery, preflights, system assets, inspections, cores and resolvers.
- Keeps for each attempt the traces, codes, status, retryability, revisions and network/server time, including in HTTP exceptions and failures without a response.
- Tells real 409 conflicts apart, repeats 429s and `503 index_preparing` at most once while respecting a bounded `Retry-After`, without turning a non-ready resolver 200 into an installation success.
- Shows a copyable trace and operation in Store previews, and adds the last 200 redacted calls to the diagnostic archive without query, URL, body or secret.
- Stores locally a private JSONL log capped at 2 MiB, with route templates and the non-secret context needed for replay; DeckLink receives no endpoint or administrative identifier.

## 0.10.0-alpha.114 — GameSourceHub 0.1.287 contract (14 November 2026)
- Distinguishes retryable `503` index rebuilds from real `409` conflicts, without breaking navigation on the last complete catalogue.
- Keeps `formatVersion` and `memberInspectionRequired` from the contextualised inspection and gives ZIP/RAR4/RAR5/7z signatures priority over a misleading suffix.
- Prepares 7-Zip automatically when a RAR is detected by its bytes, then keeps the bounded inspection and the choice of a single compatible member.
- Honestly exposes `systemGameVersionRequirements.status=unknown` and the mandatory local inspection without inventing a firmware minimum, keys or runtime compatibility.
- Really re-validates Mario Strikers on GameSourceHub 0.1.287: navigation, page, allowed preflight, RAR5 inspection and the local keys dependency pass; no new download or gameplay is claimed.

## 0.10.0-alpha.113 — Eden fixed for Mario Strikers (14 November 2026)
- Replaces Eden 0.2.1 with the immutable official nightly `1848b23121`, later than the upstream VP9/NVDEC fixes and the Mario Strikers intro freeze.
- Adds a transactional migration of the ROMDeck AppImage and AppDir: backup of the previous version, ELF/hash/structure validation and rollback on failure.
- The Decky test machine diagnostics distinguish the stable's `2002-6063` guest crash, the absence of that crash on the nightly, and the HLE start observed with Ryubing.

## 0.10.0-alpha.112 — Mario on Switch, Eden and RAR archives (14 November 2026)
- Adds Eden 0.2.1 as a second Switch emulator installable from its official Legacy amd64 AppImage, pinned by size and SHA-256, without overwriting an existing installation.
- Atomically extracts the validated AppImage into an AppDir tracked by systemd: the DwarFS runtime exits after mounting, and the Steam Deck PGO variant causes `SIGILL` on virtual CPUs without full x86-64-v3.
- Exposes the installable emulator choices in the Systems page and keeps Ryubing as the default automatic choice.
- Recognises and inspects `.rar` game archives with the bounded 7z extractor already used for `.7z` archives.
- Prepares the official 7-Zip 26.06 binary automatically on Linux x86_64 with immutable double SHA-256, private cache and extraction limited to the single expected executable.
- Considers a structurally valid local `prod.keys` as an already satisfied dependency even if GameSourceHub renews the identifier of its requirement.
- Reuses without overwriting the keys and firmware already imported into Ryubing when the player chooses Eden, then checks readiness in Eden's own paths.
- Really acquires and imports *Mario Strikers: Battle League* from GameSourceHub; Eden reaches Vulkan, audio and video decoding before a `2002-6063` guest panic, while Ryubing stays active but does not get past GPU initialisation in its logs. No playable rendering is therefore certified.

## 0.10.0-alpha.111 — historical cores and RetroBIOS preparation (14 November 2026)
- Adopts GameSourceHub 0.1.285's catalogue of 23 cores, including the 14 new historical cores, without presenting static ELF validation as runtime proof.
- Canonicalises Master System/Game Gear and maps `cap32` to `libretro:caprice32` and `mednafen_pcfx` to `libretro:beetle_pcfx` to get the right system profiles.
- Selects the core before the first game's preflight so its exact BIOS/firmware are prepared automatically.
- Allows local preparation of provider RetroBIOS payloads: bounded HTTPS, exact size and SHA-256, no overwriting and a final state not certified at runtime.
- Inspects system ZIP archives against traversals/links/bombs, validates the hash of the whole container and keeps the ZIP at the logical destination instead of extracting it.
- Links the managed BIOS root to RetroArch's `system_directory` through an isolated append-config, without modifying the user's configuration.

## 0.10.0-alpha.110 — GameSourceHub 0.1.284 inspection (14 November 2026)
- Consumes the contextualised and bounded `gameAcquisition.artifacts[].inspectionPath` before the download.
- Refuses at preflight fake HTML ZIPs, archives without a compatible member and known nested archives, while keeping native ZIP ROM sets.
- Fixes GearColeco to `colecovision.rom`, FBNeo Neo Geo CDZ to `neocdz.zip` and adds Neo Geo CD to the FBNeo core.
- Recognises FreeChaF's experimental HLE and no longer always requires its three system ROMs as a mandatory set.

## 0.10.0-alpha.109 — automatic preparation and EmuDeck extension (14 November 2026)
- Unifies the GameSourceHub candidate journey with the certified journey's preparation: emulator, profile, Libretro core and system dependencies are installed before the first game, then reused.
- Binds consent to the exact plans and blocks before the download if a mandatory BIOS, firmware or core is not prepared.
- Adds the Flatpaks and direct profiles RMG, PrimeHack, Supermodel, MAME and ares; ROMDeck reaches 23 automatically installable adapters.
- Extends the registry to 80 platforms with FDS, Satellaview, Sufami Turbo, Pico, SG-1000, NAOMI, Neo Geo CD, SuperGrafx, PC-FX, ColecoVision, Channel F, Odyssey², Pokémon Mini, Supervision, Vectrex, CD-i, GX4000 and ZX81.
- Preserves native NAOMI ZIPs, launches MAME by `rompath` and driver name, and refuses missing historical firmware instead of opening an incomplete runtime.

## 0.10.0-alpha.108 — multi-emulator GameSourceHub matrix (14 November 2026)
- Validates GameSourceHub games end to end on Atari 7800/5200, PC Engine, Virtual Boy, NGPC, WonderSwan/Color, Amstrad CPC, C64, VIC-20, Jaguar, Arcade, 32X and Neo Geo.
- Installs from GameSourceHub, then tests the a5200, Atari800, VICE xvic and FinalBurn Neo cores.
- Preserves native Arcade/FBNeo/Neo Geo ZIP ROM sets after a safe inspection instead of requiring a single member.
- Accepts addressed VIC-20 cartridges and reuses a re-hashed staging payload on resume, without overwriting.
- No longer treats rounded provider sizes as exact and blocks Intellivision/X68000 on their complete firmware sets.
- Reports HTML/IPF/nested-7z payloads, wrong Neo Geo classifications and missing system dependencies to GameSourceHub.

## 0.10.0-alpha.107 — GameSourceHub 0.1.282 acquisition (14 November 2026)
- Fixes "With candidate version": the Store now sends `has_candidates=true&available_only=false` and keeps the strict certified journey separate.
- Consumes `gameAcquisition` v1 without confusing provider permission, unknown hash and technical validation.
- Adds an explicit source/artefact selection, fresh consent, an exact HTTPS target and a confirmation bound to the current preflight.
- Computes the local SHA-256, inspects ZIP/7z with member/size limits and extracts a single compatible content before the transactional import.
- Shows separately permission, server certification, resolution, integrity expectations and system dependencies to prepare locally.

## 0.10.0-alpha.106 — EmuDeck games and Flatpak lifecycle (14 November 2026)
- Adds to the test machine matrix eight real free games from EmuDeck's public catalogue: GBC, Mega Drive, Master System and Game Gear.
- Validates their eight launches by ROMDeck plus two NES games really installed from GameSourceHub, all active after three seconds with status 0.
- Validates PicoDrive and Genesis Plus GX on real games, besides the already working Mesen profile.
- Now binds every Flatpak launch to its parent with `--die-with-parent`, so stopping the ROMDeck unit no longer leaves the emulation sandbox running.
- Replays the fix on RetroArch, Cemu, Ryubing and PCSX2 and confirms zero leftover processes without resorting to `flatpak kill`.

## 0.10.0-alpha.105 — audit of every page and emulator matrix (14 November 2026)
- Separates the searches and filters of Library, Discover and Systems so one page no longer silently changes another.
- Fixes D-pad input in the side navigation, the real target of Steam Input events and scrolling back to the top of each page.
- Makes the Downloads and Systems views denser: task filters, system search and a real grid/detail switch with no off-screen content.
- Adds Settings section shortcuts, makes fields 52 px everywhere and limits Home to three visible resumes.
- Replays the 32 games present in the test machine library over 21 systems: 28 stay active at three seconds and 4 small fixtures end cleanly with status 0.
- Confirms in particular Wii, Wii U, Switch, PS2 and PS3, then stops all the targeted units and emulation processes.

## 0.10.0-alpha.104 — Discover and GameSourceHub pages redesigned (14 November 2026)
- Rebuilds Discover with a context bar, named filter groups, an active counter and a global reset.
- Collapses regions, languages, sources, genres and sorting by default, bringing the initial panel from 893 px down to 367 px on the test machine.
- Strengthens the hierarchy of main and dangerous actions while correctly neutralising their rendering when they are unavailable.
- Replaces the linear Store page with a cover/content hero, a stable back bar and more readable version cards.
- Validates at 1280×800 no horizontal overflow, 52 px actions and the real return with the controller with focus restored.

## 0.10.0-alpha.103 — controller ergonomics and Steam safe area (14 November 2026)
- Measures the real height of Steam's header and shifts the ROMDeck route to prevent any overlap of the Back button at 800p as at other sizes.
- Gives the Back button a dedicated, readable and stable action, without relying on Steam's generated CSS classes.
- Makes every action target 52 px and enlarges the compact controller assignment arrows to 48 px.
- Prevents disabled actions of horizontal filters from being squeezed or stretched by Steam's Focusable container.
- Fixes the Resume cards that overflowed by 12 px because of the native Decky container's box model.
- Checks on the test machine Home, Library, Discover, Downloads, Systems and Settings with no horizontal overflow or undersized action.

## 0.10.0-alpha.102 — full VM library and honest Switch catalogue (14 November 2026)
- Replays the 32/32 entries present on the test machine, covering 21/21 systems and every adapter already installed, with active units, status 0 and no leftover process.
- Validates real D-pad/A navigation between Downloads, Systems and Settings with consistent focus and active page.
- Recovers cleanly from a CEF freeze through a requested full restart, lets Steam finish its update, then checks that Decky and ROMDeck are back.
- Confirms GameSourceHub 0.1.279: 34 Switch pages viewable but 0 `available_only` results, consistent with the currently non-installable preflights.

## 0.10.0-alpha.101 — GameSourceHub Switch audit and big validation pass (14 November 2026)
- Adopts and checks the current GameSourceHub 0.1.276 contract with the `source` and `genre` filters, snapshot revision and Ryubing context.
- Exhaustively checks the 34 Switch games returned by `available_only=true`: none yet provides a certified direct payload or an exact firmware dependency, so no fake download is triggered.
- Documents for GameSourceHub the fields required for a real retail test: bounded URL/redirects, name, size, SHA-256, NSP/XCI representation, version and compatible firmware.
- Replays a large local and test machine matrix before release, then produces the verified source and Decky plugin archives separately.

## 0.10.0-alpha.100 — ScummVM, DOSBox and a streamlined repository (14 November 2026)
- Fixes the launch of ScummVM manifests: a bounded ASCII target is extracted from the `.scummvm`, then launched with its explicit data folder, on the direct path as through Steam.
- Really validates *Beneath a Steel Sky* and *Flight of the Amazon Queen* with ScummVM, and Four in a Row with DOSBox Staging, all active for six seconds with status 0 before a targeted stop.
- Brings the test machine campaign to 25 distinct games, 21 systems and 17 of the 18 detected emulators; xemu stays the only one not launched, for lack of a complete legal Xbox set.
- Prevents a ScummVM game's internal data, such as `sky.dsk`, from being inventoried as a second game of another console.
- Groups internal onboarding under `docs/development/` and fixes every reference, to lighten the public root without moving the project's standard files.

## 0.10.0-alpha.99 — public repository and GameSourceHub Switch keys (14 November 2026)
- Turns the source folder into a publishable repository with a logo, user README, installation guide, security policy, contributing guide and GitHub/Gitea templates.
- Adds the transparent logo to the source and Decky archives and checks it is present at packaging.
- Adopts the `keyfile_archive` candidates allowed by GameSourceHub for Switch, even when the catalogue does not yet certify size and SHA-256.
- Selects only the most recent, unambiguous semantic version, then bounds and inspects the archive before extracting the single `prod.keys`.
- Validates the private structure locally without logging any value, refuses links, traversals, duplicates, large archives and any existing overwrite.
- Accepts Switch firmware `.nca` and `.cnmt.nca` entries with exact content names; validates on the test machine GameSourceHub's keys and firmware 22.5.0, then Ryubing launching `spacenx.nro`.

## 0.10.0-alpha.98 — GameSourceHub PS2/Switch acquisition (13 November 2026)
- Separates provider permission from technical certification and adopts the GameSourceHub 0.1.273 contract.
- Accepts an allowed PS2/Switch candidate with expected size and SHA-256 without claiming that the server has already validated the bytes or the runtime.
- Downloads into bounded HTTPS staging, checks size/hash/structure locally, then delegates to alpha.97's transactional PCSX2 or Ryubing adapter.
- Keeps the `prod.keys` requirement before a Switch firmware and only announces readiness after local validation.

## 0.10.0-alpha.97 — PCSX2 and Ryubing imports (13 November 2026)
- Adds transactional adapters for user dumps of the PCSX2 BIOS, Ryubing `prod.keys` and Switch firmware archives.
- Resolves only exact Flatpak destinations and refuses symlinks, files outside allowed folders, size/hash drift and silent overwriting.
- Validates the `RESET`/`ROMVER` structure of PS2 BIOS and the private structure of `prod.keys` without logging its values.
- Requires valid keys, the archive hash and a bounded NCA set before firmware; a previous version is backed up by atomic rename.

## 0.10.0-alpha.96 — GameSourceHub Libretro cores (13 November 2026)
- Adopts GameSourceHub 0.1.272's `gamesourcehub-libretro-cores-v1` contract for nine verified x86_64 cores.
- Adds the controller journey catalogue → preview → consent → download → safe extraction → local detection.
- Checks size and SHA-256 of the archive and the file, single ZIP entry, compatible ELF, Libretro symbols, libraries and symbol versions before an atomic publication without overwriting.
- Explicitly keeps the runtime uncertified until a real game launch and records the installed hash without exposing a private path to the frontend.

## 0.10.0-alpha.95 — GameSourceHub preparation contract (13 November 2026)
- Adopts GameSourceHub 0.1.272's contract for preparing/importing system assets without confusing acquisition permission, payload verification and local runtime validation.
- Adds the `decryption_keys` and `support_files` catalogues to the Systems screen, reachable with the controller even if the old `contentTypes` display list does not expose them yet.
- Projects, with bounds, the import protocol, the logical destination, the hashes, the keys→firmware order and the adapter/runtime obligations.
- Keeps the closed refusal: a provider plan triggers no proprietary download and does not make the asset installable as long as the ROMDeck adapter, the destination and local readiness are not certified.

## 0.10.0-alpha.94 — choosing the RetroArch core per system (13 November 2026)
- Adds to the Systems screen a controller-friendly inventory of installed, compatible RetroArch cores.
- Lets you explicitly choose a system core before downloading a Store game, especially when several cores are present.
- Never exposes the core's private path to the frontend and refuses missing, incompatible or unverified cores.
- Protects already prepared controller profiles: they must be restored before a system core change.

## 0.10.0-alpha.93 — single RetroArch core configured automatically (13 November 2026)
- Configures RetroArch automatically at system level when a single installed, compatible and verified core exists for the platform.
- Keeps the manual choice if no core or several compatible cores are present, without replacing an existing configuration.
- Passes to the GameSourceHub preflight the exact `libretro:<core>` identity instead of the fake generic `retroarch` adapter.
- Unblocks in particular the local Lynx/Handy, Amiga/PUAE, Amstrad CPC/Caprice32 and WonderSwan/Beetle WonderSwan profiles on the test machine.
- Re-validates GameSourceHub 0.1.269 on ten historical platforms without creating a download from an incomplete artefact.

## 0.10.0-alpha.92 — detecting imported Ryubing keys (13 November 2026)
- Recognises read-only a `prod.keys` already imported in the three exact Ryubing/Ryujinx Flatpak or native locations, without letting the generic inventory walk application data.
- The Switch game then becomes launchable but not certified, until GameSourceHub provides the exact compatibility of the keys and firmware with that game.
- Keeps an explicit block if only `title.keys` is present: it never replaces `prod.keys`.
- Also refuses the false positive of a `prod.keys` left only in the generic BIOS folder: Ryubing must really be able to read it in its own system folder.
- Distinguishes the Ryubing firmware really installed in `Contents/registered`: not required for an NRO, present but not certified for a retail game, or requirement still unknown without a provider selection.
- Turns an HTTP 502/timeout unavailability of the GameSourceHub preflight into a blocked, retryable preview instead of a Decky RPC exception.

## 0.10.0-alpha.91 — micro-computers in the Store and new launches (13 November 2026)
- Includes Amiga, Commodore, CPC, ZX Spectrum, PC-98, X68000, Atari ST/8-bit and the other historical computers in Discover; only native PC, DOS and ScummVM games stay excluded.
- Adds `.3dsx` and `.elf` homebrew executables to the Nintendo 3DS profile.
- Validates more real launches on Nintendo DS, Nintendo 3DS, Dreamcast, Nintendo 64, PSP and Wii with verified public fixtures.
- Documents the Gopher64 crash observed on the test machine and the explicit, per-game fallback to Mupen64Plus-Next for N64.
- Validates Cemu with a public Wii U RPX and documents Ryubing's correct refusal before loading an NRO without `prod.keys`; also reports the Cemu vocabulary and Switch firmware inconsistencies observed on GameSourceHub 0.1.267.

## 0.10.0-alpha.90 — extended EmuDeck matrix (13 November 2026)
- Extends the direct Wii, Wii U, Switch, Xbox 360, Jaguar and Lynx formats following EmuDeck's compatibility sheet.
- Adds 21 major RetroArch/EmuDeck families to the registry, including Amiga, Commodore 16/64/VIC-20, Amstrad CPC, WonderSwan, Virtual Boy, Sega CD/32X, PC Engine CD, Neo Geo Pocket, Intellivision, ZX Spectrum, PC-98 and X68000.
- Lets you install RetroArch from its exact Flathub package while keeping the explicit, verified per-game core choice.
- Refuses RetroArch cores built for another CPU architecture instead of presenting them as launchable.
- Fixes Atari Lynx: `lynxboot.img` is now a blocking requirement instead of a false "BIOS not required".
- Adds BigPEmu to the Jaguar contract and the controller diagnostic without inventing an automatic installer.

## 0.10.0-alpha.89 — adopting GameSourceHub 0.1.265 (13 November 2026)
- Adds an on-click resolver for a catalogue site: v2 capabilities re-read, exact source/mode/URL contract, bounded same-origin POST, no cookie sent and no download before `download_ready=true`.
- Keeps the `browser_required`/`interactive_required` results as visible blocks instead of turning them into a ready link or looping automatically.
- Re-validates the resolved target just before the task and binds the confirmation to the source intent rather than to an ephemeral signed URL; only the exact hosts of the fresh target are passed to the downloader.
- Consumes the `systemAssetAlternativeGroups` groups, exposes their cardinality and refuses to pick a BIOS arbitrarily among the 105 DuckStation variants observed.
- Now also passes `emulator_version` in the system preflight context and shows the format/source file labels of the variants.

## 0.10.0-alpha.88 — GameSourceHub dumps first (13 November 2026)
- Puts any GameSourceHub asset that is really verified, downloadable and installable before the official/free fallbacks.
- Does not confuse GameSourceHub/RetroBIOS metadata references with available dumps: they stay after the usable fallback and trigger no download.
- Re-validates GameSourceHub 0.1.264: PS2, PS3 and Switch still provide no automatically installable system asset in the answers observed; Sony's official PS3 firmware 4.93 remains the only official fallback tested end to end.
- Passes to the provider the need to certify local dumps per payload, and each emulator's own import protocol.

## 0.10.0-alpha.87 — official PS3 firmware and real RPCS3 readiness (13 November 2026)
- Validates Sony's official PS3 firmware 4.93 (206,197,916 bytes, SHA-256 `158471fd834f8ea8036136b6aab43cd86c7ba73d79ca30e0af3c0fe0001cf365`) then its installation in RPCS3 on the test machine.
- Recognises the `dev_flash` really installed by RPCS3 instead of requiring a copy of the PUP to stay in the BIOS folder; this state is launchable but stays uncertified by a persistent ROMDeck manifest.
- Fixes the RPCS3 Flatpak font probe for its real path `/usr/share/fonts/dejavu/DejaVuSans.ttf`.
- Still does not turn RetroBIOS fingerprints into download sources: they are used to identify and check user imports.

## 0.10.0-alpha.86 — free PS1 OpenBIOS and real firmware audit (13 November 2026)
- Adds PCSX-Redux OpenBIOS 20241206 as a free MIT PS1 alternative, from the Libreboot release, with a fixed size and SHA-256 checked against the official SHA-512.
- Presents this asset before the indicative RetroBIOS variants, with explicit confirmation, bounded HTTPS download, staging, fingerprint check, atomic placement and no overwriting.
- Records the manifest so DuckStation's readiness re-validates the file at every launch; the potentially lower compatibility than the Sony BIOS stays announced.
- Re-tests GameSourceHub 0.1.263: the PS2, PS3 and Switch assets observed stay non-installable (`content_verified=false`, `install_supported=false`, redistribution not established), so no proprietary byte is fetched.
- Validates on the test machine the download, fingerprint, installation, readiness and real launch of Tetrade PS1 with OpenBIOS; also fixes restoring controller focus after loading and previewing system assets.

## 0.10.0-alpha.85 — multi-console campaign and bounded GitHub redirect (13 November 2026)
- Validates the 34 consoles really exposed by GameSourceHub's facets up to the preflight: catalogue, page, release, platform alias and emulator selection.
- Really runs six ready local families (NES, GB, GBA, SNES, GameCube and Atari 2600) and confirms a living emulation process before a targeted stop.
- Completes the first full Store cycle on Thwaite NES v0.04: preflight, download, SHA-256, import, version, readiness and Mesen launch.
- Allows only the known `github.com` to `release-assets.githubusercontent.com` transition for GitHub release assets; no wildcard or other `githubusercontent.com` host is accepted.

## 0.10.0-alpha.84 — non-blocking legal metadata for games (13 November 2026)
- Removes acquisition, redistribution and licence from the technical conditions for installing and launching a GameSourceHub game.
- Keeps these values as page information only; their absence no longer produces a blocker or prevents an installation token.
- Keeps the checks needed for safe operation: game/platform identity, direct HTTPS artefact, compatible extension, size, SHA-256, payload, destination, emulator and required BIOS/firmware.
- Games already local undergo no remote licence check at launch.

## 0.10.0-alpha.83 — asset reinstall avoided before the network (13 November 2026)
- Detects in the preview that an identical certified BIOS/firmware is already present, from its exact size and SHA-256, then issues no token or download task.
- Distinguishes this case from a different file, which stays preserved and blocked before any network access with an explicit no-overwrite reason.
- Re-tests GameSourceHub 0.1.263 after a restart: the Gopher64/N64 and Stella/Atari 2600 contexts are now recognised; their observed commercial releases stay correctly refused for lack of certified rights, licence and integrity.

## 0.10.0-alpha.82 — first certified free system asset (13 November 2026)
- Consumes GameSourceHub 0.1.263's context vocabulary and passes to the system preflight the adapter, packaging and installed version really observed.
- Adds a strictly allow-listed non-graphical probe `mgba --version`, without shell, display environment or arbitrary querying of AppImage/AppDir.
- Lets the new free Cult of GBA BIOS be validated only in the certified native mGBA 0.10.5 context; any other context stays closed.
- Exposes and tests the boundary between provider certification, payload certification and local compatibility; no proprietary BIOS is involved.

## 0.10.0-alpha.81 — GameSourceHub 0.1.261 contract closed cleanly (13 November 2026)
- Normalises the provider identities `melonDS` to `melonds` and `dolphin-emu` to `dolphin`, while keeping the exact local IDs for launching and DeckLink.
- Distinguishes a real `catalog_revision_mismatch` from 409 context refusals; an emulator unknown to GameSourceHub becomes a readable blocked preview, not an RPC exception or a false snapshot change.
- Respects `systemAssetDependencySelectionCertified=false`: the 105 indicative PS1 BIOS variants are no longer preflighted as 105 simultaneous requirements. ROMDeck shows a single bounded provider block and installs nothing.
- Adds four regressions covering 409 conflicts, provider aliases, adapter comparison and uncertified dependency selection.

## 0.10.0-alpha.80 — EmuDeck packaging normalised for GameSourceHub (13 November 2026)
- Projects the precise local backends `emudeck-appdir` and `emudeck-appimage` to GameSourceHub's contract vocabulary `emudeck`, without losing their internal identity in ROMDeck or DeckLink.
- Avoids the HTTP 409 `system_packaging_context_unknown` that interrupted the preflight before rights, payload and dependencies were evaluated.
- Adds a dedicated regression on a detected Mesen AppDir; real test machine validation and multi-console matrix recorded separately.

## 0.10.0-alpha.79 — contextualised GameSourceHub 0.1.260 contract (13 November 2026)
- Adds server-side source and genre facets to Discover, in bounded pages and with controller focus restored; no incomplete filtering of only the visible cards.
- Pins each page of games to `catalog_revision`. A snapshot HTTP 409 cleanly reloads the current first page instead of mixing two revisions or silently falling back to a cache.
- Passes to the v2 preflight the game's identity, the revision, the adapter, the packaging and the verifiable installed emulator version.
- Consumes `requiredBySource` and the alternative groups of the new system contract: an indicative regional variant is no longer treated as a mandatory dependency; the exact dependency stays blocked if the destination, rights or compatibility are not certified.
- Turns structured HTTP 409 system answers into stable user reasons (`rights_not_verified`, `payload_unavailable`, compatibility, etc.) and keeps the console/emulator context in a task resume.
- Real 0.1.260 contract: SNES source+genre filters validated on 315 results; PS2 returns a required BIOS dependency and structured blockers, with no byte or installable token. Source gate: 335 tests, RPC 71/71, compileall, typecheck and build PASS.
- Alpha.79 deployed on the test machine: sources/genres navigation and selection of a catalogue site validated with the pad, PS2/direct BIOS preflight validated without exception or task, backend log empty, route and remote input restored.

## 0.10.0-alpha.78 — console-only Discover and self-refreshing RetroBIOS (13 November 2026)
- Discover no longer queries the catalogue until a supported console is chosen; the "All platforms" filter stays reserved for the local library.
- GameSourceHub facets are reduced to the console systems really recognised by ROMDeck. Windows, unsupported micro-computers, DOS and ScummVM can no longer appear in the console Store.
- RetroBIOS refreshes the requested profile automatically at most every ten minutes, keeps ETag/commit, uses `If-None-Match`, publishes the cache state and falls back to the last valid copy offline.
- An empty `systemAssetRequirements` list no longer bypasses the firmware requirement of complex consoles.
- Real test machine matrix: 15 candidate games on 15 platforms, 15 emulators correctly selected, but zero installable tokens because GameSourceHub 0.1.258 still omits certification, rights, licence, SHA-256 and/or a compatible artefact. No download was started.
- Source gate: 331 tests, RPC contract 71/71, compileall, typecheck, build, packaging and integrity PASS.
- Alpha.78 deployed and loaded on the test machine. Runtime: 34 consoles and 24,246 console games shown, Discover navigation validated with the pad, real RetroBIOS cache `updated` then `fresh` on commit `9d8dcb1634f5`, and PS2 preflight correctly blocked on the empty BIOS/firmware declaration.

## 0.10.0-alpha.77 — Store requirements installed in a single operation (13 November 2026)
- A game's preflight now binds the emulator really selected, the exact BIOS/firmware requirements and the game's artefact in the same confirmation.
- A missing emulator is installed from the allow-listed Flathub AppID then configured before the game; a compatible engine already present is reused without a concurrent installation.
- Freely redistributable system files are only installed if GameSourceHub provides certified consent, licence, size, SHA-256, emulator compatibility and destination.
- Consoles with mandatory firmware are refused if the game's preflight omits `systemAssetRequirements`; a dependency tied to another console or another emulator is refused too.
- Proprietary BIOS, firmware and keys stay as verified user dump imports: RetroBIOS only provides metadata and is not a permission to download the bytes.
- Source gate: 329 tests, RPC contract 71/71, compileall, typecheck, build, packaging and integrity PASS. Test machine loads alpha.77; GameSourceHub 0.1.258 does not yet provide any game with this complete positive contract, so no real game or BIOS was acquired.

## 0.10.0-alpha.76 — safe RetroBIOS fallback and DOSBox Staging (13 November 2026)
- Queries the RetroBIOS metadata API when GameSourceHub provides no BIOS/firmware requirement for the requested system.
- Never exposes repository paths as downloads: RetroBIOS states that its metadata is MIT but that no licence is granted on third-party BIOS, firmware, keys or ROMs.
- Therefore shows names, requirements, sizes and fingerprints as a diagnostic aid only; download and copy stay closed as long as GameSourceHub does not certify redistribution, compatibility and adapter destination.
- Adds DOSBox Staging `io.github.dosbox-staging` to the allow-listed Flathub installation with the documented profile `--fullscreen --conf {rom}`.
- Removes the fake direct launch of DOS ZIPs: only `.conf` launchers are now automatically classified as launchable DOS content.
- The needs on the GameSourceHub side and the RetroBIOS legal boundary are passed on through the PC-only bridge; no extra BIOS, firmware, key or game was downloaded.
- Test machine detects 17 emulators after installing DOSBox Staging 0.83.0. Final gate: 323 tests, RPC contract 71/71, compileall, typecheck and build PASS; alpha.76 deployed, not released.

## 0.10.0-alpha.75 — emulator matrix and N64/Gopher64 (13 November 2026)
- Checks the GameSourceHub 0.1.257 catalogue on 22 platforms: `available_only` cards stay syntactic candidates, not attested installable content.
- Refuses the current preflight of the NES `240p Test Suite` and of a commercial PSP game when rights, licence, SHA-256, size or payload are not certified; no new content is downloaded.
- Installs melonDS, Azahar, Cemu, Flycast, PCSX2 and ScummVM on the test machine from the allow-listed Flathub AppIDs, then checks their direct profiles.
- Adds Gopher64 as the preferred N64 engine: Flatpak `io.github.gopher64.gopher64`, direct full-screen launch, documented P1 Xbox/Steam Input profile and an honest warning for multiplayer assignment.
- Migrates only the exact ROMDeck Gopher64 profiles without full screen and the old owned PCSX2 fixture to the current Flatpak profiles.
- Test machine now exposes 16 detected emulators. The Steam NES/GBA/Atari/GameCube and direct GB/SNES launches created the expected processes; the Gamescope capture stays black and does not prove rendering.
- Final gate: 318 tests, RPC contract 71/71, compileall, typecheck and build PASS. Development build deployed on the test machine, not released.

## 0.10.0-alpha.74 — controller-first nested confirmations (13 November 2026)
- B now cancels the deepest preview before closing a page: Store, emulator installation/update, RetroBIOS, BIOS/firmware import, save restore and uninstall.
- Each preview also has a visible, focusable cancel action; focus goes back to the button that created the preview.
- Only one Store or system preview stays active at a time, to avoid several concurrent confirmation tokens in a console interface.
- A cancellation clears the now stale confirmation message without modifying any file or consuming the backend token.
- Publication confirmed: commit `75286da572b07b360ea3fbd938a06a45fa5faeed`, tag `v0.10.0-alpha.74`, five public assets verified.

## 0.10.0-alpha.73 — the whole journey with the controller (13 November 2026)
- Adds the Decky folder pickers for ROMs, the installation destination, BIOS/firmware and saves.
- Adds file pickers for emulator executables and BIOS/firmware user imports; text fields stay an advanced mode usable with Steam's virtual keyboard.
- Lets you clear each text field with a focusable control without opening a keyboard.
- Gives B a hierarchical behaviour: cancel a confirmation, close a page or come back from a system's configuration before leaving ROMDeck, with focus restored.
- Hides the systems grid during their configuration and exposes a visible back button.
- Treats cancelling a picker as a normal action, restores the original button and also restores the side navigation after an error is closed.
- Test machine: virtual keyboard, Decky folder/file pickers, returns from game/system pages and exact focus validated with the controller only; no setting or path was modified during these checks.
- Final gate: 314 tests, RPC contract 71/71, compileall, typecheck, build, packaging and archive integrity PASS.

## 0.10.0-alpha.72 — IGDB gallery navigable with the controller (13 November 2026)
- Turns same-origin GameSourceHub screenshots into focusable controls rather than decorative images.
- Opens a bounded enlarged view, closes with B/Escape or the visible button and gives focus back to the original screenshot.
- Keeps the six-screenshot limit, lazy loading and asynchronous decoding.
- Test machine validation found and fixed the HTML buttons Steam skipped with the D-pad and the focus loss on return; the real page `James Bond 007: Agent Under Fire` exposes five screenshots, the preview fits in 1200×637 at 1280×800 and B gives focus back to the first screenshot.
- Final gate: 311 tests, RPC 71/71, compileall, typecheck and build PASS.

## 0.10.0-alpha.71 — offline state per Store page (13 November 2026)
- Propagates the results page's `offline_cached` and `stale` state up to the interface, instead of relying on the bootstrap alone.
- Shows an explicit controller-friendly warning and recalls that an installation always requires a fresh network preflight.
- Checks that a filtered page taken from the cache keeps exactly its criteria and sorting.
- Gate: 310 tests, RPC 71/71, compileall, typecheck and build PASS. Test machine online: 24 cards, exact fresh status and no false offline warning.

## 0.10.0-alpha.70 — Store filters attested end to end (13 November 2026)
- Refuses to send a filter or sort not announced in the ROM Discovery bootstrap.
- Checks that each GameSourceHub page returns exactly the requested platform, region, language, availability and sorting.
- Closes the case where the interface would show an active tick while an old server had silently ignored the criterion.
- Gate: 308 tests, RPC 71/71, compileall, typecheck and build PASS. Test machine: SNES + USA + FR + candidates + variants attested, 27 results and order 5/4/3 versions.

## 0.10.0-alpha.69 — Store filter for candidate versions (13 November 2026)
- Adds the server filter `available_only` announced by GameSourceHub, combinable with search, platform, region, language and sorting.
- The label deliberately stays "candidate version": no page is declared installable before the rights/licence/size/hash/payload preflight.
- Resets pagination when it is turned on and explains the limit directly in the controller interface.
- Gate: 307 tests, RPC 71/71, compileall, typecheck and build PASS. Test machine: 36,926 candidate results against 36,955 pages in total, 24 cards and zero overlap over 75 controls.

## 0.10.0-alpha.68 — attested Store sorting (13 November 2026)
- Adds the three server sorts announced by GameSourceHub: title A–Z, title Z–A and number of versions.
- Passes the sort with search, platform, region, language and pagination; no sort limited to the visible cards only.
- Refuses any non-allow-listed sort identifier on the backend client side.
- Gate: 306 tests, RPC 71/71, compileall, typecheck and build PASS. Test machine: real `variants` sort on SNES/USA/FR, 27 results, first cards at 5, 4 then 3 versions.

## 0.10.0-alpha.67 — controller-first region/language filters (13 November 2026)
- Passes GameSourceHub's official `region` and `language` filters through to the real paginated request, without approximate client-side filtering.
- Shows the 18 regions and 20 languages announced by GameSourceHub in bounded groups of eight choices.
- Resets the games page when a filter changes and keeps platform, region and language in the same server request.
- Actively restores Steam focus on the first choice after each platform, region or language page.
- Source gate: 305 tests, RPC contract 71/71, compileall, typecheck and build PASS.
- Test machine: 18 real regions and 20 languages, Europe + EN filter at 2,343 results, 24 cards, 15 covers, zero overlap over 71 controls and focus restored on Italy after pagination.

## 0.10.0-alpha.66 — bounded multi-console Store filter (13 November 2026)
- Checks the client against the real GameSourceHub 0.1.256 Store: 36,955 games, 45,339 versions, 131 platforms and 20,842 covers.
- No longer shows the 131 facets in a single row of controls; at most twelve consoles are rendered at a time.
- Keeps access to every platform through previous/next pages and shows the current range and the active filter.
- The game catalogue stays paginated at 24 cards; no global loading is added.
- Source gate: 304 tests, RPC contract 71/71, compileall, typecheck and build PASS.
- Test machine: pages 1/2 out of 131 consoles, Atari 2600 filter at 698 results, 24 cards, 16 covers rendered and zero overlap over 52 visible controls.

## 0.10.0-alpha.65 — atomic storage configuration (13 November 2026)
- Replaces the four successive frontend writes with a single backend RPC.
- Rediscovers and re-validates the candidate at confirmation time so a volume removed between display and click is refused.
- Validates every setting before mutation, writes them in a single atomic replacement and restores the in-memory state if the write fails.
- Serialises concurrent configuration saves and cleans up the temporary file if the final swap fails.
- Source gate: 303 tests, RPC contract 71/71, compileall, typecheck and build PASS.
- Test machine: vanished candidate refused without any change to the settings; installed bridge checked at 71/71 methods, zero missing or unused method.

## 0.10.0-alpha.64 — visual storage choice (13 November 2026)
- Detects read-only the `Emulation/roms` layouts already present in the home and on really mounted external volumes.
- Adds to Settings cards selectable with the controller to configure ROMs and the installation destination without typing a path.
- Takes BIOS and saves automatically only when the matching folders exist; no folder is created silently.
- Bounds detection to 128 mounts and 16 candidates, deduplicates paths and refuses leftover offline folders.
- Source gate: 300 tests, RPC 70/70, compileall, typecheck and build PASS.
- Test machine: empty state, appearance/disappearance of an internal fixture, active button and 24 controls without overlap validated; fixture removed without modifying the configuration.

## 0.10.0-alpha.63 — guided state of every location (13 November 2026)
- Distinguishes in the interactive health the installation root, ROMs, BIOS/firmware and saves, each with its available/offline state.
- Shows under each setting a readable, controller-first explanation of the blocked operations, instead of waiting for an error at download, RetroBIOS or snapshot time.
- Keeps the exported diagnostic private: only booleans and counters are included, never the configured paths.
- Reuses the same bounded snapshot of `/proc/mounts` to avoid contradictory results during one health call.
- Source gate: 297 tests, RPC 70/70, compileall, typecheck and build PASS.
- Test machine: alpha.63 loaded, available destination shown in Settings and 22 visible controls without overlap at 1280×800.


## 0.10.0-alpha.62 — external storage really present (13 November 2026)
- Reads a single bounded mount table and distinguishes an active volume from an old empty folder left on the system root.
- Covers SteamOS microSD, `/run/media/<user>/<volume>`, CachyOS `/mnt` and Bazzite/Fedora Atomic `/var/mnt`.
- Refuses scan, import, Store, BIOS/RetroBIOS and saves as long as the configured external storage is not really mounted, without marking games missing or deleting data.
- Shows an explicit "storage offline" state in Settings and disables the scan until the volume comes back.
- Source gate: 296 tests, RPC 70/70, compileall, typecheck and build PASS.

## 0.10.0-alpha.61 — safe storage on SteamOS/Bazzite/CachyOS (13 November 2026)
- Refuses as ROMDeck roots the system root, a whole home, a Steam/Flatpak tree, a container or the exact root of a mounted volume.
- Accepts the usual EmuDeck sub-folders on internal storage, SteamOS microSD, CachyOS external disk and the Fedora Atomic/Bazzite aliases `/var/home` and `/var/mnt`.
- Re-checks resolved paths at import and Store preflight time so a symbolic link cannot redirect an apparently safe destination to the system.
- Also applies the protection to old settings during ROM scans, BIOS inventories, save snapshots, RetroBIOS installations and replacement recovery.
- Final alpha.61 gate: 292 tests, RPC 70/70, compileall, typecheck, build, packaging and integrity of both ZIPs PASS.

## 0.10.0-alpha.60 — resuming a game that was really launched (13 November 2026)
- Adds a strictly local launch history: date of the last launch and a counter per game, with no export to GameSourceHub or DeckLink.
- Records a direct launch only after the process was created successfully, and a Game Mode launch only after Steam accepted it.
- Replaces the fake generic "Resume" block with the games really launched last, with cover, official title and direct controller access to the page and the pre-launch wizard.
- Gives first controller focus to the game to resume when there is a history; without history, Home explains when this section will be filled.
- Migrates schema 13 to 14 with a prior `backup-v13` backup, neutral values and a bounded index on the last activity.

## 0.10.0-alpha.59 — GameSourceHub constraints bound to the installation (13 November 2026)
- Consumes the exact `launcher`, `mod`, `patch` and `online` constraints declared by the GameSourceHub preflight, without inferring a version from a title or a file name.
- Requires for each constraint a component, an exact version, a source and a `block`/`warn` policy; an incomplete declaration closes the installation before the download.
- Binds the normalised list to the confirmation token and shows it in the controller-first preflight before the Install action.
- After a successful installation, transactionally replaces only the constraints owned by GameSourceHub; the user's manual requirements are preserved.
- The same result then feeds readiness, the page, the pre-launch wizard, direct launch, standalone Steam and DeckLink.

## 0.10.0-alpha.58 — bounded multi-console GameSourceHub preflight (13 November 2026)
- Explicitly normalises only the known provider identifiers that differ from ROMDeck/EmuDeck IDs: `gamecube→gc`, `mastersystem→sms` and `gamegear→gg`.
- A candidate commercial GameCube release now reaches the preflight and shows missing rights, licence, size, SHA-256 and payload instead of a technical `Python Exception` window.
- Unknown platforms stay refused without inference from their label; destination and comparison always use the canonical ROMDeck ID.
- Source gate: 280 tests, RPC 68/68, compileall, typecheck and build PASS.

## 0.10.0-alpha.57 — explicit removal of a managed Steam shortcut (13 November 2026)
- Adds to the local page a distinct controller-first action to remove only the Steam shortcut owned by ROMDeck, without uninstalling the game.
- Requires a second confirmation in a modal, focus trapping, B/Escape cancellation and focus restoration.
- Only deletes the local mapping after Steam confirms the exact AppID is gone; an external, changed or inconsistent mapping is refused.
- Only clears ROMDeck's artwork signatures for that AppID after a confirmed removal; ROM, saves, BIOS, firmware and profiles stay intact.
- Source gate: 279 tests, RPC 68/68, compileall, typecheck and build PASS. Test machine validation recorded in the test notes.

## 0.10.0-alpha.56 — RetroArch cores on external EmuDeck storage (13 November 2026)
- Fixes the contradiction that discovered an external EmuDeck `emulationPath` and then rejected its cores because they were outside the home.
- Allows only `tools/retroarch/cores` and `tools/RetroArch/cores` contained in the `tools` root from the validated `settings.sh`; a symlink leaving that root stays refused.
- Keeps name/system validation, player ownership, regular file, readability and shared ELF header.
- Adds a regression with an SD-card-like external layout and an escape attempt through a symlink.
- Source gate: 275 tests, RPC 67/67, compileall, typecheck and build PASS. Test machine: isolated external layout accepts Snes9x and refuses an mGBA core reached through an escaping symlink; temporary folder deleted automatically.

## 0.10.0-alpha.55 — exact version of Flatpak emulators for DeckLink (13 November 2026)
- Fills `emulatorVersion` from the exact Flatpak package and adds its verified revision/commit in `emulatorRevision`; if the marketing version is missing, the exact value `commit:<64 hex>` serves as fallback.
- Queries only an allow-listed AppID, as the author of the player's home, without shell, with a bounded environment and a three-second timeout.
- Caches the result for five minutes: repeated DeckLink polls start no Flatpak command.
- Rejects a version containing control characters and a non-hexadecimal commit; AppImage/AppDir/native honestly stay without a version rather than running a GUI with `--version`.
- Source gate: 274 tests, RPC 67/67, compileall, typecheck and build PASS. Test machine: Dolphin provides a 64-hex commit, projected exactly as a 71-character version; second call served from cache in 0 ms.

## 0.10.0-alpha.54 — richer emulator identity for DeckLink (13 November 2026)
- The DeckLink v2 provider contract now exposes the bounded backend (`native`, `flatpak`, `emudeck-appimage` or `emudeck-appdir`), the Flatpak AppID only if it belongs to ROMDeck's allow-list, and the RetroArch core only if it is known.
- No executable/core path, command argument or arbitrary value is passed on; existing v2 consumers keep the previous fields.
- Tests cover a native mGBA core and an mGBA Flatpak package, with an explicit check that no path leaks.
- GameSourceHub receives a separate structured request to publish source, version, licence and fingerprint of libretro cores before any automatic installation.
- Source gate: 271 tests, RPC 67/67, compileall, typecheck and build PASS. Test machine: real v2 contract on a Mesen Steam association, bounded backend and absence of private path checked after deploying alpha.54.

## 0.10.0-alpha.53 — explicit RetroArch cores per game (13 November 2026)
- Inventories without recursion the libretro cores really installed in RetroArch's user folders and the recognised EmuDeck layouts; only exact allow-listed names and regular, readable, user-owned shared ELF files are offered.
- The local page lets you choose the compatible core with the controller, never inferring it from the game's extension; the local path stays private.
- The resulting per-game profile is shared by readiness, direct launch, the Steam launcher, multi-controller preparation and DeckLink. Changing core first requires rolling back a prepared controller profile.
- A core that is deleted, unreadable, unknown, outside the system or replaced by a symbolic link now blocks cleanly before launch.
- After selection, focus goes back to "Use the console's choice", an active and logical action; it does not try to target the core's button, now disabled.
- Source gate: 269 tests, RPC 67/67, compileall, typecheck and build PASS.
- Test machine: real absence of RetroArch/core detected without false positive; isolated SNES fixture browsed with the D-pad, Snes9x chosen, post-selection focus, propagation to readiness/Steam and block after the core disappears checked, then fixture and remote input removed.

## 0.10.0-alpha.52 — consented Flatpak emulator updates (13 November 2026)
- Compares the commit of the installed user package with the current commit of the same allow-listed AppID on Flathub; no native/AppImage/EmuDeck binary is replaced implicitly.
- Adds a controller-first preview, a fresh single-use token, a confirmation, a cancellable/resumable task and a check of the commit really installed.
- Re-checks both commits just before the operation and the ROMDeck profile after the update; a drift or a non-allow-listed package closes the journey.
- Fixes focus lost after an "already up to date" result: the check button gets focus back at the Steam/Decky boundaries.
- Source gate: 265 tests, RPC 66/66, compileall, typecheck and build PASS.
- Test machine: six allow-listed Flatpaks (Dolphin, Ryubing, RPCS3, PPSSPP, xemu, Stella) really compared and already up to date; PS2 without a matching package refused cleanly, UI/focus validated with the D-pad without any change.

## 0.10.0-alpha.51 — save snapshots and restore with the controller (13 November 2026)
- Adds to each local page an explicit game ↔ save folder association among the configured roots and their direct folders only; no match is inferred from the title.
- Creates private, bounded ZIP snapshots, then restores only after a preview and a second controller-first confirmation.
- Before restoring, automatically captures the live state; extraction in staging, anti-traversal/symlink/encryption validation, fingerprint bound to the fresh token and atomic replacement with rollback.
- SQLite v12→v13 stores only the association after a full backup; removing the association deletes no file or snapshot.
- Source gate: 260 tests, RPC 64/64, compileall, typecheck and build PASS.
- Test machine: real isolated cycle snapshot→mutation→restore, pre-restore backup and schema 13 checked; 1280×800 panel reached with the D-pad, readable no-root state without overlap, remote input cleaned up.

## 0.10.0-alpha.50 — linked covers refreshed without bursts (13 November 2026)
- When an installed game linked to GameSourceHub is opened, refreshes only its public page if the local cache is more than six hours old.
- Puts back into the library the official title, the proxied cover, the IGDB identity and the enriched player metadata after installation, without forcing a visit to the Store first.
- Unlinked local games never contact the provider; an unavailability keeps the local page and a fresh page triggers no new call.
- The real 0.1.256 Store announces 20,842 covers: enriched entries such as several 007 games correctly expose their same-origin IGDB media, while `240p Test Suite` honestly stays without an image because no upstream data is provided.
- Source gate: 255 tests, RPC 59/59, compileall, typecheck, build, packaging and archive integrity PASS.
- Test machine: a stale temporary GBA link gets the official title and a real IGDB cover at the first call; the second is served locally by the TTL. Link and original catalogue row restored, no game data modified.

## 0.10.0-alpha.49 — exact versions all the way into Steam and confirmed update (13 November 2026)
- Closes the last compatibility bypass: the standalone launcher of Steam shortcuts re-reads the launcher/mod/patch/online constraints just before `exec`, compares the version as an exact opaque identity and blocks before any emulator if the policy requires it.
- A non-blocking warning stays launchable but is notified; block and warning record a bounded state with installed version/provenance, required version/source, component and policy for the Game Mode diagnostic.
- The update journey shows the official version, release and asset, then opens a controller-first confirmation; installation requires the fresh token from the check, expires after one hour, validates SHA-256/manifest and keeps the rollback.
- Reloading the plugin stays explicit after the swap so as not to interrupt Steam/Decky silently.
- Source gate: 252 tests, RPC 58/58, compileall, typecheck, build, packaging and archive integrity PASS.
- Test machine: the Steam launcher exits with code 78 before the emulator on a blocking constraint; the confirmation dialog opens with the pad with direct focus, two visible buttons and B back to the original action. Fixture, constraint and temporary state removed; remote input disabled.

## 0.10.0-alpha.48 — stable focus for the emulator choice (13 November 2026)
- Explicitly restores focus after the asynchronous re-render of a per-game choice: after selection, the back-to-console-profile button gets focus; after going back, the effective emulator's button gets it back.
- Retries at the 0/100/300/800/1200 ms marks to get through Steam's focus manager without a permanent loop.
- Final gate: 248 tests, RPC 58/58, compileall, typecheck, build and archives PASS. Test machine: both focus transitions are direct after an effective frontend reload; zero leftover override.

## 0.10.0-alpha.47 — emulator choice per game (13 November 2026)
- Adds an emulator profile specific to each game with an explicit fallback to the console's default choice.
- The resolved engine is shared by readiness, direct launch, the Steam launcher, the Steam preview, controller preparation and the DeckLink contract; no branch silently keeps the old global choice.
- The local page only offers emulators that are compatible, installed and have a bounded direct profile; the choice stays fully navigable with the controller.
- An already prepared controller configuration blocks an effective emulator change until it is restored, so no orphan profile is left.
- SQLite v11→v12 creates the dedicated table after a full backup; removing the per-game choice restores the console profile without deleting the emulator or its data.
- Final gate: 248 tests, RPC 58/58, compileall, typecheck, build, packaging and archives PASS. Test machine: migration, Switch choice/fallback with the pad and clean-up checked.

## 0.10.0-alpha.46 — complete transactional update (13 November 2026)
- Adds an effective update path only for the certified `whole_file_replace_v1` contract: single managed ROMDeck base, game/platform identity, pinned source, exact version and current SHA-256 must all match.
- The preflight additionally requires rights, licence, size, SHA-256 of the new payload, resulting version and an identical file name; any drift invalidates the confirmation.
- The download is checked, then goes through the existing journaled replacement: durable backup kept, atomic commit and recovery after a power cut.
- The interface distinguishes base installation and transactional update, shows the required base version and asks for an explicit "with backup" confirmation.
- DLC and native emulator imports stay closed: they need separate RPCS3/Ryubing/etc. adapters, not a generic replacement.
- Local gate: 241 tests, RPC contract 56/56, compileall, typecheck, build, packaging and archive integrity PASS; a base modified after the preview is refused without creating a job.
- Test machine: alpha.46 backend deployed; isolated transactional replacement, backup preserved, version `2.0` persisted and fixture clean-up validated.

## 0.10.0-alpha.45 — required version before launch and Store add-ons (13 November 2026)
- Reuses the exact compatibility result in the visual wizard just before launch: installed version, provenance, required version, source of the constraint, state and warning/block policy.
- An incompatible or unknown blocking constraint stays closed before any process and now shows the corrective action in this last controller-first step.
- Projects onto each Store release the bounded counter of separate updates/DLC provided by GameSourceHub, without copying the URLs or treating them as the base.
- Explains in the page why these add-ons are not installed automatically: the current provider contract still requires base identity/version, rights, integrity and a certified emulator adapter.
- The shared contract to be reused in GameDeck stays documented; ROMDeck does not modify the independent GameDeck copy from this workspace.
- Final gate: 238 tests, RPC contract 56/56, compileall, typecheck, build, packaging and archive integrity PASS.
- Test machine: alpha.45 loaded; the blocking launcher fixture shows in the pre-launch modal an unknown installed version, required version `999.0-test`, source, unknown state and block policy. Launch stays disabled, B restores focus. Fixture and pad removed, remote input disabled.

## 0.10.0-alpha.44 — visual Wii profiles (13 November 2026)
- Adds four explicit choices in the pre-launch wizard: emulated Wiimote, Wiimote + Nunchuk, Wii Classic Controller and GameCube controllers.
- The Dolphin layer is only passed as session arguments: Wiimote sources/GameCube ports, SDL devices, buttons, pointer, extension and player order. No user `WiimoteNew.ini` is modified.
- Real motion, sensors and MotionPlus stay explicitly not automated; ROMDeck does not claim to replace them with a standard controller.
- Fixes the solo summary that used to hide the selected Wii or Switch type behind "Main port".
- Test machine: Dolphin Flatpak 2609a accepts the CLI layer; the four cards are visible without overlap at 1280×800 and browsed with the pad. The Nunchuk choice now shows its exact summary in solo. UI fixture and temporary Wii profile deleted, remote input disabled.
- Final gate: 237 tests, RPC contract 56/56, compileall, typecheck, build, packaging and archive integrity PASS.

## 0.10.0-alpha.43 — shareable per-game diagnostic (13 November 2026)
- Adds to each local page an explicit export of the game's diagnostic, fully usable with the controller.
- The JSON report attributes each block to ROMDeck, GameSourceHub, the emulator, the user or a launcher and includes readiness, exact version, controllers, Steam and the DeckLink v2 contract.
- Local paths, arguments, private titles and texts containing Unix/Windows paths are omitted or masked; the file is created with mode `0600` under the ROMDeck runtime.
- The interface confirms the report's name and the number of points to pass on without showing private data.
- The frontend/backend contract moves to 56 RPCs.
- Final gate: 235 tests, RPC contract 56/56, compileall, typecheck, build, packaging and archive integrity PASS.
- Test machine: real backend export of a blocked PS2 game, then export from the page with the controller only; mode `0600`, DeckLink v2 projection, privacy and visible feedback validated. Remote input was disabled after the check.

## 0.10.0-alpha.42 — resuming system installations (13 November 2026)
- Extends the persistent resume to Flathub emulator installations and certified redistributable BIOS/firmware.
- Only persists the system or the GameSourceHub need identifier; URL, local path, token, hash and destination are recomputed by a new preflight.
- Refuses hostile systems and identifiers, and any task still active, finished or already retried.
- A successful resume marks the source task `retried` under a lock to prevent double installations from repeated presses.
- The operations screen explains how local imports are handled and names the resume action according to Store, emulator or RetroBIOS.
- An HTTP refusal of the RetroBIOS preflight becomes a structured, readable block instead of a raw network exception.
- Final gate: 232 tests, RPC contract 55/55, compileall, typecheck, build, packaging and archive integrity PASS.

## 0.10.0-alpha.41 — transactional recovery after a power cut (13 November 2026)
- Journals and syncs to disk the replacement boundary before moving a game's old version.
- When the backend restarts, restores the original if the publication did not happen, or confirms the finished replacement without deleting the backup.
- Refuses corrupted journals, links and paths outside the root; Home exposes automatic recoveries and the cases that need manual intervention.
- Adds regressions for a cut between backup/commit, restart, commit already finished and a full disk before writing to staging.
- Fixes opening the route directly without focus: Home now receives initial focus, then the D-pad navigates normally.
- Final gate: 227 tests, RPC contract 55/55, compileall, typecheck, build, packaging and archive integrity PASS.

## 0.10.0-alpha.40 — attested Store preflight and two-step consent (13 November 2026)
- Replaces direct installation from a `candidate` release with a mandatory visual preview: acquisition, redistribution, licence, availability, content, size, SHA-256, version and destination.
- Refuses before any task is created any artefact whose rights, licence, network readiness or payload integrity are not attested by the current GameSourceHub preflight.
- The confirmation is bound to the game/platform/source identity, the catalogue revision, the URL, the size, the hash and the destination; any drift requires a new check.
- The download URL stays private to the backend. The download then requires the announced size and SHA-256, replaces no file and keeps resuming through a new preflight.
- GameSourceHub 0.1.256 was probed on a real commercial PSP game: the candidate is `syntax_only`, acquisition not verified, redistribution unknown, licence/hash/size missing; ROMDeck explains it and refuses it without downloading.
- The button's focus is restored after the asynchronous re-render from a class kept by Decky; the first attempt by `id`, replaced by `ButtonItem`, was rejected after runtime proof.
- Final gate: 222 tests, RPC contract 55/55, compileall, typecheck and build PASS. Test machine: 1280×800 rendering, media, focus, ten blockers and zero PSP tasks checked.

## 0.10.0-alpha.39 — guided RetroBIOS user import (13 November 2026)
- Adds a controller journey to select a user BIOS/firmware dump, check size and fingerprint against the GameSourceHub manifest, preview the destination, then confirm the copy.
- Sources are limited to Downloads/Documents/Desktop, removable media and configured ROM/BIOS folders; symbolic links, files outside the roots, unknown fingerprints and collisions are refused.
- The copy is transactional, cancellable and never overwrites. Readiness now distinguishes a certified import from a fingerprint that is recognised but not certified by the provider.
- SQLite v10→v11 backs up the state before adding the verification provenance of system assets.
- GameSourceHub 0.1.256 was re-validated on the test machine: the system catalogue answers, but remote automatic installation stays disabled by the server.
- Final gate: 220 tests, RPC contract 54/54, compileall, typecheck, build and archives PASS. Test machine: positive certified import/readiness, refusal of the real wrong hash, v11 migration and fixture clean-up checked.

## 0.10.0-alpha.38 — exact compatibility of game versions (13 November 2026)
- Adds a versioned registry for the constraints declared by a launcher, mod, patch or online mode: installed version, exact required version, origin, state and `block`/`warn` policy.
- The GameSourceHub preflight records the version only when it is explicitly provided; a local import honestly stays `unknown`.
- Readiness, direct launch, Steam creation/repair and DeckLink share the same result: an incompatible or unknown blocking constraint closes the launch before any process.
- The controller page shows all the compatibility details, and schema v9→v10 is backed up before migration.
- GameDeck stays preserved; the contract to be shared and the GameSourceHub provider need are documented.
- Final gate: 215 tests, RPC contract 52/52, compileall, typecheck, build, packaging and archive integrity PASS. Test machine: v10 migration/v9 backup, readiness/Steam block and clean-up of the validation constraint checked.

## 0.10.0-alpha.37 — guided controller identification (13 November 2026)
- The pre-launch wizard now offers "Identify controllers": each player presses A on their own pad, in the order P1…Pn.
- The active index really exposed by Steam Input is matched against the known controllers, then assigned to the current player. A controller already assigned is swapped automatically, with no duplicate.
- Each validated player gets a distinct visual state. The state text is announced through `aria-live` and B immediately cancels the sequence without closing the rest of the configuration.
- If Steam no longer provides the active identity, ROMDeck invents no match: the test stops and the manual assignment arrows stay available.
- A manual change of the number, type or order resets the validations so a stale result is never kept.
- Identification is only offered to adapters able to apply the chosen order. Mesen and the other engines with automatic order stay explicitly flagged, without a false P1/P2 assignment.
- Focus hardened after a quick opening: several bounded attempts and a directional guard prevent a visible modal without an active control or a move behind the overlay.
- Test machine/Dolphin: two pads identified and really swapped (`P1→SDL 2`, `P2→SDL 1`), two visual validations and B cancellation confirmed with the controller; Mesen checked in honest automatic mode.
- Source gate: 208 tests, RPC contract 49/49, compileall, typecheck and build.

## 0.10.0-alpha.36 — consistent controllers wizard up to the launch (13 November 2026)
- The "Isolated ROMDeck profile" choice is now really applied before each launch, even with a single player and the standard type. The interface can no longer announce a profile it did not prepare.
- The launch button now waits for the complete controller plan; selecting a game very quickly can no longer open an empty overlay during the asynchronous loading.
- The wizard is presented as a readable console journey: players/ports, controller type when the emulator offers some, configuration mode, then a check before launch.
- The final label explicitly distinguishes "Save then launch" from "Launch without changes". In existing-configuration mode with several players, a warning recalls that ROMDeck cannot guarantee the emulator's ports.
- Frontend regression added for the one-player profile, the lock during loading and both launch modes.
- Test machine: alpha.36 loaded, NES/Mesen wizard checked at 1280×800 without overlap; mode navigation and B back to the original button validated with the controller. Source gate: 206 tests, RPC contract 49/49, compileall, typecheck and build.

## 0.10.0-alpha.35 — portable EmuDeck detection and stable focus (13 November 2026)
- Bounded, non-executing read of `~/.config/EmuDeck/settings.sh` to take the official paths `emulationPath`, `romsPath`, `biosPath` and `toolsPath`, including on external storage or an SD card.
- The parser refuses command substitutions, unknown variables, relative paths, an oversized file, an unexpected owner and a link leaving the EmuDeck folder; no user script is sourced.
- The historical locations `~/Emulation` and `~/Games/Emulation` stay deduplicated fallbacks, without hiding the official configuration.
- The Settings page shows each detected installation separately and lets you choose with the controller which one to adopt; it shows the presence of ROMs, BIOS and tools before writing any ROMDeck setting.
- Refreshing the detection and adopting a location restore focus after the asynchronous re-renders.
- Flatpak detection strengthened with the `app/<AppID>/current` deployment tree, besides command exports, for the typical user and system installations of SteamOS, Bazzite and CachyOS.
- Test machine Ubuntu: alpha.35 backend loaded, six Flatpak emulators and three native/AppDir engines found; Settings page at 1280×800 and refresh with the controller only validated. The three target distributions remain to be tested on hardware before global certification.
- Source gate: 205 tests, RPC contract 49/49, compileall, typecheck and build.

## 0.10.0-alpha.34 — visual and transactional Switch/Ryubing profiles (13 November 2026)
- Added the Ryubing 1.3.3/SDL2 writer: up to eight players, P1–P8 order chosen before launch, Pro Controller or a pair of Joy-Con.
- Enumeration of the SDL2 GUIDs really present, strict validation of the `Config.json` v70 schema, exact backup, exclusive ownership, drift detection and rollback of the controllers section without overwriting Ryubing's other runtime changes.
- Unrelated settings and the Handheld profile are preserved; uncertified Ryubing/SDL versions are explicitly refused.
- Bounded xemu walk fixed so it no longer materialises a full BIOS tree before the 4096-entry limit.
- The visual wizard can be opened and save a controller profile even if the launch stays blocked by missing firmware; it then shows the exact reason instead of hiding the configuration.
- 1280×800 navigation fixed: the platform bar scrolls in its own panel, the pre-launch window traps focus and the Pro Controller/Joy-Con choices stay reachable without reaching a button hidden behind the overlay.
- Test machine: two virtual Steam/SDL pads, swap, Pro Controller, pair of Joy-Con, Ryubing normalisation, rollback and focus return validated. No Switch gameplay claimed without authorised user `prod.keys`.
- Source gate: 200 tests, RPC contract 49/49, Python compilation, typecheck and build.

## 0.10.0-alpha.33 — Xbox/xemu profile and Switch/Ryubing migration (12 November 2026)
- The mandatory pre-launch screen now offers an explicit Xbox topology of up to four players for xemu, in the Steam/SDL order really handled by the emulator.
- ROMDeck creates an isolated `xemu.toml` per game: full screen, hidden cursor, updates disabled, SDL auto-binding and exact paths to the MCPX, flash ROM and Xbox disk provided by the user. No global xemu/EmuDeck setting is modified.
- The profile is fingerprinted, idempotent, integrated into the official `-config_path` command, inserted before the `-dvd_path` operand, and archived at rollback.
- Preparation refuses missing system files, non-guaranteed permutations and more than four players. For the xemu Flatpak, it also refuses a QCOW2 disk outside its writable folder rather than letting a console start and fail silently.
- The Switch package offered is now the maintained successor Ryubing `io.github.ryubing.Ryujinx`. The old Ryujinx ID stays detectable; only an exact ROMDeck profile or a Switch fixture owned by `validation-tools` migrates when Ryubing is installed. A user choice stays intact.
- The Ryubing profile uses its official `-f` option. Test machine validation of Ryubing 1.3.3 showed that its interface also blocks an NRO when `prod.keys` is missing; readiness now reflects this runtime requirement instead of wrongly announcing the homebrew as ready.
- The version exposed by the backend is resynchronised with the manifest: the diagnostic and the interface no longer stay stuck on the old alpha.28.
- No proprietary firmware, key, BIOS or game is downloaded by this change.
- Source gate: 195 tests, RPC contract 49/49, typecheck and build.

## 0.10.0-alpha.32 — Atari 2600 controller types before launch (12 November 2026)
- The pre-launch screen now offers Stella detection or an explicit choice between Atari joysticks, paddles and Driving controllers.
- Each choice exposes its real capacity and immediately adjusts the player selector: two joysticks/Driving or four paddles.
- ROMDeck applies the type with Stella's official `-bc` options in a launch layer isolated per game; no global Stella/EmuDeck file is modified.
- The manifest contains type, players and arguments, takes part in idempotence, refuses incompatible types or numbers and is removed by rollback.
- Stella Detection mode keeps the emulator's property database and internal analysis, in particular for games whose device is already known.
- Stella can be detected or installed with consent from its official allow-listed Flathub package, then automatically receives the verified direct launch profile.
- An `Applications/stella` link pointing back to ROMDeck's validation tools is no longer presented as a durable installation. The old owned profile only migrates to a real portable EmuDeck or the verified Flatpak; a custom profile stays intact.
- Multi-controller detection now correctly aggregates the Steam, CEF and browser views: an empty source no longer hides four controllers really seen by Steam Input, and names/ports are taken from `ControllerStore` when available.
- The 1280×800 modal shows the four Atari types on one line without overlap, stays scrollable and brings the launch button back into view when focus goes down with the controller.
- DeckLink 0.5.4 now keeps the type and order prepared by ROMDeck and fixes the same counter aggregation defect; the real test machine path exposes four controllers, `paddles`, `[0,1,2,3]`, Stella and a ready readiness.
- Source gate: 189 tests, RPC contract 49/49, typecheck and build.

## 0.10.0-alpha.31 — visual choice of the Wii controller type (12 November 2026)
- The mandatory pre-launch screen now shows the controller types really supported by the adapter and keeps the choice per game.
- For Wii, ROMDeck explicitly offers "GameCube controllers" only to games that officially accept this topology; the standard choice is refused so a fake Wiimote configuration is never presented.
- The Dolphin profile stays an isolated launch layer: it assigns up to four GameCube ports in the chosen Steam/SDL order and disables Wiimote sources for this session, without modifying the global Dolphin/EmuDeck profiles.
- Wiimotes, Nunchuk, classic controllers, sensors and motion stay deliberately not automated as long as their input contracts are not certified.
- The v8→v9 migration backs up the database before adding the controller type; DeckLink receives this bounded value with the order and the number of players.
- Source gate: 183 tests, RPC contract 49/49, typecheck and build.

## 0.10.0-alpha.30 — visual and persistent controller assignment (12 November 2026)
- The mandatory pre-launch screen lets you assign each detected controller to P1, P2, etc. with the controller only, with an automatic swap when a device already in use is chosen.
- The Steam/SDL order is kept per game in SQLite, then really written into the isolated RetroArch, RPCS3, PCSX2, Dolphin GameCube and DuckStation profiles; number of players, topology and order are part of the transactional idempotence.
- MesenCE honestly stays in automatic order: its autoconfiguration provides no stable device identity, so ROMDeck does not show a permutation it could not guarantee.
- The v7→v8 migration backs up the database before adding the controller order. Historical profiles get the natural order back without being silently rewritten.
- DeckLink receives the permutation capability and the prepared order in bounded form, without device name or private path.
- Assignment cards keep 42 px controls, a truncated label and a responsive grid to avoid any overlap at 720p.
- Test machine: `[1,0]` permutation with the controller, Dolphin launch through Steam, persistence after reopening and DeckLink projection checked; no pad or process left running.

## 0.10.0-alpha.29 — isolated DuckStation multi-controller profile (12 November 2026)
- DuckStation prepares two to eight SDL DualShocks in an `XDG_CONFIG_HOME` specific to the game, without modifying global settings, EmuDeck, memory cards or saves.
- The topology follows the official internal order of PlayStation ports: two direct ports, a Multitap on port 1 up to five players, then two Multitaps up to eight players.
- Persistent data folders stay shared with DuckStation and the BIOS uses the first folder configured by ROMDeck; only the isolated settings file is owned, fingerprinted and archived at rollback.
- PS1 `.exe` executables now explicitly use the official `-exe` operand, while disc images keep the positional launch.
- An old DuckStation choice owned by `validation-tools` migrates to the installed official AppDir; the `AppRun` path is kept to preserve the emulator's identity and avoid FUSE, without replacing a custom profile.
- The "Configure players" screen describes the PlayStation topology before launch and allows the certified DuckStation preparation.
- Validation scripts explicitly use `python3`; gate brought to 178 tests, RPC contract 49/49, typecheck and build.

## 0.10.0-alpha.28 — isolated Dolphin GameCube multi-controller profile (12 November 2026)
- Dolphin prepares two to four GameCube ports through its official `--config` layer, without modifying `Dolphin.ini`, `GCPadNew.ini`, EmuDeck, the NAND or the saves.
- The mappings follow the `SDL Gamepad.ini` profile shipped by Dolphin and assign the Steam/Xbox Virtual Gamepads in the observed SDL order.
- The command manifest owned by ROMDeck is fingerprinted, refuses drift and can be removed by rollback; the command line correctly keeps the `-e ROM` operand.
- The main launch creates a managed shortcut if needed, then goes through Steam: the game owns the Gamescope/Steam Input focus and the controllers no longer drive the library behind the emulator.
- The old Dolphin binaries from `validation-tools` only migrate to the installed official Flatpak; ordinary user profiles are not replaced.
- The profile disables Dolphin telemetry for the session and avoids its first-start dialog without opting the user in, with the official `Dolphin.*` CLI prefix.
- Wii stays explicitly not automated: Wiimotes, extensions and sensors need a separate writer.
- Full gate brought to 173 tests and RPC contract 49/49.

## 0.10.0-alpha.27 — controller preparation screen before launch (12 November 2026)
- "Play" now opens a mandatory visual step: number of players, detected controllers, ports and the proposed topology are readable before the emulator starts.
- The player explicitly chooses between an isolated ROMDeck profile and the existing configuration; uncertified writes stay disabled and point to the emulator's panel.
- The transactional preparation is applied just before launch for certified adapters and keeps their guarantees of backup, fingerprint, drift refusal and rollback.
- Back/B or Escape closes the screen and gives focus back to the launch button; every action stays reachable with the controller.
- DeckLink receives and keeps the bounded missing-firmware codes without leaking any path or sensitive detail; suite brought to 167 tests.

## 0.10.0-alpha.26 — mandatory firmware blocking before launch (12 November 2026)
- A missing required user firmware now blocks PS1, PS2, PS3, retail Switch, Xbox and the Atari families that depend on a system ROM.
- ROMDeck no longer opens PCSX2 to a black screen when no PS2 BIOS is present; the diagnostic stays attributed to the GameSourceHub contract and guides to an authorised dump.
- A firmware that is present but not certified stays distinguished from a missing one: it is launchable but not declared verified as long as the hash/region/adapter manifest is missing.
- Switch `.nro` homebrew keep their explicit exception without proprietary keys.

## 0.10.0-alpha.25 — isolated per-game PCSX2 multi-controller profile (12 November 2026)
- PCSX2 can prepare two to eight SDL controllers with a DualShock 2 and multitap topology matching the logical order of its ports.
- The profile is a `-gamecfg` specific to the game: neither `PCSX2.ini`, EmuDeck profiles nor a global user configuration are modified.
- The two multitaps are only enabled from three and then six players; unused ports are explicitly disconnected and rollback only archives the file owned by ROMDeck.
- The format and binding names were checked in PCSX2's official sources; the old `--cfgpath`, absent from modern Qt versions, is not used.
- Suite brought to 165 tests.

## 0.10.0-alpha.24 — RPCS3 multi-controller profile and runtime requirements (12 November 2026)
- RPCS3 can prepare an SDL profile specific to the game for two to seven Steam Virtual Gamepads, injected through `--input-config` without modifying the global profile.
- The profile is versioned, fingerprinted, refused on drift and archived at rollback like the other files owned by ROMDeck.
- Readiness now checks inside the RPCS3 Flatpak sandbox the required DejaVu font and blocks with `rpcs3_flatpak_font_missing` instead of letting the emulator exit silently.
- A local game without a catalogue identity no longer produces a false GameSourceHub defect for its number of players; this diagnostic is correctly attributed to the user file.
- Suite brought to 163 tests.

## 0.10.0-alpha.23 — Store to library continuity (12 November 2026)
- After a version is confirmed, the interface opens the download tracking directly; a finished task opens the exact local page by its bounded identifier.
- Games installed from GameSourceHub take the official title and the already validated same-origin cover in the library, while keeping the raw file name separately.
- Imports without a catalogue identity keep their local title and an honest placeholder; no approximate match is invented.
- Suite brought to 160 tests.

## 0.10.0-alpha.22 — persistent, re-validated Store resume (12 November 2026)
- GameSourceHub tasks only store contract version, release, system and game identity; no URL, token, checksum or private path is persisted for the resume.
- After an interruption, cancellation or failure, the UI offers "Resume after a new preflight" only if this bounded identity is valid.
- The resume calls the GameSourceHub preflight again before reusing the controlled staging; an active or finished task cannot be duplicated through this path.
- SQLite v6→v7 migration backed up; the new internal fields are removed from `health`, diagnostics and list RPCs.
- Contract brought to 49 RPCs and suite to 159 tests.

## 0.10.0-alpha.21 — contextual repair of requirements (12 November 2026)
- A local page blocked by a missing emulator, BIOS, firmware or profile shows a direct "Repair requirements" action.
- The action opens the right system, resets previews that are now out of context and moves controller focus to the detection/installation tools.
- The structured diagnostic and its owner stay visible before the action; ROMDeck neither hides nor bypasses missing proprietary content.
- Suite brought to 154 tests.

## 0.10.0-alpha.20 — readable progress and truly spatial grids (12 November 2026)
- Copies and downloads now show readable bytes, average speed and ETA; a resume only counts the new bytes in the speed.
- Tasks show the age of their last update to tell an active operation from frozen progress.
- D-pad navigation in grids is geometric: Up/Down keep the column and Left/Right the row, including towards off-screen cards.
- Fixes the real case of the grid of 39 systems where Down followed DOM order and needed 22 presses to reach PSP.
- Suite brought to 153 tests.

## 0.10.0-alpha.19 — consented and verified emulator installation (12 November 2026)
- Adds a controller journey preview → confirmation → task to install a Flatpak emulator from Flathub, then check the package and configure its ROMDeck profile automatically.
- System/adapter/AppID pairs come exclusively from the internal allow-listed tables; no GameSourceHub command, URL or AppID is executed.
- Refuses to install a second engine when a compatible emulator is already detected, refuses expired or reused previews and re-validates the local state at confirmation time.
- The task's bounded result lets you go straight back to the system's configuration, without exposing a local path.
- Adds seven installation regressions and one frontend regression; contract brought to 48 RPCs and suite to 149 tests.

## 0.10.0-alpha.18 — full geometric audit and Steam focus (12 November 2026)
- The six sections, the Store page and the NES system panel were browsed on the test machine with the controller only.
- Visible controls were measured: no intersection, no target under 40×36 px and no unintended overflow.
- The focus restoration check now reads `activeElement` in the Steam document that owns the card, not in the separate Decky context.
- The platform ribbon stays horizontally scrollable with the controller; its items outside the viewport are not treated as a collision.

## 0.10.0-alpha.17 — visible covers and cards without overlap (12 November 2026)
- Available GameSourceHub covers are shown whole, without cropping, and the first eight are loaded immediately for console navigation.
- A page without upstream media gets an honest placeholder with platform, title and "Cover unavailable" instead of an empty `ROM` rectangle.
- Card buttons take a dedicated bottom area; width, line wrapping and flex constraints keep titles and actions from overlapping.
- The game page keeps the same stable media area, with the real cover or the same explicit fallback.

## 0.10.0-alpha.16 — real titles and a console Store journey (12 November 2026)
- Normalised official titles provided by GameSourceHub take priority; raw DAT titles are kept but their recognised technical suffixes no longer clutter the cards.
- Ambiguous suffixes or legitimate titles such as `Mortal Kombat (2011)` are not rewritten.
- Opening a page replaces the grid and puts focus on "Back to results"; closing the page restores the exact card.
- Cards have a stable geometry, a cover with fallback, a title limited to two lines and the real platform label.
- Releases now show "Base game", a real revision when it exists and a readable source; the DAT file title is no longer used as a version number.
- Failures of the GameSourceHub status, pages, facets and game pages stay in the interface and no longer open a Decky Python exception.

## 0.10.0-alpha.15 — direct RetroBIOS access with the controller (12 November 2026)
- Selecting a console now moves Steam focus to the first control of its configuration panel and scrolls that panel on screen.
- The player thus reaches the BIOS, firmware and utility actions without going through the dozens of remaining console cards.
- The behaviour is covered by the frontend contract and was found during the real run with a virtual Xbox controller on the test machine.
- A temporary GameSourceHub HTTP failure now produces a bounded message in ROMDeck instead of a technical "Python Exception" window.

## 0.10.0-alpha.14 — verified RetroBIOS and automatic placement (12 November 2026)
- The `gamesourcehub-rom-system-download-v1` contract is consumed through a preview without download, then an explicit confirmation with the controller.
- Automation requires all at once: bytes provided, installation and readiness allowed, redistribution established, direct acquisition, single artefact, exact size, certified SHA-256, verified emulator compatibility and an HTTPS policy without credentials.
- Simple redistributable files are downloaded with safe resume, then published atomically under the first configured BIOS folder, following `expectedPathBase=emulator_system_directory` and the manifest's logical path.
- Archives, emulator-specific firmware importers, uncertified hashes, ambiguous paths, proprietary BIOS and collisions are refused without modifying what exists.
- SQLite schema v6 stores the identity, emulator, path and fingerprint of the installed component. A disappearance or hash drift then blocks readiness.
- The EmuDeck quick setup also records its `bios` folder; a controller field lets you explicitly configure BIOS roots outside EmuDeck.
- The positive path is covered with a verified free fixture; the real GameSourceHub 0.1.251 server stays correctly blocked because it announces `supportsSystemAssetInstall=false`, `providesBinaryFiles=false` and `supportsReadinessCertification=false`.

## 0.10.0-alpha.13 — GameSourceHub lifecycle and safe uninstall (12 November 2026)
- New Store downloads installed by ROMDeck are marked as managed files; imports, historical installations and external paths stay protected by default.
- The SQLite v4→v5 migration backs up the database, then adds this ownership property without retroactively adopting existing files.
- Uninstall works with two confirmations with the controller, refuses a stale preview, paths outside the root, non-regular files and any unmanaged content.
- A `managed` Steam shortcut is removed and confirmed before the file; a linked/external shortcut blocks the deletion. Saves, BIOS, firmware, keys, sources and other versions stay intact.
- The file goes through a private `.romdeck/uninstalled` staging before the database commit, with compensation on failure; no deletion is ever triggered by a scan or by a game disappearing from the catalogue.
- Full test machine cycle with the GameSourceHub NES release 240p Test Suite v0.05: download, installation, Steam addition, Mesen launch, rendering and controller navigation, DeckLink contract, Steam removal, then uninstall.
- The provider gaps found (non-installable demos, licence/players, integrity/reuse, revisions and RetroBIOS manifest) are recorded to be passed on to the PC's GameSourceHub.

## 0.10.0-alpha.12 — validating an official commercial game (12 November 2026)
- Goodboy Galaxy Chapter Zero 1.0.7, the official demo of the commercial GBA game, is imported from the developer's page with a checked SHA-256 fingerprint.
- Ubuntu's `mgba` and `mgba-qt` binaries are recognised from `/usr/games`; the SDL frontend gets the full-screen `-f` profile.
- ROMDeck gives mGBA SDL an isolated XDG configuration with the Xbox A/B/Start/Select/L/R buttons. The user's global mGBA profile stays intact.
- The preflight becomes adapter-dependent: MesenCE/GBA explicitly blocks without a 16,384-byte `gba_bios.bin`, while mGBA keeps the profile without an external BIOS.
- The managed Steam shortcut was created and launched on the test machine. A controller-only sequence got past the intro and reached gameplay rendered in Gamescope.
- DeckLink 0.5.2 received the complete v2 contract live for this GBA session and published a correct redacted LAN presence.
- The GameSourceHub Store was audited without downloading its commercial titles: the candidates from two catalogue sites stay non-certifiable without licence, redistribution right, size and checksum.

## 0.10.0-alpha.11 — multi-console matrix and stable launcher (12 November 2026)
- MesenCE is detected and configured automatically for NES, SNES, Game Boy/Color, GBA, Master System, Game Gear and PC Engine with the same bounded direct profile.
- Controller capacities are now specific to each console: NES Four Score (4), SNES Super Multitap (5), two Master System ports, PC Engine TurboTap (5), and an explicit single-player limit for link-cable handhelds.
- SNES, Master System and PC Engine writes are transactional, backed up and restorable with the same fingerprint and drift protections as the NES.
- The registry now covers Xbox/Xbox 360 and the Atari 2600/5200/7800/Lynx/Jaguar/ST/8-bit families, with conservative controller capacities and firmware requirements.
- `.dol`/`.elf` homebrew, PS-EXE, PS2 ELF, PS3 SELF/ELF and Switch NRO are recognised. A free NRO is explicitly ready without proprietary keys; commercial content stays subject to the firmware contracts.
- Direct launch leaves the Decky scope through a transient systemd user service and only projects a bounded set of session variables. A stabilisation step now refuses a PID that exits immediately.
- MesenCE gets `--donotsavesettings` to preserve transactional profiles; only old profiles generated exactly by ROMDeck are migrated.
- Test machine: exact launches confirmed for GB, GBA, SNES, Atari 2600, PS1, PS2 and Switch. GameCube correctly exposes the portable Dolphin's dependency failure; PS3 and Xbox detail their missing requirements.
- All validation content is free or officially redistributed; no commercial game, BIOS, firmware or key is included.

## 0.10.0-alpha.10 — transactional multi-controller profiles (12 November 2026)
- MesenCE/NES has a verified adapter for two players and the Four Score up to four players. ROMDeck backs up `settings.json`, only modifies the expected input topology and can restore the previous bytes exactly.
- RetroArch gets an `--appendconfig` specific to the game with bounded RetroPad indices; the user's `retroarch.cfg` stays untouched and an explicit `.so` core is mandatory.
- The SQLite v3→v4 migration creates the controller profile state after backing up the database. A fingerprint protects each configuration: any drift blocks launch and automatic rollback instead of overwriting an external change.
- The page offers Prepare/Restore with the controller. Other emulators stay explicitly unsupported until their format/version and SDL identities are verified.
- DeckLink receives the state, the number of players and the adapter version of the profile, without local path.
- On test machine, two virtual Xbox controllers were recognised by Steam in slots 0/1. The MesenCE cycle apply → ROMDeck/DeckLink check → restore gave back exactly the file's initial SHA-256.

## 0.10.0-alpha.9 — upstream IGDB metadata and per-game player limit (12 November 2026)
- ROM pages now consume the bounded projection provided by GameSourceHub: IGDB identity, description, credits, date, genres, modes, proxied screenshots and multiplayer details. ROMDeck never contacts IGDB and stores no Twitch secret.
- Screenshots must stay under `/api/media/` on the GameSourceHub origin; third-party or signed URLs received directly are refused.
- The page viewed is cached in SQLite. The controller preflight therefore works offline and does not load GameSourceHub during a game.
- The number of local players is derived from `max_local_players`, `offlinemax` and `offlinecoopmax`. The `game_player_count_missing` diagnostic disappears when a value exists, and a game/emulator overflow is reported separately.
- The GameSourceHub contract `gamesourcehub-rom-system-assets-v1` is consumed read-only: adapter, acquisition, redistribution, logical path and declared hashes are shown without making a candidate installable.
- DeckLink receives the emulator, game and effective limits as bounded extensions of the v2 contract.

## 0.10.0-alpha.8 — diagnostics, multiple controllers, GSH BIOS and updates (12 November 2026)
- Preparation errors now carry a code, an owner and an action; gaps in the BIOS contract and in the number of local players are explicitly attributed to GameSourceHub.
- Every known emulator adapter declares a conservative multi-controller capacity. From two controllers, ROMDeck shows the preparation required before launch without claiming to silently change the emulator's global configuration.
- The DeckLink v2 contract passes on the bounded readiness state and controller plan, without paths, while still accepting the v1 contract during staggered updates.
- GameSourceHub's `bios|firmware|utility` system catalogue can be browsed separately from Systems. No system content is made installable without a hash/licence/compatibility contract.
- Manual plugin update from its repository: exact Decky asset, mandatory SHA-256 checksum, hostile archive/bounds checked, atomic replacement and rollback to the previous version.

## 0.10.0-alpha.7 — controller navigation and a robust Mesen runtime (12 November 2026)
- Real Steam Input navigation captured at document level: explicit side bar → content transfer, bounded geometric fallback and focus recovery after an asynchronous re-render.
- Disabled actions no longer stay in Steam's focus tree; the test machine controller journey reaches the page, repairs the shortcut, then launches the game without keyboard or mouse.
- Detection of extracted AppImages `*.AppDir/AppRun`, preferred over the FUSE-dependent AppImage, with correct adapter identification after resolving the symbolic link.
- The ROMDeck launcher and direct launch inject the local .NET runtime for a binary located under an AppDir, including when `AppRun` was resolved to `usr/bin/Mesen`.
- Mesen gets the official profile `ROM then --fullscreen`. Its initial wizard was validated on the test machine; the stable binary loads the ROM and receives two controllers.
- Real chain checked: ROMDeck → confirmed Steam repair → AppID launch → Mesen → ROM; DeckLink v1 announces NES/Mesen and the SHA-256 identity, without local path and without fake netplay support.
- Test machine/NVIDIA limit: the Gamescope/PipeWire capture stream stays black for Mesen's OpenGL surface, although the internal X11 window and the ROM loading are confirmed. The physical output is not declared certified by this capture.

## 0.10.0-alpha.6 — real source validation and Steam launch (12 November 2026)
- Real validation on the test machine of a Gitea source exposed by GameSourceHub: search, preflight, resumed/verified HTTP download and import of the free software `240p Test Suite` for NES.
- EmuDeck detection extended to official Linux executables with an exact name in `~/Applications`, besides AppImages and Flatpaks; the official MesenCE 2.2.1 binary is detected and configured without inventing an adapter.
- Steam shortcut confirmation made tolerant of the Steam client's propagation delay before validation/commit; the real shortcut launched the ROMDeck launcher, then Mesen with the expected ROM.
- DeckLink contract checked during execution: active AppID, platform, emulator, content identity and closed refusal of unsupported netplay.
- Platform filters stay on a bounded horizontal row and the main groups explicitly expose their direction to Steam's navigator.
- Limit observed on this lab VM: the Mesen process and the full-screen window start, but the gamescope capture stays black; video output is therefore not certified. The side D-pad move bar→content also remains to be hardened.

## 0.10.0-alpha.5 — Steam/media bridge and EmuDeck (12 November 2026)
- A finished import task only exposes the safe ROM identity and lets you open the installed page directly from Downloads, without a new keyboard search.
- RPCs use a pool owned and closed by ROMDeck, to avoid a leftover process and Decky's `SIGKILL` after backend activity.
- The installed game keeps its canonical GameSourceHub identity; the preflight is refused if the release does not exactly match the selected game.
- Explicit GameSourceHub media (including those whose announced provider is IGDB) are projected by role, downloaded only from `/api/media/`, bounded, cached in ROMDeck's space and applied only to `managed` Steam shortcuts.
- External linked shortcuts keep their artwork. ROMDeck shortcuts launch through their non-Steam GameID, to keep Steam Input and the controller journey.
- Automatic detection extended to native binaries, EmuDeck AppImages and installed Flatpaks with an explicit AppID. No RetroArch core, emulator or firmware is invented or installed silently.
- SQLite v2→v3 migration backed up: adds the catalogue identity to the installed ROM, without modifying existing shortcuts or files.

## 0.10.0-alpha.4 — ROMDeck launcher and DeckLink contract (12 November 2026)
- Managed Steam shortcuts go through a common ROMDeck launcher, without shell, to keep profiles up to date and to be identifiable by DeckLink.
- DeckLink v1 contract on the provider side: activity confirmed by AppID/process, bounded emulator metadata without local path and closed refusal of netplay transports not yet verified.
- Automatic detection/configuration of known direct launch profiles after a Store import, without replacing a user choice and without inventing a RetroArch core.

## 0.10.0-alpha.3 — readiness and a first Steam bridge (12 November 2026)
- Launch preparation structured by ROM, emulator, profile and BIOS/firmware checks.
- Explicit distinction between `launchable` (launch technically possible) and `ready` (requirements verified): an indicative BIOS or an undeclared RetroArch core is no longer presented as certified.
- The local page shows each check and still allows an explicitly configured launch when the unverified limits are reported without blocking.
- Six targeted regressions added; no automatic BIOS/firmware download or installation.
- First safe Steam bridge through the really observed `SteamClient.Apps` methods: backend preview, exact detection of an external shortcut, explicit link without modification, creation/repair confirmed by Steam and rollback limited to the newly created shortcut.
- Separate `managed`/`linked` persistence, payload fingerprint against stale previews and a non-destructive "Forget" action. SQLite v1→v2 migration backed up and transactional.
- No direct write to `shortcuts.vdf`, no deletion of an external shortcut, no forced Steam restart.
- Runtime version synchronised with the package, structured Steam refusal for an unknown ROM and Decky unload without a leftover executor thread.

## 0.10.0-alpha.2 — GameSourceHub ROM Store and hardened download (12 November 2026)
- Paginated ROM Discovery navigation without importing the whole catalogue: bootstrap, facets, search, pages, versions and same-origin media, with ETag cache and offline fallback.
- ROM Store preflight separate from the download; only games, platforms and single compatible direct HTTPS artefacts are accepted. System content, multipart and interactive resolutions stay refused.
- UI journey Discover → page → version → download/import task, RPC contract brought to 26 methods.
- Downloads serialised per destination, strictly validated HTTP resume (`Content-Range`, size and ETag), atomic staging and refusal to overwrite a destination that appeared during the transfer.
- Backend moved under `py_modules/`, the format really deployed by Decky Loader; an SQLite connection opened while an incompatible migration is refused is now closed immediately.
- 43 backend tests, RPC contract, typecheck, build and archive checks run for this prerelease. No ROM/BIOS content is included or distributed.
- Limits: no Steam bridge yet, no automatic BIOS/emulator installation, multipart, resolver, persistent job resume or controller/CachyOS certification.

## In development — P0 increment (8 November 2026)
- First real Decky build: CSS support, npm lockfile and CI workflow; ZIP and checksum verification.
- Serialised imports, symlinked staging refused, checksum of files already in place, publication without overwriting and restoration on a replacement error.
- Downloads refused if the platform does not match the release's game.
- Fixes for late cancellations and the release of task events.
- Diagnostic redacted of paths/URLs/titles and of task errors/results.
- Pages protected against late answers; polling without overlap; 21-RPC contract tested both ways.
- Comparison with the local GameDeck 2.2.0-rc445 sources in the test notes. No historical 0.9 code merged, database schema unchanged, no release or hardware certification.

## 0.10.0-alpha.1 — reconstruction (8 November 2026)
- Alpha reimplementation of ROMDeck (library backend, remote JSON catalogue, basic Decky interface, scans, import, HTTPS download, tests).
- Development documentation added: store vision, verified state of the code, integrations, security, validation and priorities.
- The historical 0.9.0 repository is **not** included in this code: historical documents kept separately in `docs/reference/`.
- No claim of automatic Steam integration, automatic proprietary BIOS, automatic EmuDeck installation or console validation: these goals remain to be implemented.

> Add here each real batch with the tests run, schema changes and limitations.
