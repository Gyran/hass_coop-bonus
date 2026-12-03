"""Poll Coop and refuse to publish a bonus the ladder does not agree with."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import CoopAuthError, CoopClient, CoopError
from .const import CONF_UPDATE_HOURS, DEFAULT_UPDATE_HOURS, DOMAIN
from .ladder import bonuses_match, days_until_reset, position

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class BonusState:
    """What the sensors show."""

    spend: float
    spend_to_next: float
    next_bonus: int | None
    current_bonus: int
    next_spend: int | None
    period: str
    api_bonus: int
    days_left: int


type CoopConfigEntry = ConfigEntry[CoopCoordinator]


class CoopCoordinator(DataUpdateCoordinator[BonusState]):
    """One account, one poll."""

    def __init__(
        self, hass: HomeAssistant, entry: CoopConfigEntry, client: CoopClient
    ) -> None:
        """Initialise."""
        hours = entry.options.get(CONF_UPDATE_HOURS, DEFAULT_UPDATE_HOURS)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(hours=hours),
            config_entry=entry,
        )
        self.client = client

    async def _async_update_data(self) -> BonusState:
        try:
            earnings = await self.client.monthly_earnings()
        except CoopAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except CoopError as err:
            raise UpdateFailed(str(err)) from err

        spot = position(earnings.points)
        if not bonuses_match(spot.current_bonus, earnings.bonus_kr):
            raise UpdateFailed(
                f"ladder says {spot.current_bonus} kr for "
                f"{earnings.points:g} kr spend, "
                f"Coop says {earnings.bonus_kr} kr"
            )
        now = datetime.now(ZoneInfo("Europe/Stockholm"))
        return BonusState(
            spend=spot.spend,
            spend_to_next=spot.spend_to_next,
            next_bonus=spot.next_bonus,
            current_bonus=spot.current_bonus,
            next_spend=spot.next_spend,
            period=earnings.period,
            api_bonus=earnings.bonus_kr,
            days_left=days_until_reset(now),
        )
