"""Data coordinator: pulls this month + next month."""
from __future__ import annotations

import logging
from datetime import date

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import DayMenu, MySchoolMenusClient, MySchoolMenusError, mark_everyday_items
from .const import DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


class MySchoolMenusCoordinator(DataUpdateCoordinator[dict[date, DayMenu]]):
    def __init__(self, hass: HomeAssistant, client: MySchoolMenusClient, name: str) -> None:
        super().__init__(hass, _LOGGER, name=f"{DOMAIN}_{name}", update_interval=UPDATE_INTERVAL)
        self.client = client

    async def _async_update_data(self) -> dict[date, DayMenu]:
        today = dt_util.now().date()
        nxt_year, nxt_month = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        data: dict[date, DayMenu] = {}
        try:
            data.update(await self.client.async_get_month(today.year, today.month))
        except MySchoolMenusError as err:
            raise UpdateFailed(str(err)) from err
        try:
            # next month is often unpublished; don't fail the whole update for it
            data.update(await self.client.async_get_month(nxt_year, nxt_month))
        except MySchoolMenusError as err:
            _LOGGER.debug("Next month not available yet: %s", err)
        mark_everyday_items(data)
        return data

    def next_school_day(self, after: date) -> DayMenu | None:
        """First day strictly after `after` that has food on it."""
        for d in sorted(self.data or {}):
            if d > after and self.data[d].categories:
                return self.data[d]
        return None
