# Émulateurs

**Français** · [English](EMULATORS.en.md)

ROMDeck sait lancer **45 émulateurs**. Il en installe **38** lui-même, sur confirmation, sans droits administrateur : **25** en version portable officielle (aucun Flatpak nécessaire, quel que soit le système), les autres depuis Flathub. **38** se mettent à jour tout seuls (Paramètres › « Émulateurs toujours à jour » : toutes les 6 h, jamais pendant un jeu, sauvegardes copiées avant).

- **Portable officiel (dernière version)** : la dernière version stable publiée par le projet, prise seulement si sa source publie l’empreinte SHA-256 du fichier, vérifiée avant installation.
- **Portable officiel (version épinglée)** : la source ne publie pas d’empreinte. RetroArch, Dolphin et Ryubing se mettent quand même à jour seuls : fichier pris sur le site officiel du projet (HTTPS), type et taille vérifiés, empreinte mesurée par ROMDeck. Eden aussi, depuis ses versions stables publiées après la version installée.
- **Flathub** : utilisé quand Flatpak est présent, sauf si « Émulateurs portables officiels » est activé.
- Un émulateur déjà installé (EmuDeck, paquet du système…) est détecté et utilisé tel quel ; ROMDeck ne le remplace pas.

Ce fichier est généré par `python3 scripts/emulators_doc.py`.

| Émulateur | Consoles | Installation par ROMDeck | Mise à jour | Version portable sur la machine de test |
|---|---|---|---|---|
| RetroArch | Nintendo Entertainment System, Famicom Disk System, Super Nintendo, Satellaview, Sufami Turbo, Nintendo 64 (+59) | portable officiel (1.22.2) · Flathub | ✅ automatique | ✅ jeu lancé |
| Mesen | Nintendo Entertainment System, Famicom Disk System, Super Nintendo, Game Boy, Game Boy Color, Game Boy Advance (+3) | portable officiel (dernière version) | ✅ automatique | ✅ jeu lancé |
| puNES | Nintendo Entertainment System | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| Snes9x | Super Nintendo | détecté si déjà installé | — | — |
| bsnes | Super Nintendo | Flathub | ✅ automatique (Flathub) | — |
| RMG | Nintendo 64 | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| Gopher64 | Nintendo 64 | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| simple64 | Nintendo 64 | détecté si déjà installé | — | — |
| mGBA | Game Boy, Game Boy Color, Game Boy Advance | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| SameBoy | Game Boy, Game Boy Color | Flathub | ✅ automatique (Flathub) | — |
| melonDS | Nintendo DS | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| Azahar | Nintendo 3DS | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| Lime3DS | Nintendo 3DS | Flathub | ✅ automatique (Flathub) | — |
| Dolphin | GameCube, Nintendo Wii | portable officiel (2609b) · Flathub | ✅ automatique | ✅ jeu lancé |
| PrimeHack | Metroid Prime Trilogy / PrimeHack | Flathub | ✅ automatique (Flathub) | — |
| Cemu | Nintendo Wii U | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| Eden | Nintendo Switch | portable officiel (nightly-1848b23121) | ✅ automatique | ✅ jeu lancé |
| Ryubing | Nintendo Switch | portable officiel (1.4.0) · Flathub | ✅ automatique | ✅ jeu lancé |
| Lichii BC-250 | Nintendo Switch | portable officiel (dernière version) · BC-250 seulement | ✅ automatique | ✅ jeu lancé |
| xemu | Xbox | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| Xenia Canary | Xbox 360 | portable officiel (dernière version) | ✅ automatique | ✅ jeu lancé |
| ares | Sega Mega Drive, Sega Pico, Sega SG-1000, Sega Saturn | Flathub | ✅ automatique (Flathub) | — |
| BlastEm | Sega Mega Drive | Flathub | ✅ automatique (Flathub) | — |
| Mednafen | Sega Saturn | détecté si déjà installé | — | — |
| Flycast | Dreamcast, Sega NAOMI, Sammy Atomiswave | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| DuckStation | PlayStation | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| PCSX2 | PlayStation 2 | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| RPCS3 | PlayStation 3 | portable officiel (dernière version) · Flathub | ✅ automatique | — |
| PPSSPP | PlayStation Portable | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| Vita3K | PlayStation Vita | portable officiel (dernière version) | ✅ automatique | ✅ jeu lancé |
| MAME | Arcade, MAME, Emerson Arcadia 2001, Casio PV-1000, Bit Corporation Gamate, Epoch Super Cassette Vision (+44) | Flathub | ✅ automatique (Flathub) | — |
| Supermodel | Sega Model 3 | Flathub | ✅ automatique (Flathub) | — |
| Model 2 Emulator | Sega Model 2 | détecté si déjà installé | — | — |
| openMSX | MSX, MSX2 | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| Stella | Atari 2600 | Flathub | ✅ automatique (Flathub) | — |
| A7800 | Atari 7800 | détecté si déjà installé | — | — |
| BigPEmu | Atari Jaguar, Atari Jaguar CD | détecté si déjà installé | — | — |
| Virtual Jaguar | Atari Jaguar | détecté si déjà installé | — | — |
| Hatari | Atari ST | Flathub | ✅ automatique (Flathub) | — |
| Atari800 | Atari 8-bit | portable officiel (dernière version) | ✅ automatique | ✅ jeu lancé |
| DOSBox Staging | DOS | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| ScummVM | ScummVM, Z-machine (Infocom) | Flathub | ✅ automatique (Flathub) | — |
| Amiberry | Commodore Amiga, Commodore Amiga 600, Commodore Amiga 1200, Commodore Amiga CD32 | portable officiel (dernière version) · Flathub | ✅ automatique | ✅ jeu lancé |
| VICE | Commodore 16 / Plus/4, Commodore 64, Commodore VIC-20, Commodore PET, Commodore Max Machine | Flathub | ✅ automatique (Flathub) | — |
| shadPS4 | PlayStation 4 | Flathub | ✅ automatique (Flathub) | — |
