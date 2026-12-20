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
