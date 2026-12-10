# Andy Loves Flo: how it works, and the AL4 5.1 conversion

Andy Loves Flo is a Barcrest/BWB MPU4 fruit machine (6809 processor, 64K program ROM, OKI sample sound ROM `alfsnd0.1`).
This document describes the 5p program **AL4 2.1** as decoded from its ROM, and the changes made in **AL4 5.1**: a 5p program for a
cabinet whose glass shows **10p 20p 40p 60p £1** and a **£5** jackpot panel, and that pays from a **10p tube and a £1 tube**.

Everything here was found by decoding the program and then measuring it in MAME (`m4andyfl`). Where a statement comes from
reading the code but has not been proven by a test, it says so.

## 1. The machine at a glance

| | Stock AL4 2.1 | AL4 5.1 |
|---|---|---|
| Stake | 5p | 5p |
| Line prizes (the ladder) | 40p 80p £1 £2 £4 £4 | **10p 20p 40p 60p £1 £5** |
| Heart streak total, per colour (over 1-3 plays) | 40p-£1 / 40p-£4.80 / 40p-£8.80 | **£1-£2.40 / £1-£5.40 / £1-£8.00** |
| Most paid on one play | £4 | **£5** (the line jackpot; a streak play pays at most £4) |
| Streak entry, band 0 | 4% / 4% / 8% | **40% / 40% / 80%** (× the play-counter draw, section 4) |
| Payout tubes (cash) | 20p and £1 | **10p and £1** |
| Percentage | 70-98% by key or DIL switch, default 84% | unchanged |
| Version on the alpha at boot | ` AL4 2.1` | ` AL4 5.1` |

Amounts inside the program are kept in **10p units** (1 = 10p, 10 = £1, 50 = £5).

## 2. A play

- **Reels.** Three reels of 16 stops and one win line. A win is a **pair**: any two of the three reels showing a paying symbol on
  the line (which symbol pays which ladder step is not mapped in this document).
- **Hearts.** Each reel carries a red heart and a blue heart. Reels 1 and 3: red at stop 0, blue at stop 10. Reel 2: blue at
  stop 6, red at stop 14 (stop = MAME reel position / 4096). A heart counts when it is **in view**: on the line or one row above or below.
- **Nudges** move a reel one stop. **Holds** are offered on some plays (hold lamps lit with Start).
- **Super hold / skill stop.** On some plays the reels rock one stop up and down until each is held; each hold button toggles its
  reel, and Start stays dark until all three are held.
- **Three hearts in view never happened** in 1,867 automated plays, where about 100 would be expected by chance. The program
  steers away from it.

## 3. The compensator and its bands

The program keeps an account (the ROM calls it `CAS COMP`, RAM `$075B`, signed, in pence × 100):

- every 10p staked (every second 5p play) takes off **10p × target %** (840 = 8.4p at 84%, so 4.2p a play on average);
- each prize adds its value (£1 adds 10000).

So the account is "paid out minus what should have been paid out". The program compares it with four thresholds (`$8480`) and
puts itself in one of five **bands**. Every percentage table in the game has one entry per band.

| Band | Account | What it means | Stock payback with the account held in this band |
|---|---|---|---|
| 0 | below -£2.00 | the machine owes the players | 115% |
| 1 | -£2.00 to -£1.00 | | 50% |
| 2 | -£1.00 to +£1.00 | about even | 22% |
| 3 | +£1.00 to +£2.50 | | 12% |
| 4 | above +£2.50 | it has overpaid | 0% (nothing) |

The window is only about £4.50 wide, so the machine spends most of its time in band 0 (generous) and pays almost nothing after a
big win until it has worked it off. At 84% the account falls by 420 a play (4.2p):

| Win (account starting near 0) | Plays dead in band 4 | Plays until below +£1 | Plays until back below -£1 |
|---|---|---|---|
| £1 | 0 | 0 | about 48 |
| £3 | about 12 | about 48 | about 95 |
| £5 (AL4 5.1 jackpot) | about 60 | about 95 | about 143 |
| £8 (the largest streak) | about 131 | about 167 | about 214 |

**The target percentage** comes from the Percentage Key, or from the top four bits of DIL switch bank 1 when no key is fitted:
settings 1 to 15 give 70% to 98% in 2% steps, and 0 acts as 84%. The Stake Key and Jackpot Key are read but change nothing
(runs with different keys were byte-identical).

### Keep or remove a line win

Before a line win is paid, a random draw decides whether to **keep** it; a removed win is nudged or stepped away. The chance
depends on the win's size and the band (word `:B79C`, proven by patching the rows: raising a row raises the wins of that size):

| Line win | Row | Band 0 | 1 | 2 | 3 | 4 | AL4 5.1 prizes in this row |
|---|---|---|---|---|---|---|---|
| 10p-90p | `86A6` | 90% | 80% | 70% | 60% | 0 | 10p 20p 40p 60p |
| £1-£3.90 | `869D` | 60% | 40% | 20% | 0 | 0 | £1 |
| £4 and over | `8694` | 4% | 0 | 0 | 0 | 0 | £5 |

So the £5 line jackpot is kept only in band 0, and then only 4 times in 100. These rows are unchanged in AL4 5.1: raising them
was tried and it **killed the streak** (removed line wins are what lead into the heart feature).

## 4. Hearts and the streak

### The marker

When two reels have a heart in view, the line produces a **marker** instead of an ordinary win (word `:7728`, values from `:77B7`):

| Hearts in view | Marker | The streak it can start |
|---|---|---|
| one red and one blue | 41 | the smallest |
| two red | 81 | middle |
| two blue | 121 | the biggest |

The glass says nothing about which colour pays more; "blue is the big one" is players' knowledge.

### Will the streak start?

The marker goes through the same keep-or-remove draw as a line win, with its own row (words `:B778 :B753 :B72E`). It is kept if
**both** of these pass:

1. a random percentage below the colour's **entry row** for the current band;
2. a random percentage below `min(100, 50 + k × max(0, counter − threshold))`, where the counter counts plays since that colour
   last started (read from the code, not yet proven by test). Below the threshold this is a flat 50%; past it, it rises to certain.

| Marker | Entry row, stock (band 0..4) | Entry row, AL4 5.1 | Threshold | k |
|---|---|---|---|---|
| 41 mixed | 4 2 1 0 0 | **40 10 5 0 0** | 250 plays | 10 |
| 81 two red | 4 2 0 0 0 | **40 10 0 0 0** | 150 plays | 20 |
| 121 two blue | 8 4 0 0 0 | **80 20 0 0 0** | 110 plays | 20 |

**The odds a marker starts a streak in AL4 5.1** (row × counter draw; the lower figure while the colour's counter is under its
threshold, the higher once it is well past):

| Marker | Band 0 | Band 1 | Band 2 | Bands 3-4 |
|---|---|---|---|---|
| 41 mixed | 20-40% | 5-10% | 2.5-5% | never |
| 81 two red | 20-40% | 5-10% | never | never |
| 121 two blue | 40-80% | 10-20% | never | never |

(Stock: blue 4-8% in band 0.) Only band 0 was raised: band 1 is where the machine holds a skilful player at the 84% line, so it
was left as AL4 5.0 had it (section 7).

### What a streak pays

Word `:9E3D` picks one of **150 scripts** (`$9562`, pointer table `$9847`): scripts 0-49 for the mixed marker, 50-99 for two
red, 100-149 for two blue, at random within the group. A script is a list of steps, and each step is one or more **awards**.
Each award bit pays a fixed amount:

| Award bit | 01 | 02 | 04 | 08 | 10 | 20 |
|---|---|---|---|---|---|---|
| Stock | 40p | 80p | £1 | £2 | £4 | £4 |
| AL4 5.1 | **£1** | **£1.40** | **£2.40** | £2 | **£3** | £4 |

**Each step is one play.** The first step pays on the play that won the marker; every further step is paid on the next play,
which takes a stake (5p) from the credits like any other play, with the feature lamps lit (seen in MAME: a £6.40 streak, script
108, paid £2.40 on the marker play and £4 on the next, and credits fell by one between them). A step with two awards pays both on
the same play. So a streak never pays more than its largest step on any one play:

| | Stock | AL4 5.1 |
|---|---|---|
| Scripts of 1 / 2 / 3 steps (plays) | 103 / 43 / 4 | the same scripts |
| Largest step (most on one play) | £4 | **£4** |
| Largest streak | £8.80 (script 134: 80p, £4, £4) | **£8.00** (script 134: £2, £3, £3) |
| Streaks over £5 | 3 of 150 scripts | 11 of 150, all of them 2 or 3 plays |

The £5 line jackpot remains the most the machine pays on a single play.

A streak pays the sum of its steps. Over the 50 scripts of each colour:

| Marker | Stock: least / average / most | AL4 5.1: least / average / most |
|---|---|---|
| 41 mixed | 40p / 51p / £1 | £1 / £1.12 / £2.40 |
| 81 two red | 40p / £1.35 / £4.80 | £1 / £2.12 / £5.40 |
| 121 two blue | 40p / £2.80 / £8.80 | £1 / £3.83 / £8.00 |

**The odds of each streak total in AL4 5.1** (each of the colour's 50 scripts equally likely):

| Marker | £1-£1.40 | £2-£2.80 | £3-£3.80 | £4-£4.80 | £5-£5.80 | £6-£8 |
|---|---|---|---|---|---|---|
| 41 mixed | 98% | 2% | | | | |
| 81 two red | 48% | 26% | 16% | 4% | 6% | |
| 121 two blue | 8% | 16% | 22% | 32% | 10% | 12% |

No script repeats the largest award three times, and no chained streak was ever seen.

**For a player:** nudge hearts into view whenever possible, two blue best. Automated play that did this got more streaks and a
higher payback than play that ignored the hearts (section 7).

## 5. Payout and tubes

The payout is native 6809 code (from `$37D1`). It pays from **tube descriptors**, 17 bytes each. Byte +3 is the coin's value in
10p units; bytes +5/+6 are the register the tube pays from:

| Descriptor | Tube | Stock coin | AL4 5.1 coin | Pays from |
|---|---|---|---|---|
| `$3762` | 05 | 20p | **10p** | cash (`$0208`) |
| `$3773` | 04 | £1 | £1 | cash (`$0208`) |
| `$3784` | 03 | 20p | 20p | `$020A` (probably tokens) |
| `$3795` | 02 | 20p | 20p | `$020A` |

The cash payout pays **£1 coins while £1 or more is owed, then the small tube** for the rest. AL4 5.1's small tube is 10p, so
any amount can be paid. `$020A` stayed at zero in every recorded state, so a cash-only setup should never use tubes 03 and 02.

**Why the conversion needed this.** The 5p program pays from 20p tubes; the 2p program pays from a 10p tube. Every stock 5p prize
is a multiple of 20p, so stock never owes an odd 10p. With the glass's 10p prize and 20p tubes, the machine is left owing 10p it
cannot pay: it stops with **CALL MANAGER** on the alpha and the digits alternating `CALL` / `0.10`, waiting for a hand pay. The
Refill Key does not clear it. AL4 5.1 makes the small tube 10p and removes a place where the program rounded an odd amount up to
whole 20p (word `:99E9`).

## 6. Settings and identity

- Version text ` AL4 5.1` (at `$FF28`), and the version table's current entry (`$190B`) changed to match. The table also lists
  older versions; 2.2, 2.3 and 2.4 are in it, which is why the conversion is numbered 5.x and not 2.2.
- At boot the program compares the version digits with that table (mismatch: alarm `$17`), then the game ID `AL4` with the one in
  battery RAM. A machine whose battery RAM holds another game or version **clears its RAM on the first boot**: meters,
  percentage history and the compensator start from zero.
- The ROM's self-check (descriptor `$FFD1`, covering `$1400-$FFFF`) is re-signed; the machine raises alarm `$12` on any ROM that
  is not.

## 7. Measured results and the target

The "plain" player takes any hold offered and nudges without a plan. The "heart" player nudges hearts into view when it can,
otherwise nudges two into view, and holds reels showing a heart. All runs at the default 84% setting.

**How the target is reached.** There is no fixed number of plays: the account is permanent (battery RAM), and after any number
of plays the payback is 84% + account ÷ total staked. In each band the machine pays some rate; if band 0 pays a player more than
84% and band 1 less, the account settles at the band 0/1 line (−£2) and that player gets 84% in the long run, wherever the band
lines are. If band 0 pays less than 84%, the account falls for ever and the player gets band 0's rate. The account belongs to the
machine, not the player: over its life the machine pays 84% or band 0's rate for its actual mix of players, whichever is lower.
The design aim: a skilful player (chasing hearts) reaches 84% but cannot beat it; a careless player gets less.

**AL4 5.0 (the previous step, not released).** 4 × 2,000 plays per player:

| Player | Payback | A win every | Streak every | Account at 2,000 plays |
|---|---|---|---|---|
| Plain | 57%, 58%, 69%, 75% (mean 65%) | 19-21 plays | 74-167 plays | −£9 to −£27, falling |
| Hearts | 68%, 73%, 81%, 81% (mean 76%) | 18-21 plays | 67-143 plays | −£3 to −£16 |

With the account pinned: heart player in band 1 57% (below 84%: the cap works); band 0 about 75% ± 5 for either player, below
84%, so the account drifted down for everyone. A 2,000-play run swings about ±10 points on luck alone (one play can pay 128
times its stake). AL4 5.1 doubles the band 0 streak entry to lift band 0 above 84% for a heart player.

**AL4 5.1** (this ROM). 4 × 5,000 plays per player, at the default 84%:

| Player | Payback (4 runs) | Mean | A win every | Streak every | Streak share of stake | Account at 5,000 plays |
|---|---|---|---|---|---|---|
| Hearts | 84%, 84%, 84%, 85% | **84%** | 18-20 plays | 69-81 plays | 43-49% | −£0.77 to +£1.92 (held at the line) |
| Plain | 76%, 80%, 81%, 82% | **80%** | 18-19 plays | 78-85 plays | 35-41% | −£4 to −£19 (drifting down) |

- **The skilful player gets the setting, and no more.** All four heart runs ended within £2 of the 84% line. The most any heart
  run was ever ahead of it was £5.52, briefly. The machine spent about half its time in band 0, a fifth in band 1, and the rest in
  the higher bands.
- **The careless player gets less**: about 80%, with the account sliding down in two of the four runs.
- Across 20,000 heart plays: 268 streaks (one every 75 plays): 179 mixed (average £1.14), 44 two red (average £2.15, up to
  £5.40) and 45 two blue (average £3.52, up to £6.40).

Amounts credited on one play, heart player, 20,000 plays (a streak of two or three steps appears here as two or three amounts):

| 10p | 20p | 40p | 60p | £1 | £1.40 | £2 | £2.40 | £3 | £3.40 | £3.80 | £4 | £5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 211 | 146 | 189 | 89 | 211 | 78 | 36 | 35 | 20 | 4 | 3 | 24 | 1 |

A win (any amount) comes about once every 19 plays; the longest wait seen without one was 158 plays.

## 8. Before relying on it in a cabinet

MAME does not model the tubes, so these must be checked on the machine:

1. **Which tube pays which coin.** The program drives tube 05 for 10p and tube 04 for £1. Pay a small win and a £1+ win (or use
   the service tube test) and watch which tube fires. If they come out swapped, it is a one-byte change.
2. **The 10p tube is full and its level sensors work**, as before.
3. The alpha shows ` AL4 5.1` at boot, and the machine clears its RAM on the first boot.

The program ROM is 64K: burn it to a 27C512. The sound ROM is unchanged.

This build is for private, home or preservation use. A machine that takes money from the public must meet the rules for its
category, and this ROM has not been tested against them.

## 9. Known issue: streak and feature wins don't pay what the glass shows

**Found in play-testing (MAME, 2026-12-10):** during a streak, mixed 7s (10p on the glass) paid **£1.00**.

**Why.** The program has two prize tables:

- the **line ladder** (`$5FD4`), used for ordinary line wins;
- a **symbol value map** (word `:77B7`), used only for **streak steps** and for wins given by the **nudge features** (NUDGE UP,
  HOLD ALL FOR ONE, STEP WIN, SUPER HOLD and the like).

In stock AL4 2.1 the two are identical, so every win pays what the glass shows. AL4 5.1 set the line ladder to the glass
(10p 20p 40p 60p £1 £5) but set the symbol value map to £1, £1.40, £2.40, £2, £3, £4, so streaks would pay enough to reach 84%
(section 4, "What a streak pays"). So in a streak or a feature-given win, the reels show a symbol and pay a different amount:

| Glass position (symbol bit) | 01 (mixed 7s) | 02 | 04 | 08 | 10 (blue 7s) | 20 (red 7s) |
|---|---|---|---|---|---|---|
| Glass / line ladder | 10p | 20p | 40p | 60p | £1 | £5 |
| AL4 5.1 streak and feature pay | £1 | £1.40 | £2.40 | £2 | £3 | £4 |

The payback figures in section 7 are correct for the ROM as it is. Only the amount shown does not match the amount paid.

**The fix (a future AL4 5.2, not built):**

1. Set the symbol value map back to the glass: `$A63F` and `$77C4` 10 -> 1, `$77D4` 14 -> 2, `$77E4` 24 -> 4, `$77F4` 20 -> 6,
   `$7804` 30 -> 10 (10p units). Change its partners with it:
   - the check list at `$9F30`, which must list the same values in bit order, or the machine locks with `WIN VAL COCKUP`;
   - the reverse map `:7859` (value -> symbol, used by the features; its literals are still the stock 4 8 A 14 28);
   - the jackpot constant `?6B76` (£4 -> £5), used by `:77B7`, `:7859`, `:9FA4`, `:A7D4` and `:AFFB`.
2. Test a £5 award inside a streak in MAME before anything else. The program treats values above £4 (`CLIT 28 >`, in ten
   places) as heart markers, so a £5 step may be mistaken for one.
3. Rewrite the 150 streak scripts (pointer table `$9847`) using glass wins, one win per play, keeping each colour's 5.1
   average (£1.12 / £2.12 / £3.83), so the 84% tuning roughly holds. They can move to the free space at `$CEAE`-`$FE50`
   (about 12 KB), so their length is not a limit.
4. Measure again (4 × 5,000 plays each for the heart player and the careless player). The features will also pay glass
   values, which lowers the payback, so band 0's streak entry (section 4) may need raising again.

**The choice still to make: the shape of a streak.** Each extra step is one more play, and each play takes a 5p stake.

| Option | What a streak looks like | Length | Notes |
|---|---|---|---|
| A. Mostly £1 wins | blue 7s £1 steps, a small win or two mixed in; a red 7s £5 in some two-blue streaks | 1-5 plays | short, close to how 5.1 feels; needs the £5 test (step 2) |
| B. Climbing the ladder | runs of 10p, 20p, 40p, 60p, £1 | about 5-10 plays | long, many small wins; costs the player more stakes per streak |
| C. Leave it | as AL4 5.1 | 1-3 plays | the reels and the glass disagree during streaks and features |

Option A is the recommendation if the issue needs fixing.
