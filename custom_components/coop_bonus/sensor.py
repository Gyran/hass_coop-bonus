"""Spend, gap, and next bonus."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BonusState, CoopConfigEntry, CoopCoordinator

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

SENSORS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="spend",
        name="Spend",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="kr",
        suggested_display_precision=0,
    ),
    SensorEntityDescription(
        key="spend_to_next",
        name="Spend to next",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement="kr",
        suggested_display_precision=0,
    ),
    SensorEntityDescription(
        key="current_bonus",
        name="Current bonus",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement="kr",
    ),
    SensorEntityDescription(
        key="next_bonus",
        name="Next bonus",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement="kr",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CoopConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Async setup entry."""
    coordinator = entry.runtime_data
    async_add_entities(CoopSensor(coordinator, description) for description in SENSORS)


class CoopSensor(CoordinatorEntity[CoopCoordinator], SensorEntity):
    """One number from the shared poll."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: CoopCoordinator, description: SensorEntityDescription
    ) -> None:
        """Initialise."""
        super().__init__(coordinator)
        self.entity_description = description
        entry_id = (
            coordinator.config_entry.entry_id
            if coordinator.config_entry
            else description.key
        )
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Coop",
            manufacturer="Coop",
            model="Månadsbonus",
        )

    @property
    def native_value(self) -> float | int | None:
        """Return the sensor value."""
        data = self.coordinator.data
        if data is None:
            return None
        return getattr(data, self.entity_description.key)

    @property
    def extra_state_attributes(self) -> dict[str, float | int | str | None]:
        """Return extra attributes."""
        data: BonusState | None = self.coordinator.data
        if data is None:
            return {}
        return {
            "current_bonus_kr": data.current_bonus,
            "next_spend_kr": data.next_spend,
            "next_bonus_kr": data.next_bonus,
            "period": data.period,
            "api_bonus_kr": data.api_bonus,
            "days_left": data.days_left,
        }
