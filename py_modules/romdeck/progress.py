"""Stable, locale-neutral transfer progress formatting for the controller UI."""
from __future__ import annotations


def _size(value: float) -> str:
    value=max(0,float(value))
    units=('o','Kio','Mio','Gio','Tio')
    index=0
    while value>=1024 and index<len(units)-1:
        value/=1024;index+=1
    return f'{value:.0f} {units[index]}' if index==0 else f'{value:.1f} {units[index]}'


def _duration(seconds: float) -> str:
    seconds=max(0,int(round(seconds)))
    hours,remainder=divmod(seconds,3600)
    minutes,seconds=divmod(remainder,60)
    return f'{hours:d}:{minutes:02d}:{seconds:02d}' if hours else f'{minutes:d}:{seconds:02d}'


def transfer_detail(done: int, total: int, elapsed: float, initial: int = 0) -> str:
    """Format bounded bytes, average throughput and ETA without claiming unknown data."""
    done=max(0,int(done));total=max(0,int(total));initial=max(0,min(done,int(initial)))
    moved=done-initial
    speed=moved/max(.001,float(elapsed)) if moved else 0
    parts=[f'{_size(done)} / {_size(total)}' if total else f'{_size(done)} / taille inconnue']
    if speed>0:
        parts.append(f'{_size(speed)}/s')
        if total>=done:
            parts.append(f'ETA {_duration((total-done)/speed)}')
    return ' · '.join(parts)
