"""Spend, gap, and next bonus."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)

from .entity import CoopEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import BonusState, CoopCoordinator
    from .data import CoopConfigEntry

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
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Async setup entry."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(CoopSensor(coordinator, description) for description in SENSORS)


class CoopSensor(CoopEntity, SensorEntity):
    """One number from the shared poll."""

    def __init__(
        self, coordinator: CoopCoordinator, description: SensorEntityDescription
    ) -> None:
        """Initialise."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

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
