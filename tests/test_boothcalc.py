#!/usr/bin/env python3
"""Tests for the free craft fair booth calculator.

    python3 tests/test_boothcalc.py        # or: python3 -m unittest discover tests

Four groups:

  1. Reference rows — nine crafts at the $350 two-day craft fair, and one craft
     at three fairs, whose cost a piece, tag, keep, break-even pieces, pace,
     profit and hourly rate are printed by CraftQuote's own booth engine
     (https://craftquote-14u.pages.dev/tools/craft-fair-booth-profit-calculator).
     The figures were produced by that engine and are reproduced here to the
     cent, so a change that moves a number shows up immediately.

  2. The rules — keep a sale, the fixed cost of the day, break-even as a
     ceiling, the pace, a price typed on the tag winning over the margin price,
     the impossible corner where a sale keeps nothing, and a free booth.

  3. The page — every id the script reads exists, the page offers the online
     tool and the paid app, and the page's JavaScript returns the same numbers
     as the Python for all 27 craft/fair pairs (run through QuickJS when it is
     installed; skipped, not failed, when it is not).

  4. The CLI a reader copies out of the README.

Nothing here needs a network connection or a key.
"""

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import boothcalc as BC  # noqa: E402

try:  # the page's JavaScript is checked when QuickJS is available
    import quickjs  # type: ignore
except Exception:  # pragma: no cover
    quickjs = None


# Printed by the CraftQuote booth engine for the same inputs (2026-12-12).
# craft: cost a piece, tag, keeps a sale, fixed cost of the day, break-even
# pieces, minutes a sale, profit at the expected sales, pay an hour.
CRAFT_FAIR = {
    "laser":         (6.55, 15.00, 7.96, 605.00, 77, 9.4, -246.87, -15.43),
    "print3d":       (57.43, 128.00, 67.14, 565.00, 9, 80.0, 2456.17, 153.51),
    "cnc":           (19.84, 44.50, 23.40, 645.00, 28, 25.7, 408.04, 25.50),
    "embroidery":    (11.91, 26.50, 13.80, 585.00, 43, 16.7, 35.85, 2.24),
    "dtf":           (4.32, 10.00, 5.32, 577.00, 109, 6.6, -337.73, -21.11),
    "stickers":      (2.34, 5.50, 2.92, 565.00, 194, 3.7, -433.53, -27.10),
    "woodworking":   (44.15, 98.50, 51.69, 625.00, 13, 55.4, 1701.19, 106.32),
    "resin-candles": (47.45, 105.50, 55.20, 585.00, 11, 65.5, 1899.22, 118.70),
    "bakery":        (14.23, 32.00, 16.84, 565.00, 34, 21.2, 192.90, 12.06),
}

# The same laser piece at the three fairs: fixed cost, break-even pieces,
# minutes a sale, profit at the sales the fair expects, pay an hour.
LASER_FAIRS = {
    "village": (330.00, 42, 8.6, -75.33, -8.37),
    "craft":   (605.00, 77, 9.4, -246.87, -15.43),
    "art":     (1430.00, 180, 6.0, -872.91, -36.37),
}


class TestReferenceRows(unittest.TestCase):
    """The engine's rows, reproduced to the cent."""

    def test_nine_crafts_at_the_350_fair(self):
        for craft, expected in CRAFT_FAIR.items():
            with self.subTest(craft=craft):
                r = BC.compute(BC.inputs_for(craft, "craft"))
                b, bo, d, p = r["breakdown"], r["booth"], r["day"], r["price"]
                cost, tag, keep, fixed, be, minutes, profit, hourly = expected
                self.assertAlmostEqual(b["cost_per_unit"], cost, delta=0.005)
                self.assertAlmostEqual(p["value"], tag, delta=0.005)
                self.assertAlmostEqual(b["keep_per_sale"], keep, delta=0.005)
                self.assertAlmostEqual(d["fixed_cost"], fixed, delta=0.005)
                self.assertEqual(bo["break_even_units"], be)
                self.assertAlmostEqual(bo["minutes_per_sale"], minutes, delta=0.05)
                self.assertAlmostEqual(bo["profit_at_expected"], profit, delta=0.005)
                self.assertAlmostEqual(bo["hourly_at_expected"], hourly, delta=0.005)

    def test_one_craft_at_three_fairs(self):
        for fair, expected in LASER_FAIRS.items():
            with self.subTest(fair=fair):
                r = BC.compute(BC.inputs_for("laser", fair))
                fixed, be, minutes, profit, hourly = expected
                self.assertAlmostEqual(r["day"]["fixed_cost"], fixed, delta=0.005)
                self.assertEqual(r["booth"]["break_even_units"], be)
                self.assertAlmostEqual(r["booth"]["minutes_per_sale"], minutes, delta=0.05)
                self.assertAlmostEqual(r["booth"]["profit_at_expected"], profit, delta=0.005)
                self.assertAlmostEqual(r["booth"]["hourly_at_expected"], hourly, delta=0.005)

    def test_the_same_45_sales_two_ticket_prices(self):
        """The comparison the README is built on: same fair, same 45 sales."""
        laser = BC.compute(BC.inputs_for("laser", "craft", {"expect": 45}))
        cnc = BC.compute(BC.inputs_for("cnc", "craft", {"expect": 45}))
        self.assertAlmostEqual(laser["breakdown"]["keep_per_sale"], 7.9585, delta=0.0001)
        self.assertAlmostEqual(cnc["breakdown"]["keep_per_sale"], 23.4009, delta=0.0001)
        self.assertAlmostEqual(laser["booth"]["profit_at_expected"], -246.87, delta=0.005)
        self.assertAlmostEqual(cnc["booth"]["profit_at_expected"], 408.04, delta=0.005)
        self.assertEqual(laser["booth"]["break_even_units"], 77)
        self.assertEqual(cnc["booth"]["break_even_units"], 28)

    def test_the_piece_cost_is_material_labour_waste_and_packaging(self):
        r = BC.compute({"material_cost": 2.00, "packaging": 1.00, "minutes": 30,
                        "labor_rate": 30, "failure": 20, "fee": 100})
        # labour 15.00, base 17.00, a 20% reject rate divides by 0.8
        self.assertAlmostEqual(r["breakdown"]["labor_per_unit"], 15.00, delta=0.0001)
        self.assertAlmostEqual(r["breakdown"]["base_unit_cost"], 17.00, delta=0.0001)
        self.assertAlmostEqual(r["breakdown"]["scrap_factor"], 1.25, delta=0.000001)
        self.assertAlmostEqual(r["breakdown"]["unit_cost"], 21.25, delta=0.0001)
        self.assertAlmostEqual(r["breakdown"]["cost_per_unit"], 22.25, delta=0.0001)


class TestTheRules(unittest.TestCase):
    """The arithmetic a reader can check on paper."""

    def test_keep_and_break_even(self):
        r = BC.compute({"material_cost": 5, "packaging": 1, "minutes": 0, "labor_rate": 0,
                        "failure": 0, "margin": 50, "step": 0.5, "card_pct": 3, "card_fixed": 0.30,
                        "fee": 300, "travel": 100, "other": 0, "days": 1, "hours": 8,
                        "setup_hours": 2, "stock": 100, "expect": 50, "labor_rate": 0})
        # cost 6, tag 12 (50% margin), card 3% + $0.30 = 0.66, keeps 5.34
        self.assertAlmostEqual(r["breakdown"]["cost_per_unit"], 6.00, delta=0.0001)
        self.assertAlmostEqual(r["price"]["value"], 12.00, delta=0.005)
        self.assertAlmostEqual(r["breakdown"]["card_fee_per_sale"], 0.66, delta=0.0001)
        self.assertAlmostEqual(r["breakdown"]["keep_per_sale"], 5.34, delta=0.0001)
        # fixed cost 400 (prep is $0 at a $0 rate) / 5.34 = 74.9 -> 75 pieces
        self.assertAlmostEqual(r["day"]["fixed_cost"], 400.00, delta=0.0001)
        self.assertEqual(r["booth"]["break_even_units"], 75)
        self.assertAlmostEqual(r["booth"]["break_even_revenue"], 900.00, delta=0.005)

    def test_prep_hours_are_paid_at_the_same_rate(self):
        r = BC.compute({"material_cost": 5, "packaging": 1, "minutes": 0, "labor_rate": 20,
                        "failure": 0, "fee": 300, "travel": 100, "setup_hours": 2})
        self.assertAlmostEqual(r["day"]["prep_cost"], 40.00, delta=0.0001)
        self.assertAlmostEqual(r["day"]["fixed_cost"], 440.00, delta=0.0001)

    def test_a_price_on_the_table_wins_over_the_margin_price(self):
        auto = BC.compute(BC.inputs_for("cnc", "craft"))
        racked = BC.compute(BC.inputs_for("cnc", "craft", {"rack_price": 39.0}))
        self.assertTrue(auto["price"]["from_margin"])
        self.assertFalse(racked["price"]["from_margin"])
        self.assertAlmostEqual(racked["price"]["value"], 39.00, delta=0.005)
        self.assertAlmostEqual(racked["price"]["suggested"], 44.50, delta=0.005)
        self.assertLess(racked["breakdown"]["keep_per_sale"], auto["breakdown"]["keep_per_sale"])
        self.assertGreater(racked["booth"]["break_even_units"], auto["booth"]["break_even_units"])

    def test_a_sale_that_keeps_nothing_never_breaks_even(self):
        r = BC.compute({"material_cost": 20, "packaging": 2, "minutes": 0, "labor_rate": 0,
                        "failure": 0, "margin": 5, "step": 0.5, "card_pct": 10, "card_fixed": 5,
                        "fee": 100})
        self.assertLessEqual(r["breakdown"]["keep_per_sale"], 0)
        self.assertIsNone(r["booth"]["break_even_units"])
        self.assertIsNone(r["booth"]["minutes_per_sale"])
        self.assertTrue(any("keeps nothing" in w for w in r["warnings"]))

    def test_a_free_booth_breaks_even_at_zero(self):
        r = BC.compute({"material_cost": 5, "packaging": 1, "minutes": 0, "labor_rate": 0,
                        "failure": 0, "fee": 0, "travel": 0, "other": 0, "setup_hours": 0,
                        "days": 1, "hours": 6, "stock": 20, "expect": 10})
        self.assertEqual(r["booth"]["break_even_units"], 0)
        self.assertEqual(r["booth"]["break_even_revenue"], 0)
        self.assertIsNone(r["booth"]["minutes_per_sale"])

    def test_break_even_is_a_ceiling_not_a_rounding(self):
        for craft in BC.CRAFTS:
            for fair in BC.FAIRS:
                r = BC.compute(BC.inputs_for(craft, fair))
                be = r["booth"]["break_even_units"]
                fixed = r["day"]["fixed_cost"]
                keep = r["breakdown"]["keep_per_sale"]
                with self.subTest(craft=craft, fair=fair):
                    self.assertIsNotNone(be)
                    self.assertGreaterEqual(be * keep + 1e-6, fixed)
                    self.assertLess((be - 1) * keep, fixed)

    def test_pace_and_the_day(self):
        r = BC.compute(BC.inputs_for("cnc", "craft"))
        # 12 hours at the booth, 28 pieces -> 2.33 an hour -> 25.7 minutes a sale
        self.assertAlmostEqual(r["day"]["hours_at_booth"], 12.0, delta=0.001)
        self.assertAlmostEqual(r["booth"]["sales_per_hour"], 2.33, delta=0.01)
        self.assertAlmostEqual(r["booth"]["minutes_per_sale"], 25.7, delta=0.05)
        self.assertEqual(r["booth"]["day_break_even_units"], 14)

    def test_stock_and_the_untouched_box(self):
        r = BC.compute(BC.inputs_for("laser", "craft"))
        self.assertEqual(r["stock"]["units_brought"], 60)
        self.assertEqual(r["stock"]["unsold_units"], 15)
        self.assertEqual(r["stock"]["units_short"], 17)      # 77 to break even, 60 on the table
        self.assertAlmostEqual(r["stock"]["stock_cost"], 393.09, delta=0.005)
        self.assertAlmostEqual(r["stock"]["unsold_cost"], 98.27, delta=0.005)
        self.assertAlmostEqual(r["stock"]["sold_through_pct"], 75.0, delta=0.05)

    def test_warnings_say_what_a_seller_must_hear(self):
        r = BC.compute(BC.inputs_for("stickers", "art"))
        codes = " ".join(r["warnings"])
        self.assertIn("cannot pay for itself", codes)
        self.assertIn("the day loses", codes)
        r15 = BC.compute({"material_cost": 1, "packaging": 1, "minutes": 5, "labor_rate": 20,
                          "failure": 20, "fee": 100})
        self.assertTrue(any("reject rate" in w for w in r15["warnings"]))
        quiet = BC.compute(BC.inputs_for("woodworking", "village"))
        self.assertEqual(quiet["warnings"], [])

    def test_broken_input_is_zero_not_a_crash(self):
        r = BC.compute({"material_cost": "abc", "minutes": None, "fee": "", "days": 0,
                        "hours": -3, "stock": -5, "expect": "12"})
        self.assertGreaterEqual(r["day"]["days"], 1)
        self.assertEqual(r["stock"]["units_brought"], 0)


class TestThePage(unittest.TestCase):
    """index.html ships the same arithmetic and nothing it cannot reach."""

    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.script = re.search(r"<script>(.*)</script>", cls.html, re.S).group(1)

    def test_every_element_the_script_reads_exists(self):
        ids = set(re.findall(r'id="([A-Za-z0-9_-]+)"', self.html))
        referenced = set(re.findall(r'\$\("([A-Za-z0-9_-]+)"\)', self.script))
        self.assertTrue(referenced, "the page script reads no element by id")
        self.assertEqual(referenced - ids, set(), "the script reads an id the page does not have")
        duplicates = {i for i in ids if self.html.count('id="%s"' % i) > 1}
        self.assertEqual(duplicates, set(), "duplicate ids")

    def test_the_page_offers_the_online_tool_and_the_paid_app(self):
        self.assertIn("https://craftquote-14u.pages.dev/tools/craft-fair-booth-profit-calculator", self.html)
        self.assertIn("https://gjsdly.gumroad.com/l/craftquote-pro", self.html)
        self.assertIn("https://gjsdly.gumroad.com/l/craftquote-pricing-booth-kit", self.html)
        self.assertIn("CraftQuote Pro", self.html)

    def test_the_page_carries_the_nine_crafts_and_three_fairs(self):
        for craft in BC.CRAFTS:
            self.assertIn('"%s"' % craft, self.script)
        for fair in BC.FAIRS:
            self.assertIn('"%s"' % fair, self.script)

    def test_no_network_call_leaves_the_page(self):
        self.assertIsNone(re.search(r"\bfetch\s*\(", self.script))
        self.assertIsNone(re.search(r"XMLHttpRequest", self.script))

    @unittest.skipIf(quickjs is None, "QuickJS is not installed")
    def test_page_javascript_reproduces_the_python(self):
        ctx = quickjs.Context()
        ctx.eval(
            "var document={getElementById:function(){return {value:'0',textContent:'',innerHTML:'',"
            "hidden:false,className:'',style:{},addEventListener:function(){},appendChild:function(){},"
            "children:[]};},createElement:function(){return {type:'',textContent:'',value:'',"
            "setAttribute:function(){},addEventListener:function(){},appendChild:function(){}};}};"
        )
        ctx.eval(self.script)
        for craft in BC.CRAFTS:
            for fair in BC.FAIRS:
                with self.subTest(craft=craft, fair=fair):
                    raw = BC.inputs_for(craft, fair)
                    ctx.set("IN", json.dumps(raw))
                    page = json.loads(ctx.eval("JSON.stringify(boothOf(JSON.parse(IN)))"))
                    cli = BC.compute(raw)
                    for section in ("breakdown", "price", "day", "booth", "stock"):
                        for key, value in cli[section].items():
                            got = page[section][key]
                            if value is None or got is None:
                                self.assertEqual(value, got, "%s.%s" % (section, key))
                            else:
                                self.assertAlmostEqual(got, value, delta=0.0051,
                                                       msg="%s.%s" % (section, key))

    @unittest.skipIf(quickjs is None, "QuickJS is not installed")
    def test_page_javascript_agrees_on_a_typed_price(self):
        ctx = quickjs.Context()
        ctx.eval("var document={getElementById:function(){return {value:'0',style:{},children:[],"
                 "addEventListener:function(){},appendChild:function(){},textContent:'',innerHTML:'',"
                 "hidden:false,className:''};},createElement:function(){return {setAttribute:function(){},"
                 "addEventListener:function(){},appendChild:function(){}};}};")
        ctx.eval(self.script)
        raw = BC.inputs_for("cnc", "craft", {"rack_price": 39.0, "card_pct": 3.1, "expect": 30})
        ctx.set("IN", json.dumps(raw))
        page = json.loads(ctx.eval("JSON.stringify(boothOf(JSON.parse(IN)))"))
        cli = BC.compute(raw)
        self.assertAlmostEqual(page["price"]["value"], 39.0, delta=0.001)
        self.assertAlmostEqual(page["booth"]["profit_at_expected"],
                               cli["booth"]["profit_at_expected"], delta=0.0051)
        self.assertEqual(page["booth"]["break_even_units"], cli["booth"]["break_even_units"])


class TestCommandLine(unittest.TestCase):
    """The commands a reader copies out of the README."""

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "boothcalc.py"), *args],
                              capture_output=True, text=True, cwd=ROOT)

    def test_default_run_reports_the_reference_row(self):
        out = self.run_cli().stdout
        self.assertIn("$6.55", out)
        self.assertIn("$15.00", out)
        self.assertIn("Break-even is 77 pieces", out)
        self.assertIn("-$246.87", out)

    def test_compare_lists_nine_crafts(self):
        out = self.run_cli("--compare").stdout
        rows = [line for line in out.splitlines()
                if line.startswith(("Laser cutting", "3D printing", "CNC machining", "Embroidery",
                                    "Custom apparel", "Stickers", "Woodworking", "Resin", "Custom bakery"))]
        self.assertEqual(len(rows), 9)

    def test_fairs_lists_three_fairs(self):
        out = self.run_cli("--fairs").stdout
        for fair in ("$150 village fair", "$350 craft fair", "$900 art fair"):
            self.assertIn(fair, out)

    def test_json_output_parses(self):
        result = json.loads(self.run_cli("--json", "--craft", "cnc", "--fair", "art").stdout)
        self.assertAlmostEqual(result["breakdown"]["cost_per_unit"], 19.8421, delta=0.0002)
        self.assertAlmostEqual(result["booth"]["profit_at_expected"], 148.06, delta=0.01)

    def test_csv_output_has_a_header_and_nine_rows(self):
        out = self.run_cli("--compare", "--csv").stdout.strip().splitlines()
        self.assertEqual(len(out), 10)
        self.assertTrue(out[0].startswith("craft,fair,cost_per_piece,price"))

    def test_crafts_command_lists_the_nine(self):
        out = self.run_cli("--crafts").stdout.strip().splitlines()
        self.assertEqual(len(out), 9)
        self.assertTrue(out[0].startswith("laser"))

    def test_an_unknown_craft_says_what_is_available(self):
        result = self.run_cli("--craft", "welding")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Unknown craft", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
