"""Event entities for Stream Deck button presses.

Each button gets an event entity, so presses show up in the automation
editor when you pick the Stream Deck device ("Event received"), next to the
device triggers.
"""

from __future__ import annotations

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import device_info, get_unique_id
from .api import StreamDeckApi
from .const import DATA_API, DOMAIN

# Plugin event -> (event type, extra event data). The names follow Home
# Assistant's standard button event types.
PLUGIN_EVENTS: dict[str, tuple[str, dict[str, int]]] = {
    "keyDown": ("press_start", {}),
    "keyUp": ("press_end", {}),
    "singleTap": ("single_press", {}),
    "doubleTap": ("multi_press", {"press_count": 2}),
    "longPress": ("long_press_start", {}),
}


def press_signal(entry_id: str, uuid: str) -> str:
    """Dispatcher signal for presses of one button."""
    return f"{DOMAIN}_{entry_id}_{uuid}_press"


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up an event entity per Stream Deck button."""
    api: StreamDeckApi = hass.data[DOMAIN][entry.entry_id][DATA_API]
    info = await api.get_info()
    if info is None:
        return

    async_add_entities(
        StreamDeckButtonEvent(
            entry,
            button_info.uuid,
            f"{button_info.position.x_pos}|{button_info.position.y_pos}",
        )
        for button_info in info.buttons.values()
    )


class StreamDeckButtonEvent(EventEntity):
    """Presses of one Stream Deck button."""

    _attr_device_class = EventDeviceClass.BUTTON
    _attr_event_types = [event_type for event_type, _ in PLUGIN_EVENTS.values()]
    _attr_translation_key = "button"
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, uuid: str, position: str) -> None:
        """Init the event entity."""
        self._entry_id = entry.entry_id
        self._uuid = uuid
        self._attr_name = f"{uuid} ({position}) press"
        self._attr_unique_id = get_unique_id(uuid, "event")
        self._attr_device_info = device_info(entry)
        self._attr_extra_state_attributes = {"uuid": uuid, "position": position}

    async def async_added_to_hass(self) -> None:
        """Listen for presses of this button."""
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, press_signal(self._entry_id, self._uuid), self._on_press
            )
        )

    @callback
    def _on_press(self, plugin_event: str) -> None:
        """Fire the event that matches the plugin event."""
        mapped = PLUGIN_EVENTS.get(plugin_event)
        if mapped is None:
            return
        event_type, data = mapped
        self._trigger_event(event_type, data)
        self.async_write_ha_state()
