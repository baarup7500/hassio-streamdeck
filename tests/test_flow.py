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
