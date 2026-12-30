# GameSourceHub (optional)

[Français](GAMESOURCEHUB.md) · **English**

ROMDeck works entirely without GameSourceHub: library, scan, import, emulators, imported BIOS, controllers, Steam and saves do not depend on it. GameSourceHub is a separate service that publishes a **catalogue of retro games** and, for the files it declares allowed, how to get them. When its HTTPS address is entered in Settings, the Discover tab uses it.

## What ROMDeck asks it for

| Need | Endpoint |
|---|---|
| Service version, catalogue revision, consoles | `/api/rom-discovery/bootstrap`, `/api/rom-discovery/capabilities` |
| Paged list of a console's games, filters | `/api/rom-discovery/games`, `/api/rom-discovery/facets` |
| A game's page and its versions | `/api/rom-discovery/games/<id>`, `/api/rom-discovery/releases/<id>` |
| Check before download (compatibility, integrity, destination) | `/api/rom-store-downloads/releases/<id>/…` |
| A ready link from a file host, when the service can resolve it | `/api/download-resolver/capabilities`, `/api/download-resolver/resolve` |
| Verified RetroArch cores | `/api/rom-store-downloads/core-components/` |
| Images (box art, screenshots) | `/api/media/` |

ROMDeck only contacts the configured address and, for files, only the HTTPS hosts that the service's answer allows for that file. Pages already seen stay browsable offline from a local cache; an installation always needs a fresh check.

## What ROMDeck checks itself

The service's answers are hints, not an authority:

- the console and the file format must match what the chosen emulator can read;
- the announced size and SHA-256 fingerprint are recomputed on the downloaded file before any import;
- an archive is only extracted after its members are checked (paths, links, sizes);
- an update or additional content only applies to the same game, on the same console, from the same source;
- nothing is overwritten: an existing file is kept, a replacement goes through a backup copy.

## BIOS and firmware

A BIOS or firmware is only downloaded when GameSourceHub explicitly declares it allowed for redistribution, and always after your agreement; its fingerprint is checked before it is placed. For everything else, ROMDeck guides you to import your own files and recognises them by their fingerprint, without the network.

## Without the service

Leave the address empty: Discover offers to set one up or to continue without it, and the rest of ROMDeck works normally. If the service is set up but unreachable, the library stays usable and Discover shows the cached pages.
