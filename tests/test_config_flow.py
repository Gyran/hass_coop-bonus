"""Config, reauth and options flow tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from homeassistant import config_entries
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.data_entry_flow import FlowResultType

from custom_components.coop_bonus.api import (
    CoopApiClientAuthenticationError,
    CoopApiClientCommunicationError,
    CoopApiClientError,
)
from custom_components.coop_bonus.const import CONF_UPDATE_HOURS, DOMAIN

from .conftest import EMAIL, PASSWORD

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

USER = {CONF_EMAIL: EMAIL, CONF_PASSWORD: PASSWORD}


async def test_user_flow_creates_entry(hass: HomeAssistant, mock_api) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Coop"
    assert result["data"] == USER
    assert result["options"] == {CONF_UPDATE_HOURS: 6}
    assert result["result"].unique_id == EMAIL


@pytest.mark.parametrize(
    ("error", "key"),
    [
        (CoopApiClientAuthenticationError("bad"), "auth"),
        (CoopApiClientCommunicationError("down"), "connection"),
        (CoopApiClientError("odd"), "unknown"),
        (ValueError("page had no form"), "unknown"),
    ],
)
async def test_user_flow_errors(
    hass: HomeAssistant, mock_api, error: Exception, key: str
) -> None:
    mock_api.side_effect = error
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": key}

    mock_api.side_effect = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_already_configured(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER, CONF_EMAIL: " Shopper@Example.com "}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    mock_api.assert_not_awaited()


async def test_reauth_updates_and_reloads(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    result = await mock_entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PASSWORD: "newpassword1"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert mock_entry.data == {CONF_EMAIL: EMAIL, CONF_PASSWORD: "newpassword1"}


async def test_reauth_wrong_password(hass: HomeAssistant, mock_api, mock_entry) -> None:
    mock_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    mock_api.side_effect = CoopApiClientAuthenticationError("bad")
    result = await mock_entry.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PASSWORD: "wrong"}
    )
    assert result["errors"] == {"base": "auth"}
    assert mock_entry.data[CONF_PASSWORD] == PASSWORD


async def test_options_flow(hass: HomeAssistant, mock_api, mock_entry) -> None:
    mock_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_UPDATE_HOURS: 12}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert mock_entry.options[CONF_UPDATE_HOURS] == 12
