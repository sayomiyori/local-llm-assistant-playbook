"""Check the buyer replay using only fictional shelf records."""
from dataclasses import replace
import unittest

from tools import buyer
from tools.pickup import NORTH, SOUTH, POCKET, choose


class BuyerTests(unittest.TestCase):
    def setUp(self):
        choice = choose(NORTH, 2, copies=2, expires_at=90)
        self.plan = buyer.Plan(choice, "South", 1502, "total", "field", excluded=frozenset({"W2"}))
        self.covers = (buyer.Cover("South", 2, 51),)

    def evaluate(self, plan, offers=SOUTH, now=2):
        return buyer.calculate(plan, offers, self.covers, now)

    def test_limit_is_inclusive_in_minor_units(self):
        good = self.evaluate(self.plan)
        self.assertEqual(good, buyer.Result("ready", 1502, lines=(("P7", 2, 1400), ("cover", 2, 102))))
        self.assertEqual(self.evaluate(self.plan.budget(1501)), buyer.Result("over-budget", 1502, 1))
        self.assertEqual(self.evaluate(self.plan.budget(751, "each")), good)
        self.assertEqual(self.evaluate(self.plan.budget(750, "each")), buyer.Result("over-budget", 1502, 2))

    def test_quantity_change_requires_scope(self):
        one = replace(self.plan, scope=None).quantity(1)
        self.assertEqual(self.evaluate(one).total, 751)
        two = one.quantity(2)
        self.assertEqual(self.evaluate(two), buyer.Result("ask-scope"))
        self.assertEqual(two.choice.edition, POCKET)
        self.assertEqual(two.excluded, frozenset({"W2"}))
        self.assertEqual(two.choice.expires_at, one.choice.expires_at)
        self.assertEqual(self.evaluate(two.budget(None)).total, 1502)

    def test_activity_and_ownership_remove_only_the_cover(self):
        for plan in (replace(self.plan, owns_cover=True), replace(self.plan, use="indoor")):
            self.assertEqual(self.evaluate(plan).lines, (("P7", 2, 1400),))
        self.assertEqual(self.evaluate(self.plan).total, 1502)

    def test_no_partial_quotes(self):
        for covers in ((), self.covers * 2, (buyer.Cover("North", 5, 1),),
                       (buyer.Cover("South", 1, 60),), (buyer.Cover("South", 3, 0),)):
            with self.subTest(covers=covers):
                self.assertEqual(buyer.calculate(self.plan, SOUTH, covers, now=1), buyer.Result("check-cover"))
        north = replace(self.plan, counter="North")
        self.assertEqual(self.evaluate(north, NORTH), buyer.Result("short"))

    def test_reprice_or_pause_on_each_update(self):
        row = SOUTH[0]
        self.assertEqual(self.evaluate(self.plan, (replace(row, unit_price=8),)).shortfall, 200)
        self.assertEqual(self.evaluate(self.plan, (replace(row, available=0),)).status, "sold-out")
        revision = replace(row, edition=replace(row.edition, printing="winter"))
        self.assertEqual(self.evaluate(self.plan, (revision,)), buyer.Result("changed"))

    def test_exclusion_is_not_permission_to_substitute(self):
        plan = replace(self.plan, excluded=frozenset({"P7"}))
        self.assertEqual(self.evaluate(plan), buyer.Result("confirm-change"))
        self.assertEqual(self.evaluate(self.plan, now=89).status, "ready")
        self.assertEqual(self.evaluate(self.plan.budget(10000), now=90), buyer.Result("expired"))

    def test_bad_values_are_rejected(self):
        for change in ({"scope": "guess"}, {"limit": False}, {"limit": 1.5}, {"limit": 0},
                       {"use": "?"}, {"owns_cover": 1}, {"excluded": {"W2"}}):
            with self.assertRaises(ValueError):
                replace(self.plan, **change)
        with self.assertRaises(ValueError):
            self.plan.quantity(True)

    def test_expected_replay(self):
        rows = list(buyer.replay())
        self.assertEqual([answer.status for _, answer in rows],
                         ["ready", "ask-scope", "short", "over-budget", "ready", "ready",
                          "confirm-change", "expired"])
        self.assertEqual([q.total for _, q in rows if q.lines], [865, 1400, 1502])
        self.assertEqual(buyer.money(rows[3][1].shortfall), "0.01")
