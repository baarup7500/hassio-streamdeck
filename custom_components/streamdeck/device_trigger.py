"""Device triggers for Stream Deck buttons."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.components.device_automation import DEVICE_TRIGGER_BASE_SCHEMA
from homeassistant.components.homeassistant.triggers import event as event_trigger
from homeassistant.const import (
    ATTR_DEVICE_ID,
    CONF_DEVICE_ID,
    CONF_DOMAIN,
    CONF_EVENT_DATA,
    CONF_PLATFORM,
    CONF_TYPE,
)
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.trigger import TriggerActionType, TriggerInfo
from homeassistant.helpers.typing import ConfigType

from .const import CONF_BUTTONS, DOMAIN

CONF_SUBTYPE = "subtype"

# Trigger type -> event name sent by the Stream Deck plugin.
TRIGGER_EVENTS = {
    "single_tap": "singleTap",
    "double_tap": "doubleTap",
    "long_press": "longPress",
    "key_down": "keyDown",
    "key_up": "keyUp",
}

TRIGGER_SCHEMA = DEVICE_TRIGGER_BASE_SCHEMA.extend(
    {
        vol.Required(CONF_TYPE): vol.In(TRIGGER_EVENTS),
        vol.Required(CONF_SUBTYPE): str,
    }
)


def _button_uuids(hass: HomeAssistant, device_id: str) -> list[str]:
    """Button ids of the Stream Deck config entries behind a device."""
    device = dr.async_get(hass).async_get(device_id)
    if device is None:
        return []
    uuids: list[str] = []
    for entry_id in device.config_entries:
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN:
            continue
        buttons = entry.data.get(CONF_BUTTONS)
        if isinstance(buttons, dict):
            uuids.extend(sorted(buttons))
    return uuids


async def async_get_triggers(
    hass: HomeAssistant, device_id: str
) -> list[dict[str, str]]:
    """List a trigger for each button and press type."""
    return [
        {
            CONF_PLATFORM: "device",
            CONF_DEVICE_ID: device_id,
            CONF_DOMAIN: DOMAIN,
            CONF_TYPE: trigger_type,
            CONF_SUBTYPE: uuid,
        }
        for uuid in _button_uuids(hass, device_id)
        for trigger_type in TRIGGER_EVENTS
    ]


async def async_attach_trigger(
    hass: HomeAssistant,
    config: ConfigType,
    action: TriggerActionType,
    trigger_info: TriggerInfo,
) -> CALLBACK_TYPE:
    """Listen for the button event that matches the trigger."""
    event_config = event_trigger.TRIGGER_SCHEMA(
        {
            event_trigger.CONF_PLATFORM: "event",
            event_trigger.CONF_EVENT_TYPE: (
                f"{DOMAIN}_{TRIGGER_EVENTS[config[CONF_TYPE]]}"
            ),
            event_trigger.CONF_EVENT_DATA: {
                ATTR_DEVICE_ID: config[CONF_DEVICE_ID],
                CONF_EVENT_DATA: config[CONF_SUBTYPE],
            },
        }
    )
    return await event_trigger.async_attach_trigger(
        hass, event_config, action, trigger_info, platform_type="device"
    )
