"""Shared fixtures for Coop Månadsbonus tests."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.coop_bonus.api import MonthlyEarnings
from custom_components.coop_bonus.const import (
    CONF_UPDATE_HOURS,
    DEFAULT_UPDATE_HOURS,
    DOMAIN,
)

EMAIL = "shopper@example.com"
PASSWORD = "password123"  # noqa: S105

# 2 500 kr of spend sits on the 2 000 kr step, which pays 30 kr.
EARNINGS = {
    "year": 2026,
    "month": 12,
    "coopPointEarningsTotalPoints": 2500,
    "coopPointEarningsValueKr": 30,
}


@pytest.fixture(autouse=True)
def _enable_custom_integrations(enable_custom_integrations):
    """Let HA load custom_components/coop_bonus."""


@pytest.fixture
def mock_entry() -> MockConfigEntry:
    """Return a config entry with a stored login."""
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id=EMAIL,
        title="Coop",
        data={CONF_EMAIL: EMAIL, CONF_PASSWORD: PASSWORD},
        options={CONF_UPDATE_HOURS: DEFAULT_UPDATE_HOURS},
    )


@pytest.fixture
def mock_api():
    """Patch the network layer: the one call that logs in and fetches."""
    with patch(
        "custom_components.coop_bonus.api.CoopApiClient.monthly_earnings",
        AsyncMock(return_value=MonthlyEarnings(EARNINGS)),
    ) as earnings:
        yield earnings
