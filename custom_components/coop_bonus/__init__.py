"""Coop Månadsbonus sensors."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.const import CONF_EMAIL, CONF_PASSWORD, Platform

from .api import CoopApiClient, new_session
from .coordinator import CoopCoordinator
from .data import CoopData

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import CoopConfigEntry

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BUTTON,
]


async def async_setup_entry(hass: HomeAssistant, entry: CoopConfigEntry) -> bool:
    """Log in once, then expose the sensors."""
    session = new_session()
    client = CoopApiClient(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD], session)
    coordinator = CoopCoordinator(hass, entry, client)
    entry.runtime_data = CoopData(
        client=client, coordinator=coordinator, session=session
    )
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception:
        await session.close()
        raise
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CoopConfigEntry) -> bool:
    """Unload the sensors and close the session."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        await entry.runtime_data.session.close()
    return unload_ok
