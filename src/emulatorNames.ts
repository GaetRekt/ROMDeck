/** Readable emulator names, shared by the Steam page panel and the library game page (no import cycle). */
export const EMULATOR_NAMES: Record<string, string> = { retroarch: 'RetroArch', eden: 'Eden', lichii: 'Lichii BC-250', 'dolphin-emu': 'Dolphin', ppsspp: 'PPSSPP',
  azahar: 'Azahar', melonDS: 'melonDS', duckstation: 'DuckStation', pcsx2: 'PCSX2', flycast: 'Flycast', ryujinx: 'Ryubing',
  cemu: 'Cemu', rpcs3: 'RPCS3', xemu: 'xemu', mesen: 'Mesen', mame: 'MAME', stella: 'Stella', hatari: 'Hatari', mgba: 'mGBA',
  xenia: 'Xenia', model2: 'Model 2 Emulator', supermodel: 'Supermodel', punes: 'puNES', snes9x: 'Snes9x', bsnes: 'bsnes',
  rmg: 'RMG', gopher64: 'Gopher64', simple64: 'simple64', sameboy: 'SameBoy', lime3ds: 'Lime3DS', primehack: 'PrimeHack',
  ares: 'ares', blastem: 'BlastEm', mednafen: 'Mednafen', vita3k: 'Vita3K', shadps4: 'shadPS4', openmsx: 'openMSX', a7800: 'A7800', bigpemu: 'BigPEmu',
  virtualjaguar: 'Virtual Jaguar', atari800: 'Atari800', 'dosbox-staging': 'DOSBox Staging', scummvm: 'ScummVM',
  amiberry: 'Amiberry', vice: 'VICE' };

/** « retroarch commit:bb2d820347e1… » → « RetroArch (bb2d820) ». */
export function emulatorLabel(value: string): string {
  const [name, ...rest] = String(value || '').split(' ');
  const version = rest.join(' ').replace(/^commit:([0-9a-f]{7})[0-9a-f]*$/i, '$1');
  return [EMULATOR_NAMES[name] || name, version ? `(${version})` : ''].filter(Boolean).join(' ');
}
