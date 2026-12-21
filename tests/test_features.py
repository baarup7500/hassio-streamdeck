"""Locks, key feedback, press timing and diagnostics."""

import asyncio
import json

import pytest
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.streamdeck.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .test_buttons import _link, _setup_entry, _tap

UUID = "aaa-bbb-ccc"


async def _send(hass, fake_plugin, event, uuid=UUID):
    await fake_plugin.clients[0].send_str(json.dumps({"event": event, "args": uuid}))
    for _ in range(20):
        await asyncio.sleep(0.05)
        await hass.async_block_till_done()


async def _unload(hass, entry):
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_lock_tap_locks(hass, fake_plugin):
    """A tap on an unlocked lock locks it. An unlocked lock is a green door."""
    hass.states.async_set("lock.front", "unlocked", {"friendly_name": "Front"})
    lock = async_mock_service(hass, "lock", "lock")
    unlock = async_mock_service(hass, "lock", "unlock")
    entry = await _setup_entry(hass, fake_plugin, enabled_platforms=["lock"])
    assert "lock.front" in hass.states.get("select.aaa_bbb_ccc_0_0").attributes["options"]
    await _link(hass, "lock.front")
    await _tap(hass, fake_plugin)

    assert len(lock) == 1 and not unlock
    assert "#4caf50" in fake_plugin.icons[UUID]
    await _unload(hass, entry)


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_locked_lock_needs_long_press(hass, fake_plugin):
    """A tap never unlocks: it shows a warning. Holding the key unlocks."""
    hass.states.async_set("lock.front", "locked", {"friendly_name": "Front"})
    lock = async_mock_service(hass, "lock", "lock")
    unlock = async_mock_service(hass, "lock", "unlock")
    entry = await _setup_entry(hass, fake_plugin, enabled_platforms=["lock"])
    await _link(hass, "lock.front")

    await _tap(hass, fake_plugin)
    assert not lock and not unlock
    assert fake_plugin.feedback == [(UUID, "alert")]

    await _send(hass, fake_plugin, "longPress")
    assert len(unlock) == 1 and not lock
    # A locked lock is a red door with no text on the key.
    assert "#db4437" in fake_plugin.icons[UUID]
    assert "<text" not in fake_plugin.icons[UUID]
    # Stream Deck ignores nested <svg> elements, so the icon must be inline.
    assert fake_plugin.icons[UUID].count("<svg") == 1
    assert "<path" in fake_plugin.icons[UUID]
    # A lock is not something + and - can change.
    assert hass.data["streamdeck"][entry.entry_id]["current"] is None
    await _unload(hass, entry)


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_script_shows_check_mark(hass, fake_plugin):
    """Running a script flashes a check mark, unless feedback is off."""
    hass.states.async_set("script.night", "off", {"friendly_name": "Night"})
    async_mock_service(hass, "script", "turn_on")
    entry = await _setup_entry(hass, fake_plugin)
    await _link(hass, "script.night")
    await _tap(hass, fake_plugin)
    assert fake_plugin.feedback == [(UUID, "ok")]

    hass.config_entries.async_update_entry(
        entry, data={**entry.data, "press_feedback": False}
    )
    await _tap(hass, fake_plugin)
    assert fake_plugin.feedback == [(UUID, "ok")]
    await _unload(hass, entry)


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_unavailable_entity_shows_warning(hass, fake_plugin):
    """A tap on an unavailable entity does nothing but show a warning."""
    hass.states.async_set("script.night", "unavailable")
    calls = async_mock_service(hass, "script", "turn_on")
    entry = await _setup_entry(hass, fake_plugin)
    await _link(hass, "script.night")
    await _tap(hass, fake_plugin)
    assert not calls
    assert fake_plugin.feedback == [(UUID, "alert")]
    await _unload(hass, entry)


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_timing_sent_to_plugin(hass, fake_plugin):
    """The press timing is sent when the websocket connects and when options change."""
    entry = await _setup_entry(hass, fake_plugin, long_press_ms=1000, double_tap_ms=0)
    for _ in range(20):
        if fake_plugin.timing:
            break
        await asyncio.sleep(0.05)
    assert fake_plugin.timing[-1] == {"longPressMs": 1000, "doubleTapMs": 0}

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "show_name": True,
            "enabled_platforms": ["script"],
            "climate_step": 0.5,
            "press_feedback": True,
            "long_press_ms": 500,
            "double_tap_ms": 250,
        },
    )
    await hass.async_block_till_done()
    assert entry.data["long_press_ms"] == 500
    assert fake_plugin.timing[-1] == {"longPressMs": 500, "doubleTapMs": 250}
    await _unload(hass, entry)


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_diagnostics(hass, fake_plugin):
    """Diagnostics show buttons and plugin info, without the host."""
    hass.states.async_set("script.night", "off")
    entry = await _setup_entry(hass, fake_plugin)
    await _link(hass, "script.night")

    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["entry"]["data"]["host"] == "**REDACTED**"
    assert diag["websocket_connected"] is True
    assert diag["buttons"][UUID] == {
        "button_type": "ENTITY_BUTTON",
        "entity": "script.night",
        "entity_state": "off",
    }
    assert diag["plugin"]["devices"][0]["name"] == "SD"
    assert "svg" not in diag["plugin"]["buttons"][UUID]
    assert "127.0.0.1" not in json.dumps(diag, default=str)
    await _unload(hass, entry)
