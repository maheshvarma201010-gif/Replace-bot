import os
import logging
from aiohttp import web

logger = logging.getLogger("bot.health_server")

async def root_handler(request: web.Request) -> web.Response:
    """Root endpoint for basic browser check."""
    return web.Response(text="Bot is running successfully.", content_type="text/plain")

async def health_handler(request: web.Request) -> web.Response:
    """Health check endpoint for Render service verification."""
    return web.json_response({"status": "ok"})

async def start_health_server(host: str = "0.0.0.0", port: int = 10000) -> web.AppRunner:
    """
    Start non-blocking lightweight aiohttp server.
    Binds to 0.0.0.0:PORT to fulfill Render Web Service health check requirement.
    """
    app = web.Application()
    app.router.add_get("/", root_handler)
    app.router.add_get("/health", health_handler)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host, port)
    await site.start()

    logger.info(f"Health check web server running on http://{host}:{port}")
    return runner
