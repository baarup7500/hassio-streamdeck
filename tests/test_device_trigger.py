"""Device triggers fire automations on button presses."""

import asyncio
import json

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_get_device_automations,
)

from homeassistant.components import automation
from homeassistant.components.device_automation import DeviceAutomationType
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_device_trigger(hass, fake_plugin):
    """Each button has triggers, and a double tap runs the automation."""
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

    device = dr.async_get(hass).async_get_device(
        identifiers={("streamdeck", "127.0.0.1")}
    )
    assert device is not None

    triggers = await async_get_device_automations(
        hass, DeviceAutomationType.TRIGGER, device.id
    )
    types = {
        (t["type"], t["subtype"]) for t in triggers if t["domain"] == "streamdeck"
    }
    assert ("double_tap", "aaa-bbb-ccc") in types
    assert ("long_press", "aaa-bbb-ccc") in types

    calls = []
    hass.services.async_register("test", "automation", lambda call: calls.append(call))
    assert await async_setup_component(
        hass,
        automation.DOMAIN,
        {
            automation.DOMAIN: {
                "trigger": {
                    "platform": "device",
                    "domain": "streamdeck",
                    "device_id": device.id,
                    "type": "double_tap",
                    "subtype": "aaa-bbb-ccc",
                },
                "action": {"service": "test.automation"},
            }
        },
    )

    for _ in range(50):
        if fake_plugin.clients:
            break
        await asyncio.sleep(0.1)
    ws = fake_plugin.clients[0]
    await ws.send_str(json.dumps({"event": "singleTap", "args": "aaa-bbb-ccc"}))
    await ws.send_str(json.dumps({"event": "doubleTap", "args": "aaa-bbb-ccc"}))
    for _ in range(20):
        await hass.async_block_till_done()
        if calls:
            break
        await asyncio.sleep(0.1)
    assert len(calls) == 1

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_event_entity(hass, fake_plugin):
    """Each button has an event entity that records press types."""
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

    entity_id = "event.aaa_bbb_ccc_0_0_press"
    state = hass.states.get(entity_id)
    assert state is not None
    assert "long_press_start" in state.attributes["event_types"]

    for _ in range(50):
        if fake_plugin.clients:
            break
        await asyncio.sleep(0.1)
    ws = fake_plugin.clients[0]

    async def wait_for(event_type):
        for _ in range(20):
            await hass.async_block_till_done()
            state = hass.states.get(entity_id)
            if state.attributes.get("event_type") == event_type:
                return state
            await asyncio.sleep(0.1)
        raise AssertionError(f"{event_type} not seen")

    await ws.send_str(json.dumps({"event": "longPress", "args": "aaa-bbb-ccc"}))
    await wait_for("long_press_start")
    await ws.send_str(json.dumps({"event": "doubleTap", "args": "aaa-bbb-ccc"}))
    state = await wait_for("multi_press")
    assert state.attributes["press_count"] == 2

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
