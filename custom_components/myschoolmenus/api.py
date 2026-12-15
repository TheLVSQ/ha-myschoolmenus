"""Tiny client for the (unofficial) MySchoolMenus public API."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import date

import aiohttp

from collections import Counter

from .const import (
    API_BASE,
    CHOICE_TEXT,
    EVERYDAY_MIN_DAYS,
    EVERYDAY_SHARE,
    IGNORED_TEXT,
    MAX_STATE_LEN,
    SIDES_MARKERS,
)

_LOGGER = logging.getLogger(__name__)


class MySchoolMenusError(Exception):
    """Raised when the API can't be reached or returns garbage."""


@dataclass
class DayMenu:
    """One day of one menu."""

    day: date
    categories: dict[str, list[str]] = field(default_factory=dict)
    entrees: list[str] = field(default_factory=list)
    sides: list[str] = field(default_factory=list)
    everyday: list[str] = field(default_factory=list)  # set by mark_everyday_items
    special_category: str | None = None  # first category that holds food
    labeled: bool = False  # special used "With"/"Served With"/"Choice of"
    note: str | None = None  # e.g. "No School - Teacher In-Service"

    @property
    def no_school(self) -> bool:
        return self.note is not None and not self.categories

    @property
    def items(self) -> list[str]:
        return [i for items in self.categories.values() for i in items]

    @property
    def todays_entrees(self) -> list[str]:
        return [i for i in self.entrees if i not in self.everyday]

    @property
    def todays_sides(self) -> list[str]:
        return [i for i in self.sides if i not in self.everyday]

    @property
    def summary(self) -> str:
        """e.g. 'Holiday Ham with Seasoned Green Beans, Dinner Roll'."""
        if self.no_school:
            return self.note or "No school"
        entrees = self.todays_entrees or self.entrees
        sides = self.todays_sides
        if not self.items:
            return "No menu"
        # the district sometimes forgets to enter the entree; say so rather
        # than present the syrup cup as lunch
        text = " or ".join(entrees) or NOT_LISTED
        if sides:
            text += " with " + ", ".join(sides)
        return _truncate(text)

    @property
    def entree_summary(self) -> str:
        """Just the main dish(es), e.g. 'Holiday Ham'."""
        if self.no_school:
            return self.note or "No school"
        entrees = self.todays_entrees or self.entrees
        if entrees:
            return _truncate(" or ".join(entrees))
        return NOT_LISTED if self.items else "No menu"

    def summary_for(self, mode: str) -> str:
        return self.summary if mode == "entree_sides" else self.entree_summary

    @property
    def description(self) -> str:
        lines = [f"{cat}: {', '.join(items)}" for cat, items in self.categories.items() if items]
        if self.note:
            lines.insert(0, self.note)
        return "\n".join(lines)


NOT_LISTED = "Main entr\u00e9e not listed"


def _truncate(text: str, limit: int = MAX_STATE_LEN) -> str:
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(", ", 1)[0]
    return cut + "\u2026"


def reclassify_unlabeled_days(days: dict[date, DayMenu]) -> None:
    """Sort out days where the special lists entree and sides with no label.

    e.g. "Breaded Chicken Drumstick, Mashed Potatoes, Poultry Gravy, Corn" or a
    'Lunch Entree' category that mixes the day's entrees with the standing cold
    sandwiches. Other days in the same data show what those items are: anything
    listed after a "With" label is a side, anything listed outside the special's
    category (cold entrees, vegetables...) is not the day's entree.
    """
    known_sides: set[str] = set()
    known_other: set[str] = set()
    for m in days.values():
        if m.labeled:
            known_sides.update(m.sides)
        for cat, items in m.categories.items():
            if cat != m.special_category:
                known_other.update(items)

    for m in days.values():
        if m.labeled or len(m.entrees) < 2:
            continue
        entrees: list[str] = []
        sides: list[str] = []
        for item in m.entrees:
            if item in known_other:
                continue  # an alternate or standing option; stays in categories
            if item in known_sides or sides:
                sides.append(item)  # entree comes first, so the rest are sides
            else:
                entrees.append(item)
        if entrees:  # otherwise keep what we had rather than show nothing
            m.entrees, m.sides = entrees, sides


def mark_everyday_items(days: dict[date, DayMenu]) -> None:
    """Flag items that show up on most school days (milk, standing sandwich...)."""
    school_days = [m for m in days.values() if m.items]
    if len(school_days) < EVERYDAY_MIN_DAYS:
        return
    counts = Counter(i for m in school_days for i in set(m.items))
    threshold = EVERYDAY_SHARE * len(school_days)
    everyday = {i for i, c in counts.items() if c >= threshold}
    for m in days.values():
        m.everyday = [i for i in m.items if i in everyday]


class MySchoolMenusClient:
    """Fetch and parse menus."""

    def __init__(self, session: aiohttp.ClientSession, org_id: int, menu_id: int) -> None:
        self._session = session
        self._org_id = org_id
        self._menu_id = menu_id

    async def async_get_month(self, year: int, month: int) -> dict[date, DayMenu]:
        url = (
            f"{API_BASE}/organizations/{self._org_id}/menus/{self._menu_id}"
            f"/year/{year}/month/{month}/date_overwrites"
        )
        headers = {"Accept": "application/json", "x-district": str(self._org_id)}
        try:
            async with self._session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                resp.raise_for_status()
                payload = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise MySchoolMenusError(f"Error fetching {url}: {err}") from err

        if not isinstance(payload, dict) or "data" not in payload:
            raise MySchoolMenusError(f"Unexpected response shape from {url}")

        result: dict[date, DayMenu] = {}
        for entry in payload["data"] or []:
            parsed = _parse_day(entry)
            if parsed:
                result[parsed.day] = parsed
        return result


def _parse_day(entry: dict | None) -> DayMenu | None:
    if not entry or "day" not in entry:
        return None
    try:
        day = date.fromisoformat(entry["day"][:10])
    except ValueError:
        return None

    setting = entry.get("setting")
    if isinstance(setting, str):
        try:
            setting = json.loads(setting)
        except ValueError:
            setting = None
    if not isinstance(setting, dict):
        return DayMenu(day=day)

    menu = DayMenu(day=day)

    days_off = setting.get("days_off")
    if isinstance(days_off, dict) and days_off.get("status"):
        menu.note = days_off.get("description") or "No school"

    current: str | None = None
    first_category: str | None = None
    in_sides = False
    for item in setting.get("current_display") or []:
        kind = item.get("type")
        name = (item.get("name") or "").strip()
        if not name:
            continue
        lowered = name.lower().rstrip(":").strip()
        if kind == "category":
            current = name
            menu.categories.setdefault(current, [])
            if first_category is None:
                # the special is the first category, even if the district left
                # it empty that day (then the state says so instead of guessing)
                first_category = current
                menu.special_category = current
            continue
        if kind not in ("recipe", "text"):
            continue
        if kind == "text" and lowered in CHOICE_TEXT:
            if menu.entrees:  # "Drumstick, Choice of: Mashed Potatoes, Corn"
                in_sides = True
                menu.labeled = True
            continue
        if kind == "text" and lowered in SIDES_MARKERS:
            in_sides = True
            if first_category is None or current == first_category:
                menu.labeled = True
            continue
        if kind == "text" and lowered in IGNORED_TEXT:
            continue
        cat = current or "Menu"
        if first_category is None:  # menu with no category headings at all
            first_category = cat
            menu.special_category = cat
        menu.categories.setdefault(cat, []).append(name)
        if cat == first_category and not in_sides:
            menu.entrees.append(name)
        elif cat == first_category:
            menu.sides.append(name)

    # Sides come only from the special's own category. Other categories are
    # alternates and standing options (cold entree, fruit, milk); they stay in
    # `categories`. (Pulling them in as sides produced "Pizza with Turkey Sub".)

    # drop empty categories
    menu.categories = {k: v for k, v in menu.categories.items() if v}
    return menu
