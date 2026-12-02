"""Unit tests for the matching rules (one test per row of the decision table in report 5.6)."""
from app.matching import MatchingEngine

engine = MatchingEngine()


def item(category="Wallet", color="Black", location="Library", day="2026-12-01"):
    return {"category": category, "color": color, "location": location, "event_date": day}


def test_everything_same_scores_100():
    assert engine.score(item(), item(day="2026-12-02")) == 100


def test_category_and_color_and_place_but_late_scores_80():
    assert engine.score(item(), item(day="2026-12-20")) == 80


def test_category_and_place_but_other_color_is_a_match():
    found = item(color="Red", day="2026-12-25")  # rule R4: color differs, place same, date too late
    assert engine.score(item(), found) == 60
    assert engine.is_match(item(), found)


def test_category_and_date_only_scores_60_and_is_a_match():
    found = item(color="Red", location="Cafeteria", day="2026-12-03")
    assert engine.score(item(), found) == 60
    assert engine.is_match(item(), found)


def test_different_category_is_never_a_match():
    found = item(category="Phone", day="2026-12-02")  # color, place and date all the same
    assert engine.score(item(), found) == 0
    assert not engine.is_match(item(), found)


def test_only_category_same_scores_40_and_is_not_a_match():
    found = item(color="Red", location="Cafeteria", day="2026-12-25")
    assert engine.score(item(), found) == 40
    assert not engine.is_match(item(), found)


def test_found_before_lost_is_impossible():
    assert engine.score(item(day="2026-12-10"), item(day="2026-12-01")) == 0


def test_text_compare_ignores_case_and_spaces():
    assert engine.score(item(color="black "), item(color="BLACK", day="2026-12-01")) == 100
