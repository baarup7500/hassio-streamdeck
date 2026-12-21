"""Picking a key's entity in the Stream Deck app (plugin 2.2.0+)."""

import asyncio
import json

import pytest

from .test_buttons import _setup_entry

UUID = "aaa-bbb-ccc"


async def _settle(hass, check, tries=40):
    for _ in range(tries):
        await asyncio.sleep(0.05)
        await hass.async_block_till_done()
        if check():
            return


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_entities_sent_and_picked(hass, fake_plugin):
    """Home Assistant sends the entity list, and a pick in Stream Deck links the key."""
    hass.states.async_set("script.night", "off", {"friendly_name": "Good night"})
    hass.states.async_set("climate.living", "heat", {"temperature": 20})
    entry = await _setup_entry(hass, fake_plugin)

    await _settle(hass, lambda: fake_plugin.entities)
    sent = fake_plugin.entities[-1]
    assert {"id": "script.night", "name": "Good night"} in sent["options"]
    assert {"id": ">>PLUS<<", "name": ">>PLUS<<"} in sent["options"]
    assert sent["current"] == {UUID: ""}

    await fake_plugin.clients[0].send_str(
        json.dumps({"event": "selectEntity", "args": {"uuid": UUID, "entity": "script.night"}})
    )
    await _settle(
        hass, lambda: fake_plugin.entities[-1]["current"] == {UUID: "script.night"}
    )
    assert hass.states.get("select.aaa_bbb_ccc_0_0").state == "script.night"
    assert entry.data["buttons"][UUID]["entity"] == "script.night"
    assert fake_plugin.entities[-1]["current"] == {UUID: "script.night"}

    # +/- keys are picked the same way.
    await fake_plugin.clients[0].send_str(
        json.dumps({"event": "selectEntity", "args": {"uuid": UUID, "entity": ">>PLUS<<"}})
    )
    await _settle(hass, lambda: fake_plugin.entities[-1]["current"] == {UUID: ">>PLUS<<"})
    assert hass.states.get("select.aaa_bbb_ccc_0_0").state == ">>PLUS<<"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_pick_of_disabled_platform_is_ignored(hass, fake_plugin):
    """An entity whose platform is not enabled can't be linked from Stream Deck."""
    hass.states.async_set("lock.front", "locked")
    entry = await _setup_entry(hass, fake_plugin)
    await fake_plugin.clients[0].send_str(
        json.dumps({"event": "selectEntity", "args": {"uuid": UUID, "entity": "lock.front"}})
    )
    await _settle(hass, lambda: False, tries=10)
    assert hass.states.get("select.aaa_bbb_ccc_0_0").state in ("", "unknown")
    assert entry.data["buttons"][UUID]["entity"] == ""

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
