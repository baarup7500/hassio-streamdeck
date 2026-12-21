"""Pressing buttons linked to scripts, scenes and thermostats."""

import asyncio
import json

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)


async def _setup_entry(hass, fake_plugin, **data):
    entry = MockConfigEntry(
        domain="streamdeck",
        unique_id="127.0.0.1",
        data={
            "host": "127.0.0.1",
            "buttons": {},
            "unique_id": "127.0.0.1",
            "enabled_platforms": ["climate", "script", "scene"],
            "show_name": True,
            **data,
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


async def _link(hass, option, uuid="aaa-bbb-ccc"):
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": f"select.{uuid.replace('-', '_')}_0_0", "option": option},
        blocking=True,
    )
    await hass.async_block_till_done()


async def _tap(hass, fake_plugin, uuid="aaa-bbb-ccc"):
    await fake_plugin.clients[0].send_str(json.dumps({"event": "singleTap", "args": uuid}))
    for _ in range(20):
        await asyncio.sleep(0.05)
        await hass.async_block_till_done()


@pytest.mark.parametrize(
    ("entity_id", "service"),
    [("script.good_night", "turn_on"), ("scene.movie", "turn_on")],
)
@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_action_button(hass, fake_plugin, entity_id, service):
    """A tap on a script or scene button runs it, and it is offered in the select."""
    domain = entity_id.split(".")[0]
    hass.states.async_set(entity_id, "off", {"friendly_name": "Thing"})
    calls = async_mock_service(hass, domain, service)
    entry = await _setup_entry(hass, fake_plugin)

    select = hass.states.get("select.aaa_bbb_ccc_0_0")
    assert entity_id in select.attributes["options"]
    await _link(hass, entity_id)
    await _tap(hass, fake_plugin)

    assert len(calls) == 1
    assert calls[0].data["entity_id"] in (entity_id, [entity_id])
    # Running a script must not change what + and - control.
    assert hass.data["streamdeck"][entry.entry_id]["current"] is None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def _setup_climate(hass, fake_plugin, temperature, **data):
    fake_plugin.info["buttons"]["ddd-eee-fff"] = {
        "uuid": "ddd-eee-fff",
        "device": "d",
        "svg": "<svg/>",
        "position": {"x": 1, "y": 0},
    }
    hass.states.async_set(
        "climate.living",
        "heat",
        {"temperature": temperature, "min_temp": 7, "max_temp": 22},
    )
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = await _setup_entry(hass, fake_plugin, **data)
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.ddd_eee_fff_1_0", "option": ">>PLUS<<"},
        blocking=True,
    )
    hass.data["streamdeck"][entry.entry_id]["current"] = "climate.living"
    return entry, calls


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_climate_default_step(hass, fake_plugin):
    """Without a setting, + raises the target temperature by 0.5 degrees."""
    entry, calls = await _setup_climate(hass, fake_plugin, 20)
    await _tap(hass, fake_plugin, "ddd-eee-fff")
    assert [c.data["temperature"] for c in calls] == [20.5]
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_climate_step_setting_and_max(hass, fake_plugin):
    """The configured step is used and the result stays below max_temp."""
    entry, calls = await _setup_climate(hass, fake_plugin, 21.5, climate_step=1.0)
    await _tap(hass, fake_plugin, "ddd-eee-fff")
    assert [c.data["temperature"] for c in calls] == [22]
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
