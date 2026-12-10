# Andy Loves Flo: 5p conversion (AL4 5.1)

A modified program ROM for the Barcrest/BWB MPU4 fruit machine **Andy Loves Flo**, and a write-up of how the game works.

AL4 5.1 is the 5p program AL4 2.1 changed for a cabinet whose glass shows **10p 20p 40p 60p £1** with a **£5** jackpot
panel, and which pays out from a **10p tube and a £1 tube** (the tube setup of the 2p machine). It also raises the heart streak's
values and how often it starts when the machine is behind. Measured in MAME at the default 84% (4 × 5,000 plays
each): a player who chases the hearts gets **84%**, held at the setting; a careless player about **80%**; nobody gets ahead of
the setting for long (`docs/how-it-works.md`, section 7).

| File | |
|---|---|
| `rom/al4_5.1.p1` | the program ROM (64K, burn to a 27C512). SHA-1 `7820a41405c032196d9b2d1205d3ea76108a2705` |
| `docs/how-it-works.md` | how the game works: stake, prizes, the compensator's bands, keep chances, streak entry and pay odds, payout tubes, measured results, checks before use |
| `docs/rom-changes.md` | every byte changed from AL4 2.1, with what it does |
| `tools/make_rom.py` | rebuilds AL4 5.1 from a stock AL4 2.1 dump and checks the SHA-1 |
| `tools/romsign.py` | verifies or re-signs an MPU4 ROM's self-check |

The sound ROM (`alfsnd0.1`) is unchanged.

**In MAME:** put `al4_5.1.p1` into a copy of `m4andyfl.zip` under the name `andy loves flo 05a 4 2-1` (MAME will warn that the
checksum differs, which is expected).

**On a machine:** read section 8 of `docs/how-it-works.md` first. The first boot clears battery RAM, and which tube pays which
coin must be checked on the cabinet, because MAME does not model the tubes.

**Known issue:** during a streak, or a win given by a nudge feature, the prize paid does not match the glass (mixed 7s pay £1, not
10p). Payback is unaffected. Section 9 of `docs/how-it-works.md` explains the cause and the options for a fix.

For private, home and preservation use. Andy Loves Flo, its program and its sounds are the work of their original makers.

## Credits

Decoding, ROM changes and write-up by [Keith Hards](https://pennyfalls.com).

This is for home use only. Andy Loves Flo, its program and its sounds are the work of their original makers. The author of this work has no connection with Barcrest, BWB, or any other company that made or sold the game.
