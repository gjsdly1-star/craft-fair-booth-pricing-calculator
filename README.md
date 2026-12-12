# Craft fair booth profit calculator

**A free, dependency-free calculator for what a booth has to sell before it pays for itself.** One file, nine crafts and three shapes of fair: the break-even pieces, the pace one sale has to happen at through the day, the profit at the sales you expect, and what the day pays an hour once the prep hours are paid too.

[![tests](https://github.com/gjsdly1-star/craft-fair-booth-pricing-calculator/actions/workflows/test.yml/badge.svg)](https://github.com/gjsdly1-star/craft-fair-booth-pricing-calculator/actions/workflows/test.yml)
[![MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)
[![python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](boothcalc.py)

```
$ python3 boothcalc.py
CRAFT FAIR BOOTH — Laser cutting & engraving at $350 craft fair, 2 days
==================================================================
Piece            Acrylic blank, 3 mm, $1.40 material, 6 min, $35/h labour, 3% rejects
Cost a piece     $6.55  (labour $3.50, scrap 1.031x, packaging $1.50)

PRICE
  Tag on the table          $15.00
  Card fee a sale           $0.49
  Keeps a sale              $7.96  (53.1% of the tag)

THE DAY
  Booth, travel, other      $465.00
  Prep hours (4 h at the same rate) $140.00
  Fixed cost of the day     $605.00
  Hours at the booth        12

BREAK-EVEN
  Pieces                    77
  A day                     39 pieces
  Pace                      a sale every 9.4 minutes (6.42 an hour)
  Revenue to get there      $1,155.00

AT 45 SALES
  Profit                    -$246.87
  Pay an hour (prep paid)   -$15.43
  Margin                    -36.6%

STOCK
  On the table              60 pieces, $393.09 of cost
  Sold through              75.0%
  Left over                 15 pieces, $98.27 tied up
  Short of break-even       17 pieces

WATCH OUT
  - Break-even is 77 pieces and the table holds 60 — this fair cannot pay for itself without a second box.
  - At 45 pieces the day loses $246.87 — the booth costs $605.00.
  - That is a sale every 9 minutes through the day — a busy fair, not a normal one.
```

## The booth costs the same whether the piece is $15 or $44.50

Nine crafts, one $350 two-day fair, the same 12 selling hours and the same $605 fixed cost — the fee, the travel, $25 of other costs and four setup hours at the maker's own rate. Every figure is printed by the CLI and reproduced to the cent by CraftQuote's booth engine (see [Verified numbers](#verified-numbers)).

| Craft | Cost a piece | Tag at 55% | Keeps a sale | Break-even | A sale every | Profit at the fair's expected sales | Pay an hour |
|---|---:|---:|---:|---:|---:|---:|---:|
| Laser cutting & engraving | $6.55 | $15.00 | $7.96 | **77 pcs** | 9.4 min | **−$246.87** | −$15.43 |
| 3D printing | $57.43 | $128.00 | $67.14 | 9 pcs | 80.0 min | $2,456.17 | $153.51 |
| CNC machining & routing | $19.84 | $44.50 | $23.40 | 28 pcs | 25.7 min | $408.04 | $25.50 |
| Embroidery & apparel | $11.91 | $26.50 | $13.80 | 43 pcs | 16.7 min | $35.85 | $2.24 |
| Custom apparel (DTF) | $4.32 | $10.00 | $5.32 | 109 pcs | 6.6 min | −$337.73 | −$21.11 |
| Stickers & goods | $2.34 | $5.50 | $2.92 | 194 pcs | 3.7 min | −$433.53 | −$27.10 |
| Woodworking | $44.15 | $98.50 | $51.69 | 13 pcs | 55.4 min | $1,701.19 | $106.32 |
| Resin & candles | $47.45 | $105.50 | $55.20 | 11 pcs | 65.5 min | $1,899.22 | $118.70 |
| Custom bakery | $14.23 | $32.00 | $16.84 | 34 pcs | 21.2 min | $192.90 | $12.06 |

Read the two ends of that table against each other. The laser piece at **$15** has to sell **77 times** to pay a $605 day — one sale every 9 minutes, all weekend, before the maker earns a cent. The CNC piece at **$44.50** needs 28. The booth fee did not change; the ticket did.

```bash
python3 boothcalc.py --compare            # the table above
python3 boothcalc.py --compare --csv      # the same table as CSV
```

## The same fair, three sizes

| Fair | Fixed cost of the day | Break-even | A sale every | Profit at 45 sales | Pay an hour |
|---|---:|---:|---:|---:|---:|
| $150 village fair, 1 day | $330 | 42 pcs | 8.6 min | −$75.33 | −$8.37 |
| $350 craft fair, 2 days | $605 | 77 pcs | 9.4 min | −$246.87 | −$15.43 |
| $900 art fair, 3 days | $1,430 | 180 pcs | 6.0 min | −$872.91 | −$36.37 |

```bash
python3 boothcalc.py --fairs              # the laser piece at all three
python3 boothcalc.py --craft cnc --fair art
```

A bigger fair is not a better fair. The $900 booth needs 180 pieces of that laser work — 2.3 times the $350 one — and the day is only half again as long.

## The one comparison worth printing

Same $350 fair, same 60 pieces on the table, same 45 sales — only the ticket price moves:

| Craft | Tag | Keeps a sale | Fixed cost | Break-even | Profit at 45 sales |
|---|---:|---:|---:|---:|---:|
| Laser cutting & engraving | $15.00 | $7.96 | $605 | 77 pcs | **−$246.87** |
| CNC machining & routing | $44.50 | $23.40 | $645 | 28 pcs | **+$408.04** |

The CNC row carries $40 more of fixed cost — a longer setup at a higher rate — and still comes out $655 ahead. That gap is the whole argument for bringing fewer, dearer pieces to a fair, and it is arithmetic, not taste.

## Quick start

Python 3.9 or newer, standard library only. No `pip install`, no account, no key, no network call.

```bash
git clone https://github.com/gjsdly1-star/craft-fair-booth-pricing-calculator.git
cd craft-fair-booth-pricing-calculator

python3 boothcalc.py                     # the reference row above
python3 boothcalc.py --crafts            # the nine crafts, their material and defaults
python3 boothcalc.py --craft resin-candles --fair art

# your own day: a $500 fee, 2 days, 7 hours a day, 5 setup hours at $40/h,
# 80 pieces on the table, 50 sales expected, a $34 price you actually use
python3 boothcalc.py --craft cnc --fee 500 --days 2 --hours 7 --setup-hours 5 \
    --labor-rate 40 --stock 80 --expect 50 --rack-price 34
```

Useful flags:

| Flag | What it does |
|---|---|
| `--craft` | `laser`, `print3d`, `cnc`, `embroidery`, `dtf`, `stickers`, `woodworking`, `resin-candles`, `bakery` |
| `--fair` | `village` ($150/1 day), `craft` ($350/2 days), `art` ($900/3 days) |
| `--material`, `--packaging`, `--minutes`, `--labor-rate`, `--failure` | the piece: material and packing cost, hands-on minutes, your rate, reject rate |
| `--margin`, `--step` | the tag: target margin (default 55%) and the rounding step (default $0.50) |
| `--rack-price` | the price you actually put on the table; it wins over the margin price |
| `--fee`, `--travel`, `--other`, `--days`, `--hours`, `--setup-hours` | the day |
| `--stock`, `--expect` | pieces on the table, sales you expect |
| `--card-pct`, `--card-fixed` | the card reader at the stall (default 2.6% + $0.10) |
| `--compare`, `--fairs`, `--crafts` | all nine crafts at one fair, one craft at three fairs, the craft list |
| `--json`, `--csv` | the result for a spreadsheet or another script |

### The browser version

Open [`index.html`](index.html) — double-click it, no server, no build. The same arithmetic with the nine crafts and three fairs as buttons, the break-even bar against the stock you bring, and the warnings as you type. It talks to no server and stores nothing.

## The maths, in full

One piece:

```
labour a piece   = minutes / 60 × your rate
unit cost        = (material + labour a piece) / (1 − reject rate)
cost a piece     = unit cost + packaging
```

One sale:

```
tag              = cost a piece / (1 − margin), rounded up to the step
card fee         = tag × card % + card fixed
keeps a sale     = tag − card fee − cost a piece
```

The day:

```
prep             = setup hours × your rate          (setup and packing are work)
fixed cost       = booth fee + travel + other + prep
break-even       = ceil(fixed cost / keeps a sale)
pace             = break-even / (days × hours a day)
pay an hour      = (sales × keeps a sale − fixed cost) / (selling hours + setup hours)
```

Three things the arithmetic insists on, and a seller usually misses:

- **The card reader is a per-sale cost.** 2.6% + $0.10 on a $15 tag is 3.3% of it, and it comes out of the same keeps-a-sale figure that pays the booth.
- **Prep hours are paid hours.** Four setup hours at $35 is $140 of the day before the doors open. A fair with a $150 fee and six setup hours is dearer than it looks.
- **Break-even is a ceiling.** 76.9 pieces is 77 pieces; a booth that needs half a sale more has not broken even.

## Verified numbers

None of the tables above is hand-worked. They are the output of [CraftQuote](https://craftquote-14u.pages.dev/tools/craft-fair-booth-profit-calculator)'s booth engine for the same inputs, and `tests/test_boothcalc.py` asserts this repository still reaches the same cent — the nine crafts at the $350 fair, the same craft at three fairs, and the 45-sale comparison:

```bash
python3 tests/test_boothcalc.py     # 27 tests: reference rows, rules, page, CLI
```

The page's JavaScript is run through QuickJS in that suite and checked against the Python for **all 27 craft/fair pairs**, so `index.html` cannot quietly disagree with the CLI.

## What this free tool does not model

It prices **one craft at one booth per run**. Outside this file:

- several crafts on the same table, sharing one fee and one set of stock
- the sales curve — a Saturday morning against a Sunday afternoon, which is what decides the pace
- wholesale orders taken at the fair, and the deposit that comes with them
- the travel as time rather than money, and the days off either side
- sales tax collected at the stall

Those are in [CraftQuote's 10 free online tools](https://craftquote-14u.pages.dev/) — each one no account and no card:

| Free tool | What it adds to this file |
|---|---|
| [Laser cutting cost calculator](https://craftquote-14u.pages.dev/tools/laser-cutting-cost-calculator) | power, machine time and sheet yield for the laser piece |
| [3D print cost calculator](https://craftquote-14u.pages.dev/tools/3d-print-cost-calculator) | a gram of filament to a finished part |
| [CNC router cost calculator](https://craftquote-14u.pages.dev/tools/cnc-router-cost-calculator) | job time and bit life |
| [Embroidery stitch pricing](https://craftquote-14u.pages.dev/tools/embroidery-stitch-pricing-calculator) | stitch count to a price |
| [Sticker & decal pricing](https://craftquote-14u.pages.dev/tools/sticker-decal-pricing-calculator) | sheet yield and waste |
| [Candle & soap batch calculator](https://craftquote-14u.pages.dev/tools/candle-soap-batch-calculator) | the pot, not the piece |
| [Resin & epoxy cost calculator](https://craftquote-14u.pages.dev/tools/resin-epoxy-cost-calculator) | mix ratio to the millilitre |
| [Wholesale craft pricing](https://craftquote-14u.pages.dev/tools/wholesale-craft-pricing-calculator) | the 50% trade discount test |
| [Craft platform profit](https://craftquote-14u.pages.dev/tools/craft-platform-profit-calculator) | Etsy, Shopify, Gumroad and direct, side by side |
| [Craft fair booth profit](https://craftquote-14u.pages.dev/tools/craft-fair-booth-profit-calculator) | this calculator, in the browser, with your saved material library |

The paid app does what one file cannot: **saved materials, a quote sheet, a customer PDF without the margin on it, and the booth day kept with the rest of the shop's numbers** — $12/month at [craftquote-14u.pages.dev](https://craftquote-14u.pages.dev/) or [gjsdly.gumroad.com/l/craftquote-pro](https://gjsdly.gumroad.com/l/craftquote-pro), or $29 once for a lifetime licence.

The free PDF + CSV kit has all nine crafts priced at three fairs, the Etsy fee table and the channel comparison, and costs **$0**: [Craft seller pricing, Etsy fees & booth break-even](https://gjsdly.gumroad.com/l/craftquote-pricing-booth-kit).

This repository is free and MIT-licensed on purpose: take it apart, change the card fee to your reader's, ship it inside your own tooling.

## Contributing

Card fees and booth costs move. A correction is a one-line change in `boothcalc.py` (`CARD_PCT`, `CARD_FIXED`, `FAIRS`) plus the same numbers in `index.html` — the test suite names whichever one you forgot. A pull request with the reader's published rate or the fair's own fee sheet is the fastest kind to accept.

## Licence and disclaimer

[MIT](LICENSE). A planning estimate, not a promise about your fair: the traffic, the weather and the table placement decide the sales, and the fee you type decides the day. Figures exclude sales tax, accommodation and the value of the pieces that come home unsold.
