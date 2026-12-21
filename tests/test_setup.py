"""Set up the integration against a fake Stream Deck plugin."""

import asyncio
import json

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import callback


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


async def _setup_entry(hass, fake_plugin):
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
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    for _ in range(50):
        if fake_plugin.clients:
            break
        await asyncio.sleep(0.1)
    assert fake_plugin.clients, "websocket never connected"
    return entry


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_unknown_button_does_not_kill_websocket(hass, fake_plugin):
    """A tap on a button HA doesn't know yet must not stop the websocket."""
    events = []
    # A @callback listener runs in the event loop, so events keep their order.
    hass.bus.async_listen(
        "streamdeck_singleTap", callback(lambda e: events.append(e.data))
    )
    entry = await _setup_entry(hass, fake_plugin)
    ws = fake_plugin.clients[0]

    await ws.send_str(json.dumps({"event": "singleTap", "args": "not-known-yet"}))
    await ws.send_str(json.dumps({"event": "singleTap", "args": "aaa-bbb-ccc"}))
    for _ in range(20):
        if len(events) == 2:
            break
        await asyncio.sleep(0.1)
    assert [e["event_data"] for e in events] == ["not-known-yet", "aaa-bbb-ccc"]
    assert len(fake_plugin.clients) == 1, "websocket reconnected"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_new_button_appears(hass, fake_plugin):
    """A button added on the Stream Deck after setup gets a select entity."""
    entry = await _setup_entry(hass, fake_plugin)
    assert len(hass.states.async_entity_ids("select")) == 1

    fake_plugin.info["buttons"]["ddd-eee-fff"] = {
        "uuid": "ddd-eee-fff",
        "device": "d",
        "svg": "<svg/>",
        "position": {"x": 1, "y": 0},
    }
    await fake_plugin.clients[0].send_str(
        json.dumps({"event": "appear", "args": "ddd-eee-fff"})
    )
    for _ in range(50):
        await hass.async_block_till_done()
        if len(hass.states.async_entity_ids("select")) == 2:
            break
        await asyncio.sleep(0.1)
    assert len(hass.states.async_entity_ids("select")) == 2
    assert "ddd-eee-fff" in entry.data["buttons"]

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_entity_state_change_updates_icon(hass, fake_plugin):
    """Linking a light and changing its state pushes a new icon with its name."""
    hass.states.async_set("light.desk", "off", {"friendly_name": "Desk & <Lamp>"})
    entry = await _setup_entry(hass, fake_plugin)
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.aaa_bbb_ccc_0_0", "option": "light.desk"},
        blocking=True,
    )
    await hass.async_block_till_done()
    fake_plugin.icons.clear()

    hass.states.async_set(
        "light.desk", "on", {"friendly_name": "Desk & <Lamp>", "brightness": 255}
    )
    for _ in range(20):
        await hass.async_block_till_done()
        if "aaa-bbb-ccc" in fake_plugin.icons:
            break
        await asyncio.sleep(0.1)
    svg = fake_plugin.icons["aaa-bbb-ccc"]
    assert "Desk &amp; &lt;Lamp&gt;" in svg
    assert "100%" in svg
    # The light icon is drawn inline: Stream Deck ignores nested <svg>.
    assert svg.count("<svg") == 1
    assert "<path" in svg

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
