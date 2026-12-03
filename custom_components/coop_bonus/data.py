"""Custom types for coop_bonus."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import aiohttp
    from homeassistant.config_entries import ConfigEntry

    from .api import CoopApiClient
    from .coordinator import CoopCoordinator

type CoopConfigEntry = ConfigEntry[CoopData]


@dataclass
class CoopData:
    """Runtime data for one config entry."""

    client: CoopApiClient
    coordinator: CoopCoordinator
    session: aiohttp.ClientSession
