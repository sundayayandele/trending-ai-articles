import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
from examples.tokenops import Usage, Rate, Ledger, Denied


class TokenOpsTests(unittest.TestCase):
    def setUp(self):
        self.l = Ledger({"tenant": D("1"), "run": D("0.10")})
        self.scopes = ("tenant", "run")

    def test_price(self):
        self.assertEqual(Rate().price(Usage(5000, 4000, 0, 1200)), D("0.0204"))

    def test_invalid_usage(self):
        for value in [-1, True, 1.2]:
            with self.assertRaises(ValueError):
                Usage(uncached=value)

    def test_settlement_and_duplicate(self):
        self.l.reserve("a", self.scopes, D(".09"))
        self.l.dispatch("a")
        self.l.settle("a", D(".03"))
        self.l.settle("a", D(".03"))
        self.assertEqual(self.l.balance("run"), D(".07"))
        with self.assertRaises(Denied):
            self.l.settle("a", D(".02"))

    def test_unknown_liability(self):
        self.l.reserve("a", self.scopes, D(".09"))
        self.l.dispatch("a")
        self.l.unknown("a")
        with self.assertRaises(Denied):
            self.l.release("a")
        with self.assertRaises(Denied):
            self.l.reserve("b", self.scopes, D(".02"))
        self.l.settle("a", D(".01"))
        self.assertEqual(self.l.balance("run"), D(".09"))

    def test_overage_recorded(self):
        self.l.reserve("a", self.scopes, D(".08"))
        self.l.dispatch("a")
        self.l.settle("a", D(".12"))
        self.assertEqual(self.l.balance("run"), D("-.02"))
        with self.assertRaises(Denied):
            self.l.reserve("b", self.scopes, D(".01"))

    def test_release_before_dispatch(self):
        self.l.reserve("a", self.scopes, D(".09"))
        self.l.release("a")
        self.assertEqual(self.l.balance("run"), D(".10"))
        with self.assertRaises(Denied):
            self.l.dispatch("a")

    def test_bad_scope(self):
        with self.assertRaises(Denied):
            self.l.reserve("a", ("unknown",), D(".01"))

    def test_duplicate_attempt(self):
        self.l.reserve("a", self.scopes, D(".02"))
        with self.assertRaises(Denied):
            self.l.reserve("a", self.scopes, D(".02"))

    def test_atomic_concurrency(self):
        def attempt(i):
            try:
                self.l.reserve(str(i), self.scopes, D(".02"))
                return True
            except Denied:
                return False
        with ThreadPoolExecutor(max_workers=10) as pool:
            self.assertEqual(sum(pool.map(attempt, range(20))), 5)
        self.assertEqual(self.l.balance("run"), D("0"))

    def test_invalid_money(self):
        for value in [D("-1"), D("NaN"), D("Infinity"), 1.0]:
            with self.assertRaises(ValueError):
                self.l.reserve("a", self.scopes, value)


if __name__ == "__main__":
    unittest.main()
