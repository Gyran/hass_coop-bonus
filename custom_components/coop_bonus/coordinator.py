"""Poll Coop and refuse to publish a bonus the ladder does not agree with."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import CoopApiClientAuthenticationError, CoopApiClientError
from .const import CONF_UPDATE_HOURS, DEFAULT_UPDATE_HOURS, DOMAIN, LOGGER
from .ladder import bonuses_match, days_until_reset, position

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .api import CoopApiClient
    from .data import CoopConfigEntry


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


class CoopCoordinator(DataUpdateCoordinator[BonusState]):
    """One account, one poll."""

    config_entry: CoopConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: CoopConfigEntry, client: CoopApiClient
    ) -> None:
        """Initialise."""
        hours = entry.options.get(CONF_UPDATE_HOURS, DEFAULT_UPDATE_HOURS)
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            update_interval=timedelta(hours=hours),
            config_entry=entry,
        )
        self.client = client

    async def _async_update_data(self) -> BonusState:
        """Fetch this month's earnings and check them against the ladder."""
        try:
            earnings = await self.client.monthly_earnings()
        except CoopApiClientAuthenticationError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except CoopApiClientError as err:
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
