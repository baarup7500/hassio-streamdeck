"""Test the user config flow."""
import pytest

from homeassistant.data_entry_flow import FlowResultType


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_user_flow(hass, fake_plugin):
    """Adding a Stream Deck by host creates an entry with its model."""
    result = await hass.config_entries.flow.async_init(
        "streamdeck", context={"source": "user"}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "SD",
            "host": "127.0.0.1",
            "show_name": True,
            "enabled_platforms": ["light"],
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["model"] == "Stream Deck MK.2"
    assert result["data"]["version"] == "7"
    await hass.async_block_till_done()


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_ssdp_discovery_flow(hass, fake_plugin):
    """A discovered Stream Deck shows the setup form and creates an entry."""
    from homeassistant.helpers.service_info.ssdp import SsdpServiceInfo

    discovery = SsdpServiceInfo(
        ssdp_usn="uuid:x::urn:home-assistant-device:stream-deck",
        ssdp_st="urn:home-assistant-device:stream-deck",
        ssdp_location="http://127.0.0.1:10293/upnp/desc.html",
        upnp={},
    )
    result = await hass.config_entries.flow.async_init(
        "streamdeck", context={"source": "ssdp"}, data=discovery
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    # The form must have fields, with the discovered host filled in.
    schema = result["data_schema"]
    assert schema is not None
    host_key = next(k for k in schema.schema if k == "host")
    assert host_key.default() == "127.0.0.1"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "SD",
            "host": "127.0.0.1",
            "show_name": True,
            "enabled_platforms": ["light"],
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["host"] == "127.0.0.1"
    await hass.async_block_till_done()


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_options_flow_climate_step(hass, fake_plugin):
    """The options flow stores the thermostat step."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain="streamdeck",
        unique_id="127.0.0.1",
        data={
            "host": "127.0.0.1",
            "buttons": {},
            "unique_id": "127.0.0.1",
            "enabled_platforms": ["light"],
            "show_name": True,
        },
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == "form"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"show_name": False, "enabled_platforms": ["climate", "script"], "climate_step": 1},
    )
    assert result["type"] == "create_entry"
    assert entry.data["climate_step"] == 1.0
    assert entry.data["enabled_platforms"] == ["climate", "script"]
