import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from bot.services.health_server import root_handler, health_handler

@pytest.mark.asyncio
async def test_health_server_endpoints():
    app = web.Application()
    app.router.add_get("/", root_handler)
    app.router.add_get("/health", health_handler)

    client = TestClient(TestServer(app))
    await client.start_server()

    try:
        # Test root endpoint
        resp = await client.get("/")
        assert resp.status == 200
        text = await resp.text()
        assert text == "Bot is running successfully."

        # Test /health endpoint
        resp = await client.get("/health")
        assert resp.status == 200
        data = await resp.json()
        assert data == {"status": "ok"}
    finally:
        await client.close()
