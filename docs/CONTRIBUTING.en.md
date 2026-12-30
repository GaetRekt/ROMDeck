# Contributing to ROMDeck

[Français](CONTRIBUTING.md) · **English**

Thank you for contributing to ROMDeck. The project favours journeys that really work with a controller, transactional installations and reproducible evidence.

## Setting up

```bash
npm ci --ignore-scripts
npm run check
```

A packaging change must also pass:

```bash
python3 scripts/package.py
python3 scripts/check_artifacts.py
```

## Contribution rules

- A pull request addresses one coherent problem and explains the resulting behaviour for the player.
- Add an automated regression test for every backend or RPC contract fix.
- Test focus and A/B actions in Game Mode for every interface change.
- Writes must be atomic, bounded and never silently overwrite.
- Never add a ROM, BIOS, firmware, key, token, private URL or runtime data.
- Do not weaken HTTPS, path, size, fingerprint or format checks to make a special case pass.
- Keep GameSourceHub optional: the local library must keep working offline.

## Reporting a problem

Open an issue on the repository. Include the ROMDeck version, the system, the emulator, the exact steps and a redacted diagnostic. Do not publish secrets or the content of key files.
