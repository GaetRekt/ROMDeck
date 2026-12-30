# Security policy

[Français](SECURITY.md) · **English**

## Supported versions

ROMDeck is in alpha: only the latest release receives security fixes. An older version may be used to diagnose a regression, not as a maintained branch.

## Reporting a vulnerability

Do not open a public issue for an exploitable vulnerability. Use the repository's private security channel and include:

- the version and commit concerned;
- the preconditions and the impact;
- a minimal reproduction without protected content;
- any suggested fix or test.

Never send a ROM, BIOS, firmware, `prod.keys`, token or credential. Use synthetic fixtures.

## Priority scope

Path traversal, archive extraction, network redirects, secret leaks, file overwrites, command execution and confirmation bypasses come first. We acknowledge reports as soon as possible, confirm the reproduction privately and publish the fix with an advisory suited to the impact.
