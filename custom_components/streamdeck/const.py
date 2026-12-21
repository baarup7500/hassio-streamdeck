"""Constants for the Stream Deck integration."""

from homeassistant.components import climate, input_boolean
from homeassistant.const import Platform

DOMAIN = "streamdeck"
MANUFACTURER = "Elgato"

# Data const
DATA_API = "api"
DATA_CURRENT_ENTITY = "current"
DATA_SELECT_ENTITIES = "select"
DATA_SENT_ENTITIES = "sent_entities"

# Config entry const
CONF_BUTTONS = "buttons"
CONF_ENABLED_PLATFORMS = "enabled_platforms"
CONF_VERSION = "version"
CONF_SHOW_NAME = "show_name"
CONF_CLIMATE_STEP = "climate_step"
CONF_LONG_PRESS_MS = "long_press_ms"
CONF_DOUBLE_TAP_MS = "double_tap_ms"
CONF_PRESS_FEEDBACK = "press_feedback"

# Press timing, sent to the Stream Deck plugin (2.1.0+). These match the
# plugin's own defaults. A double tap time of 0 turns double tap off.
DEFAULT_LONG_PRESS_MS = 700
MIN_LONG_PRESS_MS = 200
MAX_LONG_PRESS_MS = 3000
DEFAULT_DOUBLE_TAP_MS = 300
MIN_DOUBLE_TAP_MS = 0
MAX_DOUBLE_TAP_MS = 1000

TOGGLEABLE_PLATFORMS = [
    climate.DOMAIN,
    Platform.COVER,
    Platform.FAN,
    Platform.HUMIDIFIER,
    input_boolean.DOMAIN,
    Platform.LIGHT,
    Platform.MEDIA_PLAYER,
    Platform.REMOTE,
    Platform.SIREN,
    Platform.SWITCH,
    Platform.VACUUM,
]
DEFAULT_ICONS = {
    climate.DOMAIN: "mdi:home-thermometer-outline",
    Platform.COVER: "mdi:window-closed",
    Platform.FAN: "mdi:fan",
    Platform.HUMIDIFIER: "mdi:air-humidifier",
    input_boolean.DOMAIN: "mdi:toggle-switch-off-outline",
    Platform.LIGHT: "mdi:lightbulb",
    Platform.MEDIA_PLAYER: "mdi:cast",
    Platform.REMOTE: "mdi:remote",
    Platform.SIREN: "mdi:bullhorn",
    Platform.SWITCH: "mdi:toggle-switch-variant",
    Platform.VACUUM: "mdi:vacuum",
    "script": "mdi:script-text-play",
    "scene": "mdi:palette",
    "button": "mdi:gesture-tap-button",
    "input_button": "mdi:gesture-tap-button",
    Platform.LOCK: "mdi:door-closed-lock",
}
# Icons for locks that have no icon of their own, by state.
LOCK_ICONS = {
    "locked": "mdi:door-closed-lock",
    "locking": "mdi:door-closed",
    "unlocking": "mdi:door-closed",
    "unlocked": "mdi:door-open",
    "opening": "mdi:door-open",
    "open": "mdi:door-open",
    "jammed": "mdi:door-closed",
}
# Platforms whose entities run an action when pressed instead of toggling.
# Maps the platform to the service that is called.
ACTION_PLATFORMS = {
    "script": "turn_on",
    "scene": "turn_on",
    "button": "press",
    "input_button": "press",
}

UP_DOWN_PLATFORMS = [climate.DOMAIN, Platform.LIGHT, Platform.MEDIA_PLAYER]
LIGHT_UP_DOWN_STEPS = 15
DEFAULT_CLIMATE_STEP = 0.5
MIN_CLIMATE_STEP = 0.1
MAX_CLIMATE_STEP = 5.0
VOLUME_UP_DOWN_STEPS = 0.1

AVAILABLE_PLATFORMS: list[str] = [
    *TOGGLEABLE_PLATFORMS,
    *ACTION_PLATFORMS,
    Platform.LOCK,
]
DEFAULT_PLATFORMS: list[str] = [climate.DOMAIN, Platform.LIGHT]

SELECT_OPTION_UP = ">>PLUS<<"
SELECT_OPTION_DOWN = ">>MINUS<<"
SELECT_DEFAULT_OPTIONS = [
    "",
    SELECT_OPTION_UP,
    SELECT_OPTION_DOWN,
]

EVENT_APPEAR = "appear"
EVENT_SHORT_PRESS = "singleTap"
EVENT_LONG_PRESS = "longPress"
EVENT_DOUBLE_PRESS = "doubleTap"
EVENT_SELECT_ENTITY = "selectEntity"

FEEDBACK_OK = "ok"
FEEDBACK_ALERT = "alert"

MDI_PREFIX = "mdi:"
MDI_DEFAULT = "mdi:help"

ATTR_POSITION = "position"
ATTR_UUID = "uuid"

COLOR_ON = "#ffc107"
COLOR_OFF = "#44739e"
COLOR_ACTIVE = "#fff"
COLOR_INACTIVE = "#6f6f6f"
COLOR_UNAVAILABLE = "#6f6f6f"
COLOR_MODIFIER = "#ffc107"
COLOR_ALERT = "#db4437"
COLOR_LOCKED = "#db4437"
COLOR_UNLOCKED = "#4caf50"
