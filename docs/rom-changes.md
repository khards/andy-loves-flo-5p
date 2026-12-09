# AL4 5.1: every byte changed from AL4 2.1

Base: Andy Loves Flo **AL4 2.1** (5p), 64K program ROM, SHA-1 `944be6fff70439077a9c0d858e76806e0317585c`
(MAME `m4andyfl`, file `andy loves flo 05a 4 2-1`).
Result: **AL4 5.1**, SHA-1 `7820a41405c032196d9b2d1205d3ea76108a2705` (`rom/al4_5.1.p1`).
`tools/make_rom.py` applies exactly these changes to a stock dump and checks the result.

Values are in 10p units unless said.

| Address | Stock | AL4 5.1 | What it is |
|---|---|---|---|
| `$5FD4` | `04 08 0A 14 28 28` | `01 02 04 06 0A 32` | prize ladder: 40p 80p £1 £2 £4 £4 → 10p 20p 40p 60p £1 £5 |
| `$A63F` | `04` | `0A` | streak award bit 01 (word `:A61F`): 40p → £1 |
| `$77C4` | `04` | `0A` | value map `:77B7`, code 01: 40p → £1 |
| `$77D4` | `08` | `0E` | code 02 (award bit 02): 80p → £1.40 |
| `$77E4` | `0A` | `18` | code 04 (award bit 04): £1 → £2.40 |
| `$7804` | `28` | `1E` | code 10 (award bit 10): £4 → £3 |
| `$8743` | `04 02 01 00 00` | `28 0A 05 00 00` | streak entry row, mixed hearts (41), % by band 0-4 |
| `$874C` | `04 02 00 00 00` | `28 0A 00 00 00` | streak entry row, two red hearts (81) |
| `$8755` | `08 04 00 00 00` | `50 14 00 00 00` | streak entry row, two blue hearts (121) |
| `$9F30` | `04 08 0A 14 28 28 28` | `0A 0E 18 14 1E 28 28` | valid win values checked by `:9F37`; must match the award values, or the program stops with `WIN VAL COCKUP` |
| `$3765` | `02` | `01` | cash tube (descriptor `$3762`, tube 05) coin value: 20p → 10p |
| `$99F3` | `63 BF` | `63 B4` | in `:99E9`, `?6E0C @ DUP :68B1 1 AND +` → `... 0 AND +`: no rounding of an odd bank up to 20p |
| `$FF2D` | `32 2E 31` | `35 2E 31` | version text ` AL4 2.1` → ` AL4 5.1` |
| `$190B` | `32 31` | `35 31` | version table, current entry `21` → `51` (checked at boot by the code at `$42E8`) |
| `$FFD1` | `70 BC AD 48 48` | `13 DD 15 BB F2` | self-check signature for `$1400-$FFFF`, recomputed |

`tools/romsign.py ROM` prints the stored and computed signature of any ROM.

Unchanged, for reference: award bit 08 stays £2 (`$77F4` = `14`), award bit 20 stays £4 (constant `?6B76` = `28`), the band
thresholds (`$8480`), the keep-or-remove rows (`86A6`, `869D`, `8694`) and the reel strips.
