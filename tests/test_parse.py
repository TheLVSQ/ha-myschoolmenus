"""Parser tests against real menus: Tuscarawas Valley elementary and junior
high lunch, Nov 2026 - Jan 2027 (fetched from the public API)."""
import json
from datetime import date

import pytest

from conftest import FIXTURES

ENTREE_ONLY = "entree"
FULL = "entree_sides"
MONTHS = ("2026_11", "2026_12", "2027_01")


def load(api, school):
    """Parse three months together, the way the coordinator does."""
    days = {}
    for month in MONTHS:
        raw = json.loads((FIXTURES / f"{school}_{month}.json").read_text())
        days.update({m.day: m for m in (api._parse_day(e) for e in raw["data"]) if m})
    api.reclassify_unlabeled_days(days)
    api.mark_everyday_items(days)
    return days


@pytest.fixture(scope="module")
def elementary(api):
    return load(api, "elementary")


@pytest.fixture(scope="module")
def junior_high(api):
    return load(api, "junior_high")


# date: (entree-only state, entree + sides state)
ELEMENTARY = {
    "2026-12-01": ("Loaded Nachos", "Loaded Nachos with Romaine & Iceberg Lettuce Mix, Salsa Dipping Cup"),
    "2026-12-02": ("Pepperoni Pizza or Cheese Pizza", "Pepperoni Pizza or Cheese Pizza"),
    "2026-12-03": ("Johnny Marzetti Pasta", "Johnny Marzetti Pasta with Garlic Bread"),
    "2026-12-04": ("French Toast Sticks", "French Toast Sticks with Potato Starz, Maple Syrup Cup"),
    "2026-12-07": ("Boneless Chicken Wings", "Boneless Chicken Wings with Soft Pretzel Sticks"),
    "2026-12-08": ("Walking Tacos with Doritos", "Walking Tacos with Doritos"),
    # "Choice of" after the entree introduces the sides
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
    "2027-01-18": ("MLK Day", "MLK Day"),
    # district data mistakes: entree missing from the special's category
    "2026-11-13": ("Main entrée not listed", "Main entrée not listed with Potato Starz, Maple Syrup Cup"),
    "2026-11-17": ("Main entrée not listed", "Main entrée not listed"),
}

JUNIOR_HIGH = {
    "2026-12-01": ("Loaded Nachos",
                   "Loaded Nachos with Romaine & Iceberg Lettuce Mix, Sour Cream, Salsa Dipping Cup"),
    "2026-12-16": ("Holiday Ham",
                   "Holiday Ham with Cornbread Stuffing, Poultry Gravy, Dinner Roll, Cherry Pie Fluff"),
    # unlabeled: sides learned from labeled drumstick days in November
    "2026-12-10": ("Breaded Chicken Drumstick",
                   "Breaded Chicken Drumstick with Mashed Potatoes, Poultry Gravy, Corn, Dinner Roll"),
    # unlabeled: entree first, so everything after a known side is a side
    "2026-11-18": ("Roasted Turkey",
                   "Roasted Turkey with Mashed Potatoes, Poultry Gravy, Pumpkin Pie Fluff, Dinner Roll"),
    # 'Lunch Entree' mixes the day's entrees with the standing cold sandwiches
    "2027-01-04": ("Chicken Patty Sandwich or Spicy Chicken Patty Sandwich",
                   "Chicken Patty Sandwich or Spicy Chicken Patty Sandwich"),
}


@pytest.mark.parametrize("day,expected", ELEMENTARY.items())
def test_elementary(elementary, day, expected):
    m = elementary[date.fromisoformat(day)]
    assert (m.summary_for(ENTREE_ONLY), m.summary_for(FULL)) == expected


@pytest.mark.parametrize("day,expected", JUNIOR_HIGH.items())
def test_junior_high(junior_high, day, expected):
    m = junior_high[date.fromisoformat(day)]
    assert (m.summary_for(ENTREE_ONLY), m.summary_for(FULL)) == expected


STANDING = {
    "Turkey Bacon Ranch Wrap", "Turkey & Cheese Sub Sandwich", "Veggie Pizza Wrap",
    "Italian Sub Sandwich with Heartzel Pretzels", "Assorted Uncrustable Combo Meals",
    "Salad Bar", "1% White Milk", "Fresh Garden Side Salad", "Assorted Veggie Cups",
}


@pytest.mark.parametrize("school", ["elementary", "junior_high"])
def test_standing_items_never_in_state(request, school):
    for m in request.getfixturevalue(school).values():
        for item in STANDING:
            assert item not in m.summary_for(FULL), (school, m.day, item)


@pytest.mark.parametrize("school", ["elementary", "junior_high"])
def test_states_fit_home_assistant(request, school):
    for m in request.getfixturevalue(school).values():
        assert 0 < len(m.summary_for(FULL)) <= 255, (school, m.day)


def test_everyday_items(elementary):
    everyday = set(elementary[date(2026, 12, 16)].everyday)
    assert {"Assorted Uncrustable Combo Meals", "1% White Milk", "Condiment Variety"} <= everyday
    assert "Holiday Ham" not in everyday


def test_winter_break(elementary):
    m = elementary[date(2026, 12, 24)]
    assert m.no_school and m.note == "Winter Break"
