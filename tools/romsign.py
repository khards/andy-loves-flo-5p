#!/usr/bin/env python3
"""Verify / re-sign a Barcrest MPU4 ROM's own self-check.

The four-checksum descriptor table is a Barcrest convention, so this usually
works unchanged on other MPU4 games once you confirm the table address.
A patched ROM that is not re-signed boots straight into an alarm, so run this
(or an equivalent) after every byte you change.

Descriptor table at $FFB0: 4 entries x 11 bytes ($FFB0, $FFBB, $FFC6, $FFD1):
  +0 sum8   (A += byte)
  +1 xor8   (B ^= byte)
  +2 rot8   (ROLB; ADCA byte; RORB  - add with a carry chain)
  +3,+4 shx16 (per byte: B = ((B<<1)+C) - byte; A:=A>>3 rotated via B; A ^= byte)
  +5,+6 start address, +7,+8 end address (inclusive)
  +9 alarm code (passed to SWI), +10 skip flag (non-zero = don't check)
While summing, the check bytes of the last entry are skipped: reaching $FFD1
(sum/xor loop), $FFD3 (rot loop) or $FFD4 (shx loop) jumps to $FFD6, exactly as
the 6809 code does. The whole check is skipped if ROM $67CA bit 1 is set.

usage: romsign.py ROM                    verify, print stored vs computed
       romsign.py ROM --fix OUT          write a copy with the check bytes fixed
       romsign.py ROM --table 0xFFB0 ... override the descriptor table layout
"""
import sys

# Defaults are the usual Barcrest layout. If a game alarms on an unmodified ROM,
# find the table by looking for four 11-byte records whose +5/+7 fields are
# sensible start/end addresses covering the ROM.
TABLE, ENTRIES, STRIDE = 0xFFB0, 4, 11
LAST = TABLE + STRIDE * (ENTRIES - 1)     # the entry that covers the table itself
SKIP_SUMXOR, SKIP_ROT, SKIP_SHX, RESUME = LAST, LAST + 2, LAST + 3, LAST + 5


def run(rom, start, end, skip_at, step):  # for the flag-free sum/xor loop
    """Walk start..end like the 6809 loop: after processing X, if X == end stop;
    else X += 1 and if X == skip_at jump to $FFD6."""
    x = start
    while True:
        step(rom[x])
        if x == end:
            return
        x += 1
        if x == skip_at:
            x = RESUME


def compute(rom, start, end):
    st = {'a': 0, 'b': 0}

    def sumxor(v):
        st['a'] = (st['a'] + v) & 0xFF
        st['b'] ^= v
    run(rom, start, end, SKIP_SUMXOR, sumxor)
    s8, x8 = st['a'], st['b']

    # ROLB ; ADCA ,X ; RORB and the shift/xor loop are carry-sensitive, so emulate
    # the flags exactly, including the C that each CMPX leaves for the next ROLB/ASLB.
    def cmpx_c(xv, imm):
        return 1 if xv < imm else 0

    a, b, c = 0, 0, 0
    x = start
    while True:
        v = rom[x]
        c_new = (b >> 7) & 1; b = ((b << 1) | c) & 0xFF; c = c_new
        r = a + v + c; a = r & 0xFF; c = r >> 8
        c_new = b & 1; b = ((b >> 1) | (c << 7)) & 0xFF; c = c_new
        c = cmpx_c(x, end)                        # CMPX $05,U
        if x == end:
            break
        x += 1                                    # LEAX 1,X (no flags)
        c = cmpx_c(x, SKIP_ROT)                     # CMPX #SKIP_ROT
        if x == SKIP_ROT:
            x = RESUME                            # LDX leaves C alone
    r8 = a

    # ASLB; ADCB #0; SUBB ,X; PSHS B; TFR A,B; ASRB; RORA x3; PULS B; EORA ,X
    a, b, c = 0, 0, 0
    x = start
    while True:
        v = rom[x]
        c = (b >> 7) & 1; b = (b << 1) & 0xFF                               # ASLB
        r = b + c; b = r & 0xFF; c = r >> 8                                   # ADCB #0
        r = b - v; c = 1 if r < 0 else 0; b = r & 0xFF                        # SUBB ,X
        saved = b
        t = a                                                                 # TFR A,B
        for _ in range(3):                                                    # ASRB ; RORA
            c = t & 1; t = ((t >> 1) | (t & 0x80)) & 0xFF
            c_new = a & 1; a = ((a >> 1) | (c << 7)) & 0xFF; c = c_new
        b = saved                                                             # PULS B
        a ^= v                                                                # EORA ,X
        c = cmpx_c(x, end)
        if x == end:
            break
        x += 1
        c = cmpx_c(x, SKIP_SHX)
        if x == SKIP_SHX:
            x = RESUME
    return s8, x8, r8, a, b


def entries(rom):
    for i in range(ENTRIES):
        e = TABLE + STRIDE * i
        yield e, int.from_bytes(rom[e + 5:e + 7], 'big'), int.from_bytes(rom[e + 7:e + 9], 'big'), rom[e + 9], rom[e + 10]


def main():
    global TABLE, ENTRIES, STRIDE, LAST, SKIP_SUMXOR, SKIP_ROT, SKIP_SHX, RESUME
    args = [a for a in sys.argv[1:]]
    for flag, idx in (('--table', 0), ('--entries', 1), ('--stride', 2)):
        if flag in args:
            v = int(args[args.index(flag) + 1], 0)
            TABLE, ENTRIES, STRIDE = [(v, ENTRIES, STRIDE), (TABLE, v, STRIDE),
                                      (TABLE, ENTRIES, v)][idx]
            del args[args.index(flag):args.index(flag) + 2]
    LAST = TABLE + STRIDE * (ENTRIES - 1)
    SKIP_SUMXOR, SKIP_ROT, SKIP_SHX, RESUME = LAST, LAST + 2, LAST + 3, LAST + 5
    sys.argv = [sys.argv[0]] + args
    rom = bytearray(open(sys.argv[1], 'rb').read())
    fix = '--fix' in sys.argv
    # BSB 0.4 has a ROM option byte that disables the whole check; other games
    # may not, so this is printed as a hint rather than acted on.
    print(f'$67CA = ${rom[0x67CA]:02X} (in BSB 0.4, bit 1 set = self-check disabled)')
    ok = True
    # the last entry covers the table itself, so fix the others first
    for e, start, end, code, skip in entries(rom):
        want = compute(rom, start, end)
        have = tuple(rom[e:e + 5])
        match = want == have
        ok &= match or bool(skip)
        # An entry with skip set is not checked by the machine, so its stored bytes
        # are usually $FF and "MISMATCH" there means nothing - say so, or every fresh
        # ROM looks broken on first inspection.
        verdict = 'OK' if match else ('not checked (skip set)' if skip else 'MISMATCH')
        print(f'entry ${e:04X}: ${start:04X}-${end:04X} alarm ${code:02X} skip={skip} '
              f'stored={bytes(have).hex(" ")} computed={bytes(want).hex(" ")} {verdict}')
    if fix:
        out = sys.argv[sys.argv.index('--fix') + 1]
        # Only active (skip == 0) entries, in table order: the last one covers the
        # table itself. Its own bytes are only partly excluded (sum/xor skip
        # $FFD1-5, rot skips $FFD3-5, shx skips $FFD4-5), so rot includes the
        # new sum/xor and shx includes sum/xor/rot: write them in that order.
        for e, start, end, code, skip in entries(rom):
            if skip:
                continue
            s8, x8, _, _, _ = compute(rom, start, end)
            rom[e], rom[e + 1] = s8, x8
            rom[e + 2] = compute(rom, start, end)[2]
            rom[e + 3], rom[e + 4] = compute(rom, start, end)[3:5]
        open(out, 'wb').write(rom)
        print('wrote', out)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
