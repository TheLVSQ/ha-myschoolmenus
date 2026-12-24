"""Sensors: today's menu and next school day's menu."""
from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .api import DayMenu
from .const import CONF_NAME, CONF_STATE_MODE, DEFAULT_STATE_MODE, DOMAIN
from .coordinator import MySchoolMenusCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    coord: MySchoolMenusCoordinator = hass.data[DOMAIN][entry.entry_id]
    add([
        MenuSensor(coord, entry, "today", "Today"),
        MenuSensor(coord, entry, "tomorrow", "Tomorrow"),
        MenuSensor(coord, entry, "next", "Next school day"),
    ])


class MenuSensor(CoordinatorEntity[MySchoolMenusCoordinator], SensorEntity):
    _attr_icon = "mdi:food-apple"
    _attr_has_entity_name = True

    def __init__(self, coord, entry: ConfigEntry, which: str, label: str) -> None:
        super().__init__(coord)
        self._which = which
        self._mode = entry.options.get(CONF_STATE_MODE, DEFAULT_STATE_MODE)
        self._attr_name = label
        self._attr_unique_id = f"{entry.unique_id}_{which}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.unique_id)},
            "name": entry.data[CONF_NAME],
            "manufacturer": "MySchoolMenus",
        }

    async def async_added_to_hass(self) -> None:
        """Roll over at midnight instead of waiting for the next 6-hour poll."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_change(self.hass, self._handle_midnight, hour=0, minute=0, second=0)
        )

    @callback
    def _handle_midnight(self, _now: datetime) -> None:
        self.async_write_ha_state()

    def _menu(self) -> DayMenu | None:
        today = dt_util.now().date()
        data = self.coordinator.data or {}
        if self._which == "today":
            return data.get(today)
        if self._which == "tomorrow":
            return data.get(today + timedelta(days=1))
        return self.coordinator.next_school_day(today)

    @property
    def native_value(self) -> str:
        m = self._menu()
        return m.summary_for(self._mode) if m else "No menu"

    @property
    def extra_state_attributes(self) -> dict:
        m = self._menu()
        if not m:
            return {}
        return {
            "date": m.day.isoformat(),
            "full_menu": m.summary,
            "categories": m.categories,
            "entrees": m.todays_entrees or m.entrees,
            "sides": m.todays_sides,
            "everyday": m.everyday,
            "items": m.items,
            "note": m.note,
            "no_school": m.no_school,
        }
