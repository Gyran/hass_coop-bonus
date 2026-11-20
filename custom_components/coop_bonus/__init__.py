"""Coop Månadsbonus sensors.

Home Assistant imports stay inside the setup functions so the ladder and
client can be imported without Home Assistant installed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .coordinator import CoopConfigEntry


async def async_setup_entry(hass: HomeAssistant, entry: CoopConfigEntry) -> bool:
    """Log in once, then expose the sensors."""
    from homeassistant.const import CONF_EMAIL, CONF_PASSWORD, Platform

    from .client import CoopClient, new_session
    from .coordinator import CoopCoordinator

    session = new_session()
    client = CoopClient(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD], session)
    coordinator = CoopCoordinator(hass, entry, client)
    coordinator.session = session
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception:
        await session.close()
        raise
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(
        entry, [Platform.SENSOR, Platform.BUTTON]
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CoopConfigEntry) -> bool:
    from homeassistant.const import Platform

    unload_ok = await hass.config_entries.async_unload_platforms(
        entry, [Platform.SENSOR, Platform.BUTTON]
    )
    if unload_ok:
        await entry.runtime_data.session.close()
    return unload_ok
