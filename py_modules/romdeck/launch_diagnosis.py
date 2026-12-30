"""A clear sentence when a game closes right after its launch (19/12/2026).

The launcher leaves a « closed » notice when the emulator's output ended before RUN_CONFIRM_SECONDS. The last lines of that
launch's output are read here against a table of known messages, emulator by emulator; the first that matches gives the
sentence. Nothing of the log itself is shown in it (no local path, no file name): each sentence is a fixed text, so that
the interface translates it. A log that matches nothing keeps the generic sentence.
"""
from __future__ import annotations

import re

TAIL_LINES = 50
GENERIC_SECONDS = 15

# (pattern, sentence). Checked in order: specific first.
PATTERNS: list[tuple[re.Pattern, str]] = [(re.compile(pattern, re.I), sentence) for pattern, sentence in (
    (r'error while loading shared libraries: ([A-Za-z0-9_.+-]+\.so[0-9.]*)',
     'Une bibliothèque du système manque à l’émulateur : détail sur la fiche du jeu'),
    (r'no space left on device', 'Le disque est plein : l’émulateur n’a pas pu écrire'),
    (r'prod\.keys|title\.keys|keys? (?:file )?(?:not found|missing)|missing (?:prod|title) keys',
     'Les clés de la Switch manquent (prod.keys) : ajoutez-les dans Systèmes › Switch'),
    (r'required firmware missing|firmware missing|bios (?:image )?(?:file )?not found|no bios (?:image )?found|missing bios'
     r'|could not (?:find|load) (?:the )?bios|bios .*(?:is missing|was not found)',
     'Le BIOS de cette console manque : ajoutez-le dans Systèmes › BIOS'),
    (r'firmware (?:is )?(?:not (?:installed|found)|missing)|no firmware',
     'Le firmware de la console manque : ajoutez-le dans Systèmes'),
    (r'failed to (?:open|load) libretro core|failed to load core|core .*not found|dlopen.*_libretro',
     'Le cœur RetroArch de ce jeu est absent ou ne se charge pas : choisissez un autre cœur sur la fiche du jeu'),
    (r'failed to load content|could not load content|unsupported file format|not a valid (?:rom|image|disc)'
     r'|invalid (?:rom|disc image)|unable to (?:open|load) (?:the )?(?:game|rom|disc|image|file)',
     'L’émulateur n’a pas pu ouvrir le fichier du jeu : format non reconnu ou fichier abîmé'),
    (r'vkcreateinstance failed|failed to create vulkan|vulkan.*(?:not supported|unavailable|initiali[sz]ation failed)'
     r'|no vulkan (?:device|driver)',
     'Le rendu Vulkan n’a pas démarré : choisissez OpenGL dans les réglages de l’émulateur'),
    (r'failed to create (?:an )?opengl context|glx.*(?:failed|error)|could not create (?:gl|opengl) context'
     r'|opengl .*not supported',
     'Le rendu OpenGL n’a pas démarré sur cette console'),
    (r'cannot open display|could not connect to (?:the )?display|failed to (?:open|initiali[sz]e) (?:the )?display',
     'L’émulateur n’a pas trouvé l’affichage de la session Steam'),
    (r'permission denied', 'L’émulateur n’a pas eu le droit de lire ou d’écrire un fichier du jeu'),
    (r'segmentation fault|core dumped|sigsegv|fatal signal', 'L’émulateur s’est arrêté brutalement au démarrage'),
)]

GENERIC = 'Le jeu s’est fermé juste après son lancement : sur sa fiche, « Voir ce qu’a écrit l’émulateur au dernier lancement »'


def diagnose(lines: list[str]) -> str:
    """The sentence of the first known message among the last lines, '' when none matches."""
    tail = [str(line) for line in (lines or [])][-TAIL_LINES:]
    text = '\n'.join(line[:400] for line in tail)
    for pattern, sentence in PATTERNS:
        if pattern.search(text):
            return sentence
    return ''


CRASHED = 'L’émulateur s’est arrêté brutalement : sur la fiche du jeu, « Essayer avec » propose un autre émulateur'
QUICK_SECONDS = 5


def closed_message(lines: list[str], seconds: float, exit_record: dict | None = None) -> str:
    """What the in-game panel says about a launch that ended early: the known cause, else the generic sentence when the
    game closed within GENERIC_SECONDS, else '' (a player may quit on purpose after a while).

    30/12/2026 (field report): with how the emulator ended (launch_exits), a normal exit (code 0) after QUICK_SECONDS
    says nothing (it read « fermé juste après son lancement » at 12 s), and a crash says so."""
    if isinstance(exit_record, dict):
        from .launch_exits import CRASH_SIGNALS, STOP_SIGNALS
        try: signal = int(exit_record.get('signal') or 0); code = int(exit_record.get('code') or 0)
        except (TypeError, ValueError): signal, code = 0, 0
        if exit_record.get('stopped') or signal in STOP_SIGNALS: return ''
        if signal in CRASH_SIGNALS: return diagnose(lines) or CRASHED
        if code == 0 and seconds >= QUICK_SECONDS: return ''
    found = diagnose(lines)
    if found:
        return found
    return GENERIC if 0 <= seconds < GENERIC_SECONDS else ''
