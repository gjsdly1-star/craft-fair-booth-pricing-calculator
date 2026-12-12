#!/usr/bin/env python3
"""Craft fair booth profit calculator — what the booth has to sell, and what the day pays.

A booth costs the same whether the piece on the table is $15 or $44. This file
answers the three questions a maker asks before paying an application fee:

  1. how many pieces the booth has to sell before the fee, the travel, the prep
     hours and the card fees are paid for,
  2. how much of the day's selling time one sale has to happen in, and
  3. what the day actually pays per hour once the prep hours are paid too.

The maths is taken, unchanged, from CraftQuote's own booth engine
(https://craftquote-14u.pages.dev/tools/craft-fair-booth-profit-calculator) and
every figure in the README is that engine's output. Standard library only, no
account, no key, no network call.

NOT FINANCIAL ADVICE. A planning estimate: the card fee and the fee you type are
the ones that decide the answer.

    python3 boothcalc.py                        # the reference row
    python3 boothcalc.py --craft cnc --fair art
    python3 boothcalc.py --compare              # nine crafts, one fair
    python3 boothcalc.py --fairs                # one craft, three fairs
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import sys

VERSION = "1.0.0"
VERIFIED = "2026-12-12"

# --------------------------------------------------------------------- crafts
# The nine products CraftQuote prices, with the first material of each. Every
# figure is a default a seller can overwrite on the command line.
CRAFTS = {
    "laser": {
        "label": "Laser cutting & engraving",
        "material": "Acrylic blank, 3 mm",
        "material_cost": 1.40, "packaging": 1.50, "minutes": 6.0,
        "labor_rate": 35.0, "failure": 3.0,
    },
    "print3d": {
        "label": "3D printing",
        "material": "PLA part, ~45 g",
        "material_cost": 1.00, "packaging": 2.00, "minutes": 120.0,
        "labor_rate": 25.0, "failure": 8.0,
    },
    "cnc": {
        "label": "CNC machining & routing",
        "material": "MDF blank, 12 mm",
        "material_cost": 2.50, "packaging": 3.00, "minutes": 18.0,
        "labor_rate": 45.0, "failure": 5.0,
    },
    "embroidery": {
        "label": "Embroidery & apparel",
        "material": "Structured cap blank",
        "material_cost": 4.50, "packaging": 1.20, "minutes": 12.0,
        "labor_rate": 30.0, "failure": 2.0,
    },
    "dtf": {
        "label": "Custom apparel (DTF)",
        "material": "DTF transfer, A4 sheet",
        "material_cost": 1.10, "packaging": 1.20, "minutes": 4.0,
        "labor_rate": 28.0, "failure": 5.0,
    },
    "stickers": {
        "label": "Stickers & goods",
        "material": "Gloss vinyl, A4 sheet",
        "material_cost": 0.85, "packaging": 0.60, "minutes": 2.0,
        "labor_rate": 25.0, "failure": 3.0,
    },
    "woodworking": {
        "label": "Woodworking",
        "material": "Pine board, 1x6x4 ft",
        "material_cost": 9.50, "packaging": 3.00, "minutes": 45.0,
        "labor_rate": 40.0, "failure": 4.0,
    },
    "resin-candles": {
        "label": "Resin & candles",
        "material": "Epoxy resin kit, 1 L",
        "material_cost": 32.00, "packaging": 1.80, "minutes": 20.0,
        "labor_rate": 30.0, "failure": 8.0,
    },
    "bakery": {
        "label": "Custom bakery",
        "material": "Cake box, 10 in",
        "material_cost": 1.80, "packaging": 1.50, "minutes": 25.0,
        "labor_rate": 25.0, "failure": 4.0,
    },
}

# ---------------------------------------------------------------------- fairs
# Three shapes of show: the village one-day table, the two-day craft fair, the
# three-day art fair. Stock is what fits in the car, not what you can make.
FAIRS = {
    "village": {
        "label": "$150 village fair, 1 day",
        "fee": 150.0, "travel": 60.0, "other": 15.0,
        "days": 1, "hours": 6.0, "setup_hours": 3.0,
        "stock": 40, "expect": 32,
    },
    "craft": {
        "label": "$350 craft fair, 2 days",
        "fee": 350.0, "travel": 90.0, "other": 25.0,
        "days": 2, "hours": 6.0, "setup_hours": 4.0,
        "stock": 60, "expect": 45,
    },
    "art": {
        "label": "$900 art fair, 3 days",
        "fee": 900.0, "travel": 240.0, "other": 80.0,
        "days": 3, "hours": 6.0, "setup_hours": 6.0,
        "stock": 110, "expect": 70,
    },
}

DEFAULT_CRAFT = "laser"
DEFAULT_FAIR = "craft"
CARD_PCT = 2.6
CARD_FIXED = 0.10


# ------------------------------------------------------------------ arithmetic
def _round(value: float, digits: int = 2) -> float:
    """Round half up, the way the engine's Math.round does (also for negatives)."""
    p = 10 ** digits
    return math.floor(value * p + 0.5) / p


def round_up_to(value: float, step: float) -> float:
    """The price a maker would put on the tag: 6.55 / 0.45 -> 14.56 -> 15.00."""
    if step <= 0:
        return value
    cells = math.ceil(_round(value / step, 8))
    return _round(cells * step, 2)


def _number(value, fallback: float = 0.0) -> float:
    if isinstance(value, bool) or value is None:
        return fallback
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str) and value.strip():
        try:
            return float(value)
        except ValueError:
            return fallback
    return fallback


def compute(raw: dict) -> dict:
    """One booth, one day — the engine's computeCraftFairBooth, in Python.

    Key names follow the engine where a reader would look for them
    (cost_per_unit, break_even_units, ...) so a number can be traced back.
    """
    i = raw or {}
    material = _number(i.get("material_cost"))
    packaging = _number(i.get("packaging"))
    minutes = _number(i.get("minutes"))
    labor_rate = _number(i.get("labor_rate"))
    failure = _number(i.get("failure"))
    margin = _number(i.get("margin"), 55.0)
    step = _number(i.get("step"), 0.5)
    rack = i.get("rack_price")
    rack = None if rack is None or rack == "" else _number(rack, 0.0)
    card_pct = _number(i.get("card_pct"), CARD_PCT)
    card_fixed = _number(i.get("card_fixed"), CARD_FIXED)
    fee = _number(i.get("fee"))
    travel = _number(i.get("travel"))
    other = _number(i.get("other"))
    days = max(1, int(_round(_number(i.get("days"), 1.0))))
    hours = _number(i.get("hours"))
    setup_hours = _number(i.get("setup_hours"))
    stock = max(0, int(_round(_number(i.get("stock")))))
    expected = max(0, int(_round(_number(i.get("expect")))))

    labor_per_unit = (minutes / 60.0) * labor_rate
    base = material + labor_per_unit
    scrap = 1.0 / (1.0 - failure / 100.0) if failure < 100 else float("inf")
    unit_cost = base * scrap
    cost_per_unit = unit_cost + packaging

    suggested = round_up_to(cost_per_unit / (1.0 - margin / 100.0), step)
    price = suggested if rack is None else rack

    card_fee = price * (card_pct / 100.0) + card_fixed
    keep = price - card_fee - cost_per_unit
    margin_pct = (keep / price) * 100.0 if price > 0 else 0.0

    hours_at_booth = days * hours
    prep = setup_hours * labor_rate
    fixed = fee + travel + other + prep

    if fixed > 0:
        if keep > 0:
            break_even = math.ceil(fixed / keep - 1e-9)
            break_even_revenue = _round(break_even * price, 2)
        else:
            break_even = None
            break_even_revenue = None
    else:
        break_even = 0
        break_even_revenue = 0.0

    sales_per_hour = break_even / hours_at_booth if break_even is not None and hours_at_booth > 0 else None
    minutes_per_sale = 60.0 / sales_per_hour if sales_per_hour else None
    day_break_even = None if break_even is None else math.ceil(break_even / days)

    profit = hourly = margin_at_expected = None
    if expected > 0:
        profit = _round(expected * keep - fixed, 2)
        worked = hours_at_booth + setup_hours
        if worked > 0:
            hourly = _round(profit / worked, 2)
        if expected * price > 0:
            margin_at_expected = _round((profit / (expected * price)) * 100.0, 2)

    stock_cost = _round(stock * cost_per_unit, 2)
    units_short = 0 if break_even is None else max(0, break_even - stock)
    sold_through = _round(min(100.0, (expected / stock) * 100.0), 1) if stock > 0 and expected > 0 else None
    unsold = max(0, stock - expected) if stock > 0 and expected > 0 else None
    unsold_cost = None if unsold is None else _round(unsold * cost_per_unit, 2)

    warnings = []
    if keep <= 0:
        warnings.append(
            "At $%.2f a piece the sale keeps nothing: $%.2f of cost plus $%.2f of card fee. "
            "No number of pieces pays for the booth." % (price, cost_per_unit, card_fee)
        )
    if break_even is not None and stock > 0 and break_even > stock:
        warnings.append(
            "Break-even is %d pieces and the table holds %d — this fair cannot pay for "
            "itself without a second box." % (break_even, stock)
        )
    if profit is not None and profit < 0:
        warnings.append(
            "At %d pieces the day loses $%.2f — the booth costs $%.2f." % (expected, abs(profit), fixed)
        )
    if sales_per_hour is not None and sales_per_hour > 6:
        warnings.append(
            "That is a sale every %d minutes through the day — a busy fair, not a normal one."
            % max(1, int(_round(minutes_per_sale))) if minutes_per_sale is not None else ""
        )
    if expected > stock > 0:
        warnings.append(
            "You expect %d sales from %d pieces on the table — the extra has to come out of the car."
            % (expected, stock)
        )
    if failure >= 15:
        warnings.append(
            "A %d%% reject rate adds %.2fx to every piece before it reaches the table."
            % (int(_round(failure)), _round(scrap, 2))
        )
    if minutes == 0 and labor_rate == 0:
        warnings.append("No hands-on time entered — the hours in each piece are not in this price.")
    if prep > 0 and prep > fee + travel + other:
        warnings.append(
            "Setup and packing time costs $%.2f — more than the booth itself. Two fairs with the "
            "same fee are not the same day." % prep
        )

    return {
        "engine_version": VERSION,
        "breakdown": {
            "material_per_unit": _round(material, 4),
            "packaging_per_unit": _round(packaging, 4),
            "labor_per_unit": _round(labor_per_unit, 4),
            "base_unit_cost": _round(base, 4),
            "scrap_factor": _round(scrap, 6),
            "unit_cost": _round(unit_cost, 4),
            "cost_per_unit": _round(cost_per_unit, 4),
            "card_fee_per_sale": _round(card_fee, 4),
            "keep_per_sale": _round(keep, 4),
            "margin_per_sale_pct": _round(margin_pct, 2),
        },
        "price": {
            "value": _round(price, 2),
            "suggested": _round(suggested, 2),
            "from_margin": rack is None,
        },
        "day": {
            "days": days,
            "hours_per_day": _round(hours, 2),
            "hours_at_booth": _round(hours_at_booth, 2),
            "setup_hours": _round(setup_hours, 2),
            "prep_cost": _round(prep, 2),
            "fixed_cost": _round(fixed, 2),
        },
        "booth": {
            "break_even_units": break_even,
            "break_even_revenue": break_even_revenue,
            "day_break_even_units": day_break_even,
            "sales_per_hour": None if sales_per_hour is None else _round(sales_per_hour, 2),
            "minutes_per_sale": None if minutes_per_sale is None else _round(minutes_per_sale, 1),
            "expected_units": expected,
            "profit_at_expected": profit,
            "hourly_at_expected": hourly,
            "margin_at_expected_pct": margin_at_expected,
        },
        "stock": {
            "units_brought": stock,
            "stock_cost": stock_cost,
            "units_short": units_short,
            "unsold_units": unsold,
            "unsold_cost": unsold_cost,
            "sold_through_pct": sold_through,
        },
        "warnings": warnings,
    }


# ------------------------------------------------------------------ input glue
def inputs_for(craft_id: str, fair_id: str, overrides: dict | None = None) -> dict:
    """A craft and a fair turned into one engine input, overrides applied last."""
    craft = CRAFTS[craft_id]
    fair = FAIRS[fair_id]
    raw = {
        "material_cost": craft["material_cost"],
        "packaging": craft["packaging"],
        "minutes": craft["minutes"],
        "labor_rate": craft["labor_rate"],
        "failure": craft["failure"],
        "margin": 55.0,
        "step": 0.5,
        "card_pct": CARD_PCT,
        "card_fixed": CARD_FIXED,
        "fee": fair["fee"],
        "travel": fair["travel"],
        "other": fair["other"],
        "days": fair["days"],
        "hours": fair["hours"],
        "setup_hours": fair["setup_hours"],
        "stock": fair["stock"],
        "expect": fair["expect"],
        "rack_price": None,
    }
    for key, value in (overrides or {}).items():
        if value is not None:
            raw[key] = value
    return raw


# --------------------------------------------------------------------- output
def money(value) -> str:
    if value is None:
        return "—"
    value = float(value)
    return "%s$%s" % ("-" if value < 0 else "", format(abs(value), ",.2f"))


def report(craft_id: str, fair_id: str, result: dict) -> str:
    craft = CRAFTS[craft_id]
    fair = FAIRS[fair_id]
    b, p, d, bo, s = (result["breakdown"], result["price"], result["day"],
                      result["booth"], result["stock"])
    lines = []
    lines.append("CRAFT FAIR BOOTH — %s at %s" % (craft["label"], fair["label"]))
    lines.append("=" * 66)
    lines.append("Piece            %s, $%.2f material, %.0f min, $%.0f/h labour, %.0f%% rejects"
                 % (craft["material"], craft["material_cost"], craft["minutes"],
                    craft["labor_rate"], craft["failure"]))
    lines.append("Cost a piece     %s  (labour %s, scrap %.3fx, packaging %s)"
                 % (money(b["cost_per_unit"]), money(b["labor_per_unit"]),
                    b["scrap_factor"], money(b["packaging_per_unit"])))
    lines.append("")
    lines.append("PRICE")
    lines.append("  Tag on the table          %s%s" % (
        money(p["value"]), "" if p["from_margin"] else "  (yours; the margin price is %s)" % money(p["suggested"])))
    lines.append("  Card fee a sale           %s" % money(b["card_fee_per_sale"]))
    lines.append("  Keeps a sale              %s  (%.1f%% of the tag)"
                 % (money(b["keep_per_sale"]), b["margin_per_sale_pct"]))
    lines.append("")
    lines.append("THE DAY")
    lines.append("  Booth, travel, other      %s" % money(d["fixed_cost"] - d["prep_cost"]))
    lines.append("  Prep hours (%.0f h at the same rate) %s" % (d["setup_hours"], money(d["prep_cost"])))
    lines.append("  Fixed cost of the day     %s" % money(d["fixed_cost"]))
    lines.append("  Hours at the booth        %.0f" % d["hours_at_booth"])
    lines.append("")
    lines.append("BREAK-EVEN")
    lines.append("  Pieces                    %s" % (bo["break_even_units"] if bo["break_even_units"] is not None else "never at this price"))
    if bo["break_even_units"]:
        lines.append("  A day                     %s pieces" % bo["day_break_even_units"])
        lines.append("  Pace                      a sale every %s minutes (%s an hour)"
                     % (bo["minutes_per_sale"], bo["sales_per_hour"]))
        lines.append("  Revenue to get there      %s" % money(bo["break_even_revenue"]))
    lines.append("")
    lines.append("AT %d SALES" % bo["expected_units"])
    lines.append("  Profit                    %s" % money(bo["profit_at_expected"]))
    lines.append("  Pay an hour (prep paid)   %s" % money(bo["hourly_at_expected"]))
    lines.append("  Margin                    %s" % ("—" if bo["margin_at_expected_pct"] is None else "%.1f%%" % bo["margin_at_expected_pct"]))
    lines.append("")
    lines.append("STOCK")
    lines.append("  On the table              %d pieces, %s of cost" % (s["units_brought"], money(s["stock_cost"])))
    lines.append("  Sold through              %s" % ("—" if s["sold_through_pct"] is None else "%.1f%%" % s["sold_through_pct"]))
    lines.append("  Left over                 %s" % ("—" if s["unsold_units"] is None else "%d pieces, %s tied up" % (s["unsold_units"], money(s["unsold_cost"]))))
    if s["units_short"] > 0:
        lines.append("  Short of break-even       %d pieces" % s["units_short"])
    if result["warnings"]:
        lines.append("")
        lines.append("WATCH OUT")
        for w in result["warnings"]:
            if w:
                lines.append("  - " + w)
    return "\n".join(lines)


def comparison(rows: list[tuple[str, str, dict]]) -> str:
    head = "%-24s %-22s %7s %7s %8s %6s %6s %9s %8s" % (
        "Craft", "Fair", "Price", "Keep", "Fixed", "BE pcs", "min", "Profit", "$/hour")
    out = [head, "-" * len(head)]
    for craft_id, fair_id, r in rows:
        bo, b, d = r["booth"], r["breakdown"], r["day"]
        out.append("%-24s %-22s %7.2f %7.2f %8.2f %6s %6s %9s %8s" % (
            CRAFTS[craft_id]["label"][:24], FAIRS[fair_id]["label"][:22],
            r["price"]["value"], b["keep_per_sale"], d["fixed_cost"],
            bo["break_even_units"] if bo["break_even_units"] is not None else "-",
            bo["minutes_per_sale"] if bo["minutes_per_sale"] is not None else "-",
            "%.2f" % bo["profit_at_expected"] if bo["profit_at_expected"] is not None else "-",
            "%.2f" % bo["hourly_at_expected"] if bo["hourly_at_expected"] is not None else "-",
        ))
    return "\n".join(out)


def csv_text(rows: list[tuple[str, str, dict]]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["craft", "fair", "cost_per_piece", "price", "keep_per_sale", "fixed_cost",
                "break_even_units", "minutes_per_sale", "expected_units", "profit_at_expected",
                "hourly", "stock", "unsold_cost"])
    for craft_id, fair_id, r in rows:
        bo, b, d, s = r["booth"], r["breakdown"], r["day"], r["stock"]
        w.writerow([CRAFTS[craft_id]["label"], FAIRS[fair_id]["label"],
                    b["cost_per_unit"], r["price"]["value"], b["keep_per_sale"], d["fixed_cost"],
                    bo["break_even_units"], bo["minutes_per_sale"], bo["expected_units"],
                    bo["profit_at_expected"], bo["hourly_at_expected"], s["units_brought"],
                    s["unsold_cost"]])
    return buf.getvalue().strip()


# ------------------------------------------------------------------------ CLI
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Craft fair booth profit calculator — break-even pieces, pace and the hourly rate.",
        epilog="Examples: python3 boothcalc.py --craft cnc --fair art | python3 boothcalc.py --compare",
    )
    p.add_argument("--craft", default=DEFAULT_CRAFT, help=", ".join(CRAFTS))
    p.add_argument("--fair", default=DEFAULT_FAIR, help=", ".join(FAIRS))
    p.add_argument("--crafts", action="store_true", help="list the nine crafts and stop")
    p.add_argument("--fairs", action="store_true", help="the chosen craft at all three fairs")
    p.add_argument("--compare", action="store_true", help="all nine crafts at the chosen fair")
    p.add_argument("--material", type=float, help="material cost a piece")
    p.add_argument("--packaging", type=float, help="packaging cost a piece")
    p.add_argument("--minutes", type=float, help="hands-on minutes a piece")
    p.add_argument("--labor-rate", type=float, help="your own hourly rate")
    p.add_argument("--failure", type=float, help="reject rate, percent")
    p.add_argument("--margin", type=float, help="target margin on the tag (default 55)")
    p.add_argument("--step", type=float, help="tag rounding step (default 0.5)")
    p.add_argument("--rack-price", type=float, help="the price you actually put on the table")
    p.add_argument("--card-pct", type=float, help="card reader percentage (default 2.6)")
    p.add_argument("--card-fixed", type=float, help="card reader fixed fee (default 0.10)")
    p.add_argument("--fee", type=float, help="booth fee")
    p.add_argument("--travel", type=float, help="travel and parking")
    p.add_argument("--other", type=float, help="other day costs")
    p.add_argument("--days", type=int, help="days of selling")
    p.add_argument("--hours", type=float, help="selling hours a day")
    p.add_argument("--setup-hours", type=float, help="setup and packing hours")
    p.add_argument("--stock", type=int, help="pieces on the table")
    p.add_argument("--expect", type=int, help="sales you expect")
    p.add_argument("--json", action="store_true", help="the whole result as JSON")
    p.add_argument("--csv", action="store_true", help="the table as CSV")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    if args.crafts:
        for cid, c in CRAFTS.items():
            print("%-14s %-30s $%6.2f  %5.0f min  $%3.0f/h  %2.0f%% rejects" % (
                cid, c["material"], c["material_cost"], c["minutes"], c["labor_rate"], c["failure"]))
        return 0
    if args.fair not in FAIRS:
        print("Unknown fair %r. Choose one of: %s" % (args.fair, ", ".join(FAIRS)), file=sys.stderr)
        return 2
    if args.craft not in CRAFTS and not (args.compare or args.fairs):
        print("Unknown craft %r. Choose one of: %s" % (args.craft, ", ".join(CRAFTS)), file=sys.stderr)
        return 2

    overrides = {
        "material_cost": args.material, "packaging": args.packaging, "minutes": args.minutes,
        "labor_rate": args.labor_rate, "failure": args.failure, "margin": args.margin,
        "step": args.step, "rack_price": args.rack_price, "card_pct": args.card_pct,
        "card_fixed": args.card_fixed, "fee": args.fee, "travel": args.travel,
        "other": args.other, "days": args.days, "hours": args.hours,
        "setup_hours": args.setup_hours, "stock": args.stock, "expect": args.expect,
    }

    rows = []
    if args.compare:
        for cid in CRAFTS:
            rows.append((cid, args.fair, compute(inputs_for(cid, args.fair, overrides))))
    elif args.fairs:
        craft = args.craft if args.craft in CRAFTS else DEFAULT_CRAFT
        for fid in FAIRS:
            rows.append((craft, fid, compute(inputs_for(craft, fid, overrides))))
    else:
        rows.append((args.craft, args.fair, compute(inputs_for(args.craft, args.fair, overrides))))

    if args.json:
        if len(rows) == 1:
            print(json.dumps(rows[0][2], indent=2))
        else:
            print(json.dumps([
                {"craft": c, "fair": f, "result": r} for c, f, r in rows], indent=2))
        return 0
    if args.csv:
        print(csv_text(rows))
        return 0
    if len(rows) == 1:
        print(report(rows[0][0], rows[0][1], rows[0][2]))
    else:
        print(comparison(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
