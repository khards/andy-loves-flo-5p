#!/usr/bin/env python3
"""Rebuild AL4 5.1 from a stock Andy Loves Flo AL4 2.1 (5p) program ROM, and check the result.

    python3 tools/make_rom.py STOCK_AL4_2.1.p1 [OUT]      (default OUT: al4_5.1.p1)

Every patch is (address, expected old bytes, new bytes): the script refuses a ROM whose bytes differ, so it cannot
patch the wrong program. It then re-signs the ROM's self-check (descriptor $FFD1, $1400-$FFFF) and compares the
SHA-1 with the published one. The table of what each patch does is in docs/rom-changes.md.
"""
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import romsign

STOCK_SHA1 = '944be6fff70439077a9c0d858e76806e0317585c'   # AL4 2.1 (MAME m4andyfl, "andy loves flo 05a 4 2-1")
OUT_SHA1 = '7820a41405c032196d9b2d1205d3ea76108a2705'     # AL4 5.1

def b(*xs): return bytes(xs)
PATCHES = [
    # prize ladder (10p units): 40p 80p £1 £2 £4 £4 -> 10p 20p 40p 60p £1 £5
    (0x5FD4, b(0x04, 0x08, 0x0A, 0x14, 0x28, 0x28), b(0x01, 0x02, 0x04, 0x06, 0x0A, 0x32)),
    # streak award values (10p units): 40p -> £1, 40p -> £1, 80p -> £1.40, £1 -> £2.40, £4 -> £3
    (0xA63F, b(0x04), b(0x0A)),
    (0x77C4, b(0x04), b(0x0A)),
    (0x77D4, b(0x08), b(0x0E)),
    (0x77E4, b(0x0A), b(0x18)),
    (0x7804, b(0x28), b(0x1E)),
    # streak entry rows by band 0..4 (percent): band 0 x10, band 1 x5, band 2 x5
    (0x8743, b(4, 2, 1, 0, 0), b(40, 10, 5, 0, 0)),      # mixed hearts (41)
    (0x874C, b(4, 2, 0, 0, 0), b(40, 10, 0, 0, 0)),      # two red hearts (81)
    (0x8755, b(8, 4, 0, 0, 0), b(80, 20, 0, 0, 0)),      # two blue hearts (121)
    # the list of valid win values checked by :9F37 ("WIN VAL COCKUP"), kept in step with the new award values
    (0x9F30, b(0x04, 0x08, 0x0A, 0x14, 0x28, 0x28, 0x28), b(0x0A, 0x0E, 0x18, 0x14, 0x1E, 0x28, 0x28)),
    # payout: the cash tube's coin value 20p -> 10p, and no rounding of an odd bank up to 20p
    (0x3765, b(0x02), b(0x01)),
    (0x99F3, b(0x63, 0xBF), b(0x63, 0xB4)),
    # version " AL4 2.1" -> " AL4 5.1": the text and the version table's current entry
    (0xFF2D, b(0x32, 0x2E, 0x31), b(0x35, 0x2E, 0x31)),
    (0x190B, b(0x32, 0x31), b(0x35, 0x31)),
]

def sign(rom):
    e, st, en = 0xFFD1, 0x1400, 0xFFFF
    for _ in range(8):                      # the rotating sums include the check bytes already written: repeat until stable
        new = bytes(romsign.compute(rom, st, en)[:5])
        if bytes(rom[e:e + 5]) == new: return
        rom[e:e + 5] = new
    raise SystemExit('signing did not converge')

def main():
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else 'al4_5.1.p1'
    rom = bytearray(open(src, 'rb').read())
    if len(rom) != 0x10000: raise SystemExit('expected a 64K program ROM, got %d bytes' % len(rom))
    if hashlib.sha1(rom).hexdigest() != STOCK_SHA1: print('warning: input is not the known AL4 2.1 dump (patch checks still apply)')
    for addr, old, new in PATCHES:
        have = bytes(rom[addr:addr + len(old)])
        if have != old: raise SystemExit('%04X: found %s, expected %s: not an AL4 2.1 ROM' % (addr, have.hex(' '), old.hex(' ')))
        rom[addr:addr + len(new)] = new
    sign(rom)
    open(out, 'wb').write(rom)
    h = hashlib.sha1(rom).hexdigest()
    print('%s  sha1 %s  %s' % (out, h, 'matches AL4 5.1' if h == OUT_SHA1 else 'DIFFERS from the published AL4 5.1'))

if __name__ == '__main__':
    main()
