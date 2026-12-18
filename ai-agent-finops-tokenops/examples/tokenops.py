"""Offline demo. Single-process synchronized hierarchy; no production persistence."""
from dataclasses import dataclass
from decimal import Decimal
from threading import RLock

D = Decimal
MILLION = D(1_000_000)


@dataclass(frozen=True)
class Usage:
    uncached: int = 0
    read: int = 0
    write: int = 0
    output: int = 0

    def __post_init__(self):
        if any(type(n) is not int or n < 0 for n in self.values()):
            raise ValueError("token quantities must be nonnegative integers")

    def values(self):
        return self.uncached, self.read, self.write, self.output


@dataclass(frozen=True)
class Rate:
    version: str = "synthetic-v1"
    currency: str = "USD"
    rates: tuple = (D("2"), D("0.20"), D("2.50"), D("8"))

    def __post_init__(self):
        if len(self.rates) != 4 or any(
            not isinstance(x, Decimal) or not x.is_finite() or x < 0
            for x in self.rates
        ):
            raise ValueError("four nonnegative finite Decimal rates required")

    def price(self, usage: Usage):
        return sum((D(n) * r / MILLION for n, r in zip(usage.values(), self.rates)), D(0))


class Denied(Exception):
    pass


def money(value):
    if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
        raise ValueError("nonnegative finite Decimal required")


class Ledger:
    """Demo assumes server-authorized scope tuple and one currency/rate card.

    States: RESERVED -> DISPATCHED -> UNKNOWN or SETTLED.
    RESERVED -> RELEASED only before dispatch. UNKNOWN retains full reserve.
    Actual overage is booked and blocks subsequent reservations.
    """
    def __init__(self, limits):
        self.limits = dict(limits)
        for limit in self.limits.values():
            money(limit)
        self.attempts = {}
        self.lock = RLock()

    def balance(self, scope):
        with self.lock:
            liabilities = sum(
                (x["amount"] for x in self.attempts.values() if scope in x["scopes"]),
                D(0),
            )
            return self.limits[scope] - liabilities

    def reserve(self, attempt, scopes, maximum):
        money(maximum)
        scopes = tuple(scopes)
        if not attempt or not scopes or len(set(scopes)) != len(scopes):
            raise ValueError("unique nonempty scopes and attempt required")
        with self.lock:
            if attempt in self.attempts:
                raise Denied("duplicate attempt: do not dispatch again")
            if any(s not in self.limits or self.balance(s) < maximum for s in scopes):
                raise Denied("budget or scope denied")
            self.attempts[attempt] = {
                "scopes": scopes, "amount": maximum, "state": "RESERVED"
            }

    def dispatch(self, attempt):
        self._transition(attempt, {"RESERVED"}, "DISPATCHED")

    def unknown(self, attempt):
        self._transition(attempt, {"DISPATCHED"}, "UNKNOWN")

    def _transition(self, attempt, allowed, target):
        with self.lock:
            row = self.attempts[attempt]
            if row["state"] not in allowed:
                raise Denied("invalid state transition")
            row["state"] = target

    def release(self, attempt):
        with self.lock:
            self._transition(attempt, {"RESERVED"}, "RELEASED")
            self.attempts[attempt]["amount"] = D(0)

    def settle(self, attempt, actual):
        money(actual)
        with self.lock:
            row = self.attempts[attempt]
            if row["state"] == "SETTLED":
                if row["amount"] != actual:
                    raise Denied("conflicting duplicate settlement; reconcile")
                return
            self._transition(attempt, {"DISPATCHED", "UNKNOWN"}, "SETTLED")
            row["amount"] = actual


if __name__ == "__main__":
    rate = Rate()
    ledger = Ledger({"tenant:a": D("1"), "run:1": D("0.10")})
    ledger.reserve("attempt:1", ("tenant:a", "run:1"), D("0.06"))
    ledger.dispatch("attempt:1")
    actual = rate.price(Usage(uncached=5000, read=4000, output=1200)) + D("0.002")
    ledger.settle("attempt:1", actual)
    print(f"Rate: {rate.version}; settled estimate: {actual:.4f} USD")
    print(f"Run balance: {ledger.balance('run:1'):.4f} USD")
