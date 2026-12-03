"""Base entity for the Coop account."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL
from .coordinator import CoopCoordinator


class CoopEntity(CoordinatorEntity[CoopCoordinator]):
    """Entity on the one device a Coop account gets."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: CoopCoordinator, key: str) -> None:
        """Set the unique id and the device from the config entry."""
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Coop",
            manufacturer=MANUFACTURER,
            model=MODEL,
        )
