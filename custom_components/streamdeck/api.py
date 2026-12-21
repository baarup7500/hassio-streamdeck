"""Async client for the Stream Deck plugin's HTTP and websocket API.

Replaces the unmaintained ``streamdeckapi`` PyPI package (0.0.13), which used
the deprecated ``websockets.legacy`` client, made blocking ``requests`` calls
and pulled in server-only dependencies. This client only needs aiohttp, which
Home Assistant already ships.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import json
import logging
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)

PLUGIN_PORT = 6153
PLUGIN_INFO = "/sd/info"
PLUGIN_ICON = "/sd/icon"
PLUGIN_FEEDBACK = "/sd/feedback"
PLUGIN_CONFIG = "/sd/config"
PLUGIN_ENTITIES = "/sd/entities"

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=5)
# The plugin broadcasts a status event every 10 seconds, so 60 seconds of
# silence means the connection is dead.
RECEIVE_TIMEOUT = 60
RECONNECT_DELAY = 5


class SDApplication:
    """Stream Deck application info."""

    def __init__(self, obj: dict) -> None:
        """Init Stream Deck application object."""
        self.font: str = obj["font"]
        self.language: str = obj["language"]
        self.platform: str = obj["platform"]
        self.platform_version: str = obj["platformVersion"]
        self.version: str = obj["version"]


class SDSize:
    """Stream Deck size."""

    def __init__(self, obj: dict) -> None:
        """Init Stream Deck size object."""
        self.columns: int = obj["columns"]
        self.rows: int = obj["rows"]


class SDDevice:
    """Stream Deck device."""

    def __init__(self, obj: dict) -> None:
        """Init Stream Deck device object."""
        self.id: str = obj["id"]
        self.name: str = obj["name"]
        self.type: int = obj["type"]
        self.size = SDSize(obj["size"])


class SDButtonPosition:
    """Stream Deck button position."""

    def __init__(self, obj: dict) -> None:
        """Init Stream Deck button position object."""
        self.x_pos: int = obj["x"]
        self.y_pos: int = obj["y"]


class SDButton:
    """Stream Deck button."""

    def __init__(self, obj: dict) -> None:
        """Init Stream Deck button object."""
        self.uuid: str = obj["uuid"]
        self.device: str = obj["device"]
        self.svg: str = obj["svg"]
        self.position = SDButtonPosition(obj["position"])


class SDInfo(dict):
    """Stream Deck info. Stays a dict so it can be used as event data."""

    def __init__(self, obj: dict) -> None:
        """Init Stream Deck info object."""
        dict.__init__(self, obj)
        self.application = SDApplication(obj["application"])
        self.devices: list[SDDevice] = [SDDevice(d) for d in obj["devices"]]
        self.buttons: dict[str, SDButton] = {
            _id: SDButton(btn) for _id, btn in obj["buttons"].items()
        }


class SDWebsocketMessage:
    """Stream Deck websocket message."""

    def __init__(self, obj: dict) -> None:
        """Init Stream Deck websocket message object."""
        self.event: str = obj["event"]
        args = obj["args"]
        if args == {} or isinstance(args, str):
            self.args: Any = args
        elif isinstance(args, dict) and "buttons" not in args:
            # Plain event data, such as selectEntity's {"uuid", "entity"}.
            self.args = args
        else:
            self.args = SDInfo(args)


def get_model(info: SDInfo) -> str:
    """Get the Stream Deck model from its key layout."""
    if len(info.devices) == 0:
        return "None"
    size = info.devices[0].size
    models = {
        (3, 2): "Stream Deck Mini",
        (5, 3): "Stream Deck MK.2",
        (4, 2): "Stream Deck +",
        (8, 4): "Stream Deck XL",
    }
    return models.get((size.columns, size.rows), "Unknown")


class StreamDeckApi:
    """Client for one Stream Deck plugin instance."""

    def __init__(
        self,
        host: str,
        session: aiohttp.ClientSession,
        on_ws_message: Callable[[SDWebsocketMessage], None] | None = None,
        on_ws_connect: Callable[[], None] | None = None,
    ) -> None:
        """Init the client.

        ``session`` should be Home Assistant's shared session from
        ``async_get_clientsession(hass)``.
        """
        self._host = host
        self._session = session
        self._on_ws_message = on_ws_message
        self._on_ws_connect = on_ws_connect
        self._task: asyncio.Task | None = None
        self.connected = False

    @property
    def host(self) -> str:
        """Stream Deck plugin host."""
        return self._host

    @property
    def _base_url(self) -> str:
        return f"http://{self._host}:{PLUGIN_PORT}"

    async def get_info(self) -> SDInfo | None:
        """Get info about the Stream Deck, or None if it is unreachable."""
        url = f"{self._base_url}{PLUGIN_INFO}"
        try:
            async with self._session.get(url, timeout=REQUEST_TIMEOUT) as res:
                if res.status != 200:
                    _LOGGER.debug("Stream Deck info returned HTTP %s", res.status)
                    return None
                data = await res.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            _LOGGER.debug("Error getting Stream Deck info from %s: %s", url, err)
            return None
        try:
            return SDInfo(data)
        except (KeyError, TypeError, AttributeError):
            _LOGGER.debug("Unexpected Stream Deck info from %s", url)
            return None

    async def get_icon(self, btn: str) -> str | None:
        """Get the svg icon of a button."""
        url = f"{self._base_url}{PLUGIN_ICON}/{btn}"
        try:
            async with self._session.get(url, timeout=REQUEST_TIMEOUT) as res:
                if res.status != 200 or res.content_type != "image/svg+xml":
                    return None
                return await res.text()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            _LOGGER.debug("Error getting icon from %s: %s", url, err)
            return None

    async def update_icon(self, btn: str, svg: str) -> bool:
        """Set the svg icon of a button."""
        url = f"{self._base_url}{PLUGIN_ICON}/{btn}"
        try:
            async with self._session.post(
                url,
                data=svg.encode("utf-8"),
                headers={"Content-Type": "image/svg+xml"},
                timeout=REQUEST_TIMEOUT,
            ) as res:
                if res.status != 200:
                    _LOGGER.debug(
                        "Error setting icon for %s (HTTP %s). Is the button visible?",
                        btn,
                        res.status,
                    )
                    return False
                return True
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            _LOGGER.debug("Error sending icon to %s: %s", url, err)
            return False

    async def show_feedback(self, btn: str, kind: str) -> bool:
        """Flash Stream Deck's check mark ("ok") or warning ("alert") on a key.

        Needs plugin 2.1.0 or newer. Older plugins answer 404 and nothing happens.
        """
        url = f"{self._base_url}{PLUGIN_FEEDBACK}/{btn}"
        try:
            async with self._session.post(
                url, data=kind.encode("utf-8"), timeout=REQUEST_TIMEOUT
            ) as res:
                return res.status == 200
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            _LOGGER.debug("Error sending feedback to %s: %s", url, err)
            return False

    async def set_timing(self, long_press_ms: int, double_tap_ms: int) -> bool | None:
        """Set the plugin's long press and double tap timing.

        Returns True when the plugin took it, None when the plugin is too old
        (before 2.1.0) to support it, and False on any other error.
        """
        url = f"{self._base_url}{PLUGIN_CONFIG}"
        body = {"longPressMs": long_press_ms, "doubleTapMs": double_tap_ms}
        try:
            async with self._session.post(
                url, json=body, timeout=REQUEST_TIMEOUT
            ) as res:
                if res.status == 404:
                    return None
                if res.status != 200:
                    _LOGGER.warning(
                        "Stream Deck plugin refused the press timing (HTTP %s): %s",
                        res.status,
                        await res.text(),
                    )
                    return False
                return True
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            _LOGGER.debug("Error sending press timing to %s: %s", url, err)
            return False

    async def set_entities(
        self, options: list[dict[str, str]], current: dict[str, str]
    ) -> bool | None:
        """Send the entities a key can be linked to, for the key settings in Stream Deck.

        Returns True when the plugin took it, None when the plugin is too old
        (before 2.2.0) to support it, and False on any other error.
        """
        url = f"{self._base_url}{PLUGIN_ENTITIES}"
        try:
            async with self._session.post(
                url,
                json={"options": options, "current": current},
                timeout=REQUEST_TIMEOUT,
            ) as res:
                if res.status == 404:
                    return None
                return res.status == 200
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            _LOGGER.debug("Error sending entities to %s: %s", url, err)
            return False

    def _on_message(self, msg: str) -> None:
        """Parse a websocket message and hand it to the callback."""
        _LOGGER.debug("Websocket message: %s", msg)
        try:
            data = SDWebsocketMessage(json.loads(msg))
        except (ValueError, KeyError, TypeError, AttributeError):
            _LOGGER.debug("Could not parse websocket message")
            return
        if self._on_ws_message is not None:
            try:
                self._on_ws_message(data)
            except Exception:  # noqa: BLE001
                # A bad message must never kill the websocket loop.
                _LOGGER.exception("Error handling websocket message %s", data.event)

    async def _websocket_loop(self) -> None:
        """Keep a websocket connection to the plugin open until cancelled."""
        url = f"ws://{self._host}:{PLUGIN_PORT}"
        while True:
            try:
                async with self._session.ws_connect(url) as websocket:
                    _LOGGER.debug("Websocket connected to %s", url)
                    self.connected = True
                    if self._on_ws_connect is not None:
                        try:
                            self._on_ws_connect()
                        except Exception:  # noqa: BLE001
                            _LOGGER.exception("Error in websocket connect callback")
                    while True:
                        msg = await websocket.receive(timeout=RECEIVE_TIMEOUT)
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            self._on_message(msg.data)
                        elif msg.type in (
                            aiohttp.WSMsgType.CLOSE,
                            aiohttp.WSMsgType.CLOSING,
                            aiohttp.WSMsgType.CLOSED,
                            aiohttp.WSMsgType.ERROR,
                        ):
                            _LOGGER.debug("Websocket to %s closed", url)
                            break
            except asyncio.TimeoutError:
                _LOGGER.debug("Websocket to %s timed out, reconnecting", url)
            except aiohttp.ClientError as err:
                _LOGGER.debug("Websocket to %s failed: %s", url, err)
            finally:
                self.connected = False
            await asyncio.sleep(RECONNECT_DELAY)

    def start_websocket_loop(self) -> None:
        """Start the websocket client."""
        if self._task is None or self._task.done():
            self._task = asyncio.get_running_loop().create_task(self._websocket_loop())

    def stop_websocket_loop(self) -> None:
        """Stop the websocket client."""
        if self._task is not None:
            self._task.cancel()
            self._task = None
