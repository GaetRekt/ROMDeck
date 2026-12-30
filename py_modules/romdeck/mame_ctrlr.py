"""ROMDeck-owned MAME controller file for keyboard computers played with a gamepad.

MAME reads it only when the launch passes ``-ctrlrpath <dir> -ctrlr romdeck``; the player's
own MAME configuration (``mame.ini``, ``cfg/``) is never modified. Oric (GameSourceHub 0.1.358,
ROM-68): the D-pad and left stick give the arrow keys, A gives Space, B and Start give Return,
which is what most Oric games use. Port tags and masks are those of MAME 0.289
``src/mame/tangerine/oric.cpp`` (ROW4: right 0x80, down 0x40, left 0x20, up 0x08, space 0x01;
ROW7: Return 0x20; active low, so the default value equals the mask).
"""
from __future__ import annotations

import os
from pathlib import Path

NAME = 'romdeck'
_ORIC_KEYS = (
    (':ROW4', 0x80, 'KEYCODE_RIGHT OR JOYCODE_1_HAT1RIGHT OR JOYCODE_1_XAXIS_RIGHT_SWITCH'),
    (':ROW4', 0x40, 'KEYCODE_DOWN OR JOYCODE_1_HAT1DOWN OR JOYCODE_1_YAXIS_DOWN_SWITCH'),
    (':ROW4', 0x20, 'KEYCODE_LEFT OR JOYCODE_1_HAT1LEFT OR JOYCODE_1_XAXIS_LEFT_SWITCH'),
    (':ROW4', 0x08, 'KEYCODE_UP OR JOYCODE_1_HAT1UP OR JOYCODE_1_YAXIS_UP_SWITCH'),
    (':ROW4', 0x01, 'KEYCODE_SPACE OR JOYCODE_1_BUTTON1'),
    (':ROW7', 0x20, 'KEYCODE_ENTER OR JOYCODE_1_BUTTON2 OR JOYCODE_1_START'),
)
# RCA Studio II (21/11/2026, roadmap « Studio II à la manette »): two 10-key pads, ports :A
# and :B of MAME 0.289 src/mame/rca/studio2.cpp (key n = bit n, active high). Games steer
# with 2/4/6/8; the face and shoulder buttons give the six other keys. Pad A is the first
# controller, pad B the second.
_STUDIO2_KEYS = ((2, 'HAT1UP', 'YAXIS_UP_SWITCH'), (8, 'HAT1DOWN', 'YAXIS_DOWN_SWITCH'),
                 (4, 'HAT1LEFT', 'XAXIS_LEFT_SWITCH'), (6, 'HAT1RIGHT', 'XAXIS_RIGHT_SWITCH'),
                 (5, 'BUTTON1', ''), (0, 'BUTTON2', ''), (1, 'BUTTON3', ''), (3, 'BUTTON4', ''),
                 (7, 'BUTTON5', ''), (9, 'BUTTON6', ''))
_STUDIO2_KEYBOARD = {'A': ('LALT', 'Q', 'W', 'E', 'A', 'S', 'D', 'Z', 'X', 'C'),
                     'B': ('0_PAD', '7_PAD', '8_PAD', '9_PAD', '4_PAD', '5_PAD', '6_PAD', '1_PAD', '2_PAD', '3_PAD')}


def _studio2_ports():
    rows = []
    for pad, player in (('A', 1), ('B', 2)):
        for key, first, second in _STUDIO2_KEYS:
            codes = [f'KEYCODE_{_STUDIO2_KEYBOARD[pad][key]}', f'JOYCODE_{player}_{first}']
            if second: codes.append(f'JOYCODE_{player}_{second}')
            rows.append((f':{pad}', 'KEYPAD', 1 << key, 0, ' OR '.join(codes)))
    return tuple(rows)


# (tag, type, mask, default value, sequence); an active-low key defaults to its mask.
SYSTEMS = {
    'orica': tuple((tag, 'KEYBOARD', mask, mask, seq) for tag, mask, seq in _ORIC_KEYS),
    'oric1': tuple((tag, 'KEYBOARD', mask, mask, seq) for tag, mask, seq in _ORIC_KEYS),
    'studio2': _studio2_ports(),
}
MACHINES = tuple(SYSTEMS)


def _system(name: str) -> str:
    ports = ''.join(f'            <port tag="{tag}" type="{kind}" mask="{mask}" defvalue="{default}">\n'
                    f'                <newseq type="standard">{sequence}</newseq>\n'
                    '            </port>\n' for tag, kind, mask, default, sequence in SYSTEMS[name])
    return f'    <system name="{name}">\n        <input>\n{ports}        </input>\n    </system>\n'


CONTENT = ('<?xml version="1.0"?>\n<!-- Generated and owned by ROMDeck. -->\n<mameconfig version="10">\n'
           + ''.join(_system(name) for name in MACHINES) + '</mameconfig>\n').encode('utf-8')


def ensure(base: Path) -> Path:
    """Write ``<base>/emulator-config/mame-ctrlr/romdeck.cfg`` when it differs; return the folder."""
    folder = Path(base).resolve() / 'emulator-config' / 'mame-ctrlr'
    target = folder / f'{NAME}.cfg'
    folder.mkdir(parents=True, exist_ok=True)
    if folder.is_symlink() or target.is_symlink():
        raise ValueError('Unsafe MAME controller folder')
    try:
        current = target.read_bytes()
    except OSError:
        current = b''
    if current != CONTENT:
        temporary = target.with_name(target.name + '.romdeck-tmp')
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, 'O_NOFOLLOW', 0), 0o600)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(CONTENT); stream.flush(); os.fsync(stream.fileno())
            os.replace(temporary, target)
        except BaseException:
            try: temporary.unlink()
            except OSError: pass
            raise
    return folder
