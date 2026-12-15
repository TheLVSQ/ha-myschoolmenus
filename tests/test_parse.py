"""Parser tests against a real month (Tuscarawas Valley elementary lunch, Dec 2026)."""
import json
from datetime import date

import pytest

from conftest import FIXTURES

ENTREE_ONLY = "entree"
FULL = "entree_sides"

# date: (entree-only state, entree + sides state)
EXPECTED = {
    "2026-12-01": ("Loaded Nachos", "Loaded Nachos with Romaine & Iceberg Lettuce Mix, Salsa Dipping Cup"),
    "2026-12-02": ("Pepperoni Pizza or Cheese Pizza", "Pepperoni Pizza or Cheese Pizza"),
    "2026-12-03": ("Johnny Marzetti Pasta", "Johnny Marzetti Pasta with Garlic Bread"),
    "2026-12-04": ("French Toast Sticks", "French Toast Sticks with Potato Starz, Maple Syrup Cup"),
    "2026-12-07": ("Boneless Chicken Wings", "Boneless Chicken Wings with Soft Pretzel Sticks"),
    "2026-12-08": ("Walking Tacos with Doritos", "Walking Tacos with Doritos"),
    "2026-12-10": ("Breaded Chicken Drumstick",
                   "Breaded Chicken Drumstick with Mashed Potatoes, Corn, Poultry Gravy, Dinner Roll"),
    "2026-12-11": ("Fresh Local Cheeseburger on Whole Grain Bun or Hamburger",
                   "Fresh Local Cheeseburger on Whole Grain Bun or Hamburger with Tomato Slice, Romaine & Iceberg Lettuce Mix"),
    "2026-12-14": ("Grilled Cheese Sandwich", "Grilled Cheese Sandwich with Chicken Noodle Soup, Chili"),
    "2026-12-15": ("Chicken & Vegetable Potstickers", "Chicken & Vegetable Potstickers with Fried Rice, Teriyaki Sauce"),
    "2026-12-16": ("Holiday Ham", "Holiday Ham with Seasoned Green Beans, Dinner Roll, Cherry Pie Fluff"),
    "2026-12-17": ("Chicken Pot Pie", "Chicken Pot Pie with Lunch Lady Noodles"),
    "2026-12-18": ("Philly Cheesesteak", "Philly Cheesesteak with Seasoned Crinkle Fries"),
    "2026-12-21": ("Winter Break", "Winter Break"),
}


@pytest.fixture(scope="module")
def december(api):
    raw = json.loads((FIXTURES / "tusky_valley_elem_2026_12.json").read_text())
    days = {m.day: m for m in (api._parse_day(e) for e in raw["data"]) if m}
    api.mark_everyday_items(days)
    return days


@pytest.mark.parametrize("day,expected", EXPECTED.items())
def test_states(december, day, expected):
    m = december[date.fromisoformat(day)]
    assert (m.summary_for(ENTREE_ONLY), m.summary_for(FULL)) == expected


def test_alternates_never_leak_into_state(december):
    alternates = {"Turkey Bacon Ranch Wrap", "Turkey & Cheese Sub Sandwich", "Veggie Pizza Wrap",
                  "Italian Sub Sandwich with Heartzel Pretzels", "Assorted Uncrustable Combo Meals",
                  "1% White Milk", "Fresh Garden Side Salad"}
    for m in december.values():
        for alt in alternates:
            assert alt not in m.summary_for(FULL), (m.day, alt)


def test_everyday_items(december):
    everyday = set(december[date(2026, 12, 16)].everyday)
    assert {"Assorted Uncrustable Combo Meals", "1% White Milk", "Condiment Variety"} <= everyday
    assert "Holiday Ham" not in everyday


def test_winter_break(december):
    m = december[date(2026, 12, 24)]
    assert m.no_school and m.note == "Winter Break"


def test_every_school_day_has_an_entree(december):
    for m in december.values():
        if not m.no_school:
            assert m.entrees, m.day
