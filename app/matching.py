"""Matching engine: scores how likely a lost item and a found item are the same object.

Design pattern: Strategy. Each rule is a small scoring strategy; the engine adds them up.
New rules can be added without changing the engine.

Decision rules (shown as a decision table in report section 5.6):
    same category                     -> +40 points
    same color                        -> +20 points
    same location                     -> +20 points
    found 0-7 days after it was lost  -> +20 points
A pair is suggested to the owner when the total score is at least MATCH_THRESHOLD (60).
Knock-out rules (score is 0): different category, or found more than 1 day BEFORE it was lost.
So a suggested match always has the same category plus at least one of color / place / date.
"""
from datetime import date

MATCH_THRESHOLD = 60
MAX_DAYS_APART = 7


def _norm(text):
    return (text or "").strip().lower()


def _to_date(value):
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def _days_apart(lost, found):
    return (_to_date(found["event_date"]) - _to_date(lost["event_date"])).days


class CategoryRule:
    points = 40

    def score(self, lost, found):
        return self.points if _norm(lost["category"]) == _norm(found["category"]) else 0


class ColorRule:
    points = 20

    def score(self, lost, found):
        return self.points if _norm(lost["color"]) == _norm(found["color"]) else 0


class LocationRule:
    points = 20

    def score(self, lost, found):
        return self.points if _norm(lost["location"]) == _norm(found["location"]) else 0


class DateRule:
    points = 20

    def score(self, lost, found):
        return self.points if 0 <= _days_apart(lost, found) <= MAX_DAYS_APART else 0


class MatchingEngine:
    def __init__(self, rules=None, threshold=MATCH_THRESHOLD):
        self.rules = rules or [CategoryRule(), ColorRule(), LocationRule(), DateRule()]
        self.threshold = threshold

    def is_possible(self, lost, found):
        """Knock-out rules: a wallet is never a phone, and nothing is found long before it was lost."""
        same_category = _norm(lost["category"]) == _norm(found["category"])
        return same_category and _days_apart(lost, found) >= -1

    def score(self, lost, found):
        if not self.is_possible(lost, found):
            return 0
        return sum(rule.score(lost, found) for rule in self.rules)

    def is_match(self, lost, found):
        return self.score(lost, found) >= self.threshold
