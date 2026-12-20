"""Arena growth fix v1.0 adapted from
https://github.com/chucheemeng-creator/fe4-arena-growth-fix

MIT License

Copyright (c) 2026 chucheemeng-creator

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
from hashlib import sha256

# Keep 16 bytes of private direct-page scratch on the stack. Restore D,
# stack, flags, data bank and the computed result on exit.
ENTRY = bytes.fromhex('8B 08 0B 48 3B 38 E91000 1B 1A 5B A311 F48484 AB AB 5C4DA684')
EXIT = bytes.fromhex('7A FA 8311 3B 18 691000 1B 68 2B 28 AB 6B')
SITES = (
    (0x4A649, bytes.fromhex('8B084BAB'), bytes.fromhex('5CA0FF86')),
    (0x4A69A, bytes.fromhex('7AFA28AB'), bytes.fromhex('5CB7FF86')),
    (0x6FFA0, bytes(38), ENTRY + EXIT),
)
PROFILE = 'd42addcfd7b73b280a89712ceed376823cdb0444d29cb2a627d4d3d583bf7811'
HELPERS = '3ac0748a8d5189258aafdf9e56dc4851db6dce8013fbaa94e26ab2a09f9c3f6e'


def installed(rom):
    h = rom.header
    if len(rom.data)-h != 0x800000:
        raise ValueError('This patch requires an 8 MiB Project Naga beta 7 ROM.')
    active = []
    for at, old, new in SITES:
        raw = rom.data[h+at:h+at+len(old)]
        if raw not in (old, new):
            raise ValueError(f'Unexpected code or occupied space at PC ${at:06X}.')
        active.append(raw == new)
    if any(active) and not all(active):
        raise ValueError('Incomplete arena growth patch. Restore a known backup.')
    code = bytearray(rom.data[h+0x4A649:h+0x4A69F])
    code[:4],code[-5:-1] = SITES[0][1],SITES[1][1]
    if sha256(code).hexdigest()!=PROFILE:
        raise ValueError('Unsupported level-up routine. No patch changes are safe.')
    # Naga redirects two operations inside the bloodline helper to bank $51.
    helpers = (rom.data[h+0x4A5C0:h+0x4A615] + rom.data[h+0x516680:h+0x516689]
               + rom.data[h+0x5166C0:h+0x5166C6])
    if sha256(helpers).hexdigest()!=HELPERS:
        raise ValueError('The holy blood helper differs from Project Naga beta 7.')
    return all(active)


def change(rom, enable):
    if installed(rom)==enable:
        raise ValueError('Arena growth fix is already installed.' if enable else 'Arena growth fix is not installed.')
    for at, old, new in SITES:
        start=rom.header+at
        rom.data[start:start+len(old)]=new if enable else old


def install(rom):
    change(rom, True)


def uninstall(rom):
    change(rom, False)
