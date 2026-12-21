"""Fixtures for Stream Deck tests."""
import copy
import json
from types import SimpleNamespace

from aiohttp import web
import pytest

# Import our package before the test helper puts its own custom_components
# on the path, so Home Assistant finds this integration.
import custom_components.streamdeck  # noqa: F401

pytest_plugins = ["pytest_homeassistant_custom_component"]

INFO = {
    "application": {
        "font": "x",
        "language": "en",
        "platform": "mac",
        "platformVersion": "15",
        "version": "7",
    },
    "devices": [
        {"id": "d", "name": "SD", "type": 0, "size": {"columns": 5, "rows": 3}}
    ],
    "buttons": {
        "aaa-bbb-ccc": {
            "uuid": "aaa-bbb-ccc",
            "device": "d",
            "svg": "<svg/>",
            "position": {"x": 0, "y": 0},
        }
    },
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load custom_components/ in every test."""
    yield


@pytest.fixture
async def fake_plugin(socket_enabled):
    """Run a fake Stream Deck plugin (HTTP + websocket) on 127.0.0.1:6153."""
    state = SimpleNamespace(
        icons={},
        clients=[],
        info=copy.deepcopy(INFO),
        feedback=[],
        timing=[],
        entities=[],
    )

    async def info(_request):
        return web.json_response(state.info)

    async def icon_post(request):
        state.icons[request.match_info["uuid"]] = await request.text()
        return web.Response(text="Icon changed")

    async def feedback_post(request):
        state.feedback.append((request.match_info["uuid"], await request.text()))
        return web.Response(text="Feedback shown")

    async def config_post(request):
        state.timing.append(await request.json())
        return web.json_response(state.timing[-1])

    async def entities_post(request):
        state.entities.append(await request.json())
        return web.Response(text="Entities received")

    async def websocket(request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        state.clients.append(ws)
        await ws.send_str(json.dumps({"event": "connected", "args": {}}))
        async for _ in ws:
            pass
        return ws

    app = web.Application()
    app.router.add_get("/sd/info", info)
    app.router.add_post("/sd/icon/{uuid}", icon_post)
    app.router.add_post("/sd/feedback/{uuid}", feedback_post)
    app.router.add_post("/sd/config", config_post)
    app.router.add_post("/sd/entities", entities_post)
    app.router.add_get("/", websocket)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", 6153).start()
    try:
        yield state
    finally:
        for ws in state.clients:
            await ws.close()
        await runner.cleanup()
