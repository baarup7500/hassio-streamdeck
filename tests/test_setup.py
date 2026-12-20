"""Set up the integration against a fake Stream Deck plugin."""
import asyncio
import json

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.config_entries import ConfigEntryState


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_setup_and_websocket(hass, fake_plugin):
    """Entry loads, websocket connects, icons are pushed and taps become events."""
    events = []
    hass.bus.async_listen("streamdeck_singleTap", lambda e: events.append(e.data))
    entry = MockConfigEntry(
        domain="streamdeck",
        unique_id="127.0.0.1",
        data={
            "host": "127.0.0.1",
            "buttons": {},
            "unique_id": "127.0.0.1",
            "enabled_platforms": ["light"],
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    for _ in range(50):
        if fake_plugin.clients and fake_plugin.icons:
            break
        await asyncio.sleep(0.1)
    assert fake_plugin.clients, "websocket never connected"
    assert "aaa-bbb-ccc" in fake_plugin.icons, "default icon not pushed on connect"

    await fake_plugin.clients[0].send_str(
        json.dumps({"event": "singleTap", "args": "aaa-bbb-ccc"})
    )
    await asyncio.sleep(0.2)
    await hass.async_block_till_done()
    assert events and events[0]["event_data"] == "aaa-bbb-ccc"
    assert len(hass.states.async_entity_ids("select")) == 1

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
