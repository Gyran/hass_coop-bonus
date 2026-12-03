"""Setup, entities, coordinator errors, diagnostics and unload."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.coop_bonus.api import (
    CoopApiClientAuthenticationError,
    CoopApiClientCommunicationError,
    MonthlyEarnings,
)
from custom_components.coop_bonus.const import DOMAIN
from custom_components.coop_bonus.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import EARNINGS, EMAIL, PASSWORD

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


async def _setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_setup_creates_entities(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    await _setup(hass, mock_entry)
    assert mock_entry.state is ConfigEntryState.LOADED
    entry_id = mock_entry.entry_id
    ent_reg = er.async_get(hass)
    entities = er.async_entries_for_config_entry(ent_reg, entry_id)
    assert {e.unique_id for e in entities} == {
        f"{entry_id}_spend",
        f"{entry_id}_spend_to_next",
        f"{entry_id}_current_bonus",
        f"{entry_id}_next_bonus",
        f"{entry_id}_update",
    }
    assert {e.entity_id for e in entities} == {
        "sensor.coop_spend",
        "sensor.coop_spend_to_next",
        "sensor.coop_current_bonus",
        "sensor.coop_next_bonus",
        "button.coop_update_data",
    }
    assert hass.states.get("sensor.coop_spend").state == "2500.0"
    assert hass.states.get("sensor.coop_spend_to_next").state == "1500.0"
    assert hass.states.get("sensor.coop_current_bonus").state == "30"
    assert hass.states.get("sensor.coop_next_bonus").state == "60"

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry_id), entry_id
    )
    assert device is not None
    assert device.name == "Coop"
    assert device.manufacturer == "Coop"
    assert device.model == "Månadsbonus"


async def test_setup_auth_error_starts_reauth(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_api.side_effect = CoopApiClientAuthenticationError("bad")
    mock_entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_REAUTH]


async def test_setup_communication_error_retries(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_api.side_effect = CoopApiClientCommunicationError("down")
    mock_entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.SETUP_RETRY


async def test_failed_refresh_keeps_last_data(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    await _setup(hass, mock_entry)
    coordinator = mock_entry.runtime_data.coordinator
    mock_api.side_effect = CoopApiClientCommunicationError("down")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert not coordinator.last_update_success
    assert coordinator.data.spend == 2500
    assert hass.states.get("sensor.coop_spend").state == "unavailable"


async def test_ladder_mismatch_fails_update(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    await _setup(hass, mock_entry)
    coordinator = mock_entry.runtime_data.coordinator
    mock_api.return_value = MonthlyEarnings(
        {**EARNINGS, "coopPointEarningsValueKr": 999}
    )
    await coordinator.async_refresh()
    assert not coordinator.last_update_success


async def test_update_button_refreshes(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    await _setup(hass, mock_entry)
    before = mock_api.await_count
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.coop_update_data"}, blocking=True
    )
    await hass.async_block_till_done()
    assert mock_api.await_count == before + 1


async def test_diagnostics_redacts(hass: HomeAssistant, mock_api, mock_entry) -> None:
    await _setup(hass, mock_entry)
    diag = await async_get_config_entry_diagnostics(hass, mock_entry)
    text = str(diag)
    for secret in (EMAIL, PASSWORD):
        assert secret not in text
    assert diag["data"]["spend"] == 2500


async def test_unload_closes_session(hass: HomeAssistant, mock_api, mock_entry) -> None:
    await _setup(hass, mock_entry)
    session = mock_entry.runtime_data.session
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.NOT_LOADED
    assert session.closed
