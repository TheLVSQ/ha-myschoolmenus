"""Tiny client for the (unofficial) MySchoolMenus public API."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import date

import aiohttp

from .const import API_BASE, IGNORED_TEXT, SIDES_MARKERS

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
    note: str | None = None  # e.g. "No School - Teacher In-Service"

    @property
    def no_school(self) -> bool:
        return self.note is not None and not self.categories

    @property
    def items(self) -> list[str]:
        return [i for items in self.categories.values() for i in items]

    @property
    def summary(self) -> str:
        """e.g. 'Holiday Ham with Seasoned Green Beans, Dinner Roll'."""
        if self.no_school:
            return self.note or "No school"
        if not self.entrees and not self.sides:
            return "No menu"
        text = " or ".join(self.entrees) or ", ".join(self.sides)
        if self.entrees and self.sides:
            text += " with " + ", ".join(self.sides)
        return text

    @property
    def description(self) -> str:
        lines = [f"{cat}: {', '.join(items)}" for cat, items in self.categories.items() if items]
        if self.note:
            lines.insert(0, self.note)
        return "\n".join(lines)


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
                first_category = current
            continue
        if kind not in ("recipe", "text"):
            continue
        if kind == "text" and lowered in SIDES_MARKERS:
            in_sides = True
            continue
        if kind == "text" and lowered in IGNORED_TEXT:
            continue
        cat = current or "Menu"
        if first_category is None:
            first_category = cat
        menu.categories.setdefault(cat, []).append(name)
        if cat == first_category and not in_sides:
            menu.entrees.append(name)
        else:
            menu.sides.append(name)

    # drop empty categories
    menu.categories = {k: v for k, v in menu.categories.items() if v}
    return menu
