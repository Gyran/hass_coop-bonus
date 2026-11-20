"""Manual refresh, so a later automation can pull before it speaks."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import CoopConfigEntry, CoopCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CoopConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([CoopUpdateButton(coordinator)])


class CoopUpdateButton(CoordinatorEntity[CoopCoordinator], ButtonEntity):
    """Ask Coop again."""

    _attr_has_entity_name = True
    _attr_name = "Update data"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: CoopCoordinator) -> None:
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id if coordinator.config_entry else DOMAIN
        self._attr_unique_id = f"{entry_id}_update"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Coop",
            manufacturer="Coop",
            model="Månadsbonus",
        )

    async def async_press(self) -> None:
        await self.coordinator.async_request_refresh()
