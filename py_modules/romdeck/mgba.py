"""ROMDeck-owned mGBA SDL configuration."""
from __future__ import annotations

import os
from pathlib import Path


_CONFIG = b'''# Generated and owned by ROMDeck. The user's mGBA config is not modified.
[gba.input.SDLB]
keyA=1
keyB=0
keySelect=6
keyStart=7
keyR=5
keyL=4
'''


def is_sdl(executable: str) -> bool:
    """Return true only for the native mGBA SDL frontend."""
    return Path(executable).name.lower() == 'mgba'


def ensure_config(base: Path) -> Path:
    """Create the bounded ROMDeck-owned config and return XDG_CONFIG_HOME."""
    xdg=Path(base).resolve()/'emulator-config'
    target=xdg/'mgba'/'config.ini'
    target.parent.mkdir(parents=True,exist_ok=True)
    try: current=target.read_bytes()
    except (FileNotFoundError,OSError): current=b''
    if current != _CONFIG:
        temporary=target.with_name(target.name+'.romdeck-tmp')
        fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
        try:
            with os.fdopen(fd,'wb') as stream:
                stream.write(_CONFIG);stream.flush();os.fsync(stream.fileno())
            os.replace(temporary,target)
        except BaseException:
            try: temporary.unlink()
            except OSError: pass
            raise
    return xdg
