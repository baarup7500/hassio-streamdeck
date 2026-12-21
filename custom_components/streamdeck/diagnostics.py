"""Diagnostics for the Stream Deck integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_UNIQUE_ID
from homeassistant.core import HomeAssistant

from .api import StreamDeckApi
from .const import CONF_BUTTONS, DATA_API, DATA_CURRENT_ENTITY, DOMAIN

TO_REDACT = {CONF_HOST, CONF_UNIQUE_ID, "title"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a Stream Deck config entry."""
    entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
    api: StreamDeckApi | None = entry_data.get(DATA_API)

    buttons = {}
    for uuid, config in (entry.data.get(CONF_BUTTONS) or {}).items():
        if not isinstance(config, dict):
            continue
        entity_id = config.get("entity") or None
        state = hass.states.get(entity_id) if entity_id else None
        buttons[uuid] = {
            "button_type": getattr(
                config.get("button_type"), "name", config.get("button_type")
            ),
            "entity": entity_id,
            "entity_state": state.state if state is not None else None,
        }

    plugin: dict[str, Any] | None = None
    if api is not None:
        info = await api.get_info()
        if info is not None:
            plugin = {
                "application": dict(info["application"]),
                "plugin": info.get("plugin"),
                "timing": info.get("timing"),
                "devices": info["devices"],
                "buttons": {
                    context: {
                        "uuid": button.get("uuid"),
                        "position": button.get("position"),
                        "svg_length": len(button.get("svg") or ""),
                    }
                    for context, button in info["buttons"].items()
                },
            }

    data = {k: v for k, v in entry.data.items() if k != CONF_BUTTONS}
    return {
        "entry": async_redact_data(
            {"title": entry.title, "version": entry.version, "data": data},
            TO_REDACT,
        ),
        "websocket_connected": api.connected if api is not None else False,
        "current_entity": entry_data.get(DATA_CURRENT_ENTITY),
        "buttons": buttons,
        # None means the plugin did not answer.
        "plugin": plugin,
    }
