"""Diagnostics for Coop Månadsbonus."""

from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import CoopConfigEntry

# The unique id is the account email.
TO_REDACT = {CONF_EMAIL, CONF_PASSWORD, "unique_id"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: CoopConfigEntry,
) -> dict[str, Any]:
    """Return redacted diagnostics for a config entry."""
    data = entry.runtime_data.coordinator.data
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "data": asdict(data) if data else None,
    }
