"""Calendar entity: one all-day event per menu day."""
from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .api import DayMenu
from .const import CONF_NAME, CONF_STATE_MODE, DEFAULT_STATE_MODE, DOMAIN
from .coordinator import MySchoolMenusCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    add([MenuCalendar(hass.data[DOMAIN][entry.entry_id], entry)])


def _event(m: DayMenu, mode: str) -> CalendarEvent:
    return CalendarEvent(
        start=m.day,
        end=m.day + timedelta(days=1),
        summary=m.summary_for(mode),
        description=m.description,
    )


class MenuCalendar(CoordinatorEntity[MySchoolMenusCoordinator], CalendarEntity):
    _attr_has_entity_name = True
    _attr_name = None  # use the device name

    def __init__(self, coord, entry: ConfigEntry) -> None:
        super().__init__(coord)
        self._attr_unique_id = f"{entry.unique_id}_calendar"
        self._mode = entry.options.get(CONF_STATE_MODE, DEFAULT_STATE_MODE)
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.unique_id)},
            "name": entry.data[CONF_NAME],
            "manufacturer": "MySchoolMenus",
        }

    def _days(self):
        return [m for _, m in sorted((self.coordinator.data or {}).items()) if m.categories or m.note]

    @property
    def event(self) -> CalendarEvent | None:
        today = dt_util.now().date()
        for m in self._days():
            if m.day >= today:
                return _event(m, self._mode)
        return None

    async def async_get_events(self, hass, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        s, e = start_date.date(), end_date.date()
        return [_event(m, self._mode) for m in self._days() if s <= m.day <= e]
