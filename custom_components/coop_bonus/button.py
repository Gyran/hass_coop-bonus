"""Manual refresh, so a later automation can pull before it speaks."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory

from .entity import CoopEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import CoopCoordinator
    from .data import CoopConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CoopConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the refresh button."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities([CoopUpdateButton(coordinator)])


class CoopUpdateButton(CoopEntity, ButtonEntity):
    """Ask Coop again."""

    _attr_name = "Update data"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: CoopCoordinator) -> None:
        """Set up the button and its device."""
        super().__init__(coordinator, "update")

    async def async_press(self) -> None:
        """Refresh now."""
        await self.coordinator.async_request_refresh()
