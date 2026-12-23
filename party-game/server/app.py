"""Server FastAPI: pagine statiche, QR e WebSocket."""
import asyncio
import html
import io
import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

import segno
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles

import config
from server.room import Conn

WEB = Path(__file__).resolve().parent.parent / "web"
log = logging.getLogger("party")


class Hub:
    """Collega la stanza (sincrona) alle connessioni asincrone."""

    def __init__(self, room):
        self.room = room
        self.wakeups = {}

    def flush(self):
        for conn, event in self.wakeups.items():
            if conn.outbox:
                event.set()

    async def run(self):
        while True:
            try:
                self.room.tick()
            except Exception:       # un errore non deve fermare la serata
                log.exception("errore nel ciclo di gioco")
            self.flush()
            await asyncio.sleep(1 / config.TICK_HZ)


def page(name):
    """Una pagina HTML con il nome del gioco al suo posto."""
    text = (WEB / name).read_text(encoding="utf-8")
    return HTMLResponse(text.replace("{{GAME_NAME}}", html.escape(config.GAME_NAME)))


def create_app(room):
    hub = Hub(room)

    @asynccontextmanager
    async def lifespan(app):
        task = asyncio.create_task(hub.run())
        yield
        task.cancel()

    # niente /docs: caricherebbe file da internet
    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def no_cache(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-cache"
        return response

    @app.get("/")
    def phone():
        return page("phone.html")

    @app.get("/tv")
    def tv():
        return page("tv.html")

    @app.get("/qr.svg")
    def qr():
        out = io.BytesIO()
        segno.make(room.url, error="m").save(out, kind="svg", scale=10, border=2)
        return Response(out.getvalue(), media_type="image/svg+xml")

    @app.websocket("/ws")
    async def ws(socket: WebSocket):
        # Le pagine di altri siti non devono poter comandare il gioco.
        origin = socket.headers.get("origin")
        if origin and urlsplit(origin).netloc != socket.headers.get("host"):
            return await socket.close(code=1008)
        if len(room.conns) >= config.MAX_CONNECTIONS:
            return await socket.close(code=1013)
        await socket.accept()
        client = socket.client.host if socket.client else ""
        conn = Conn(local=client in ("127.0.0.1", "::1"))
        event = asyncio.Event()
        room.add_conn(conn)
        hub.wakeups[conn] = event

        async def writer():
            while True:
                await event.wait()
                event.clear()
                batch, conn.outbox = conn.outbox, []
                for text in batch:
                    await socket.send_text(text)

        task = asyncio.create_task(writer())
        try:
            while True:
                text = await socket.receive_text()
                if len(text) > config.MAX_MESSAGE_BYTES:
                    continue
                try:
                    msg = json.loads(text)
                except ValueError:
                    continue
                try:
                    room.receive(conn, msg)
                    room.publish()
                except Exception:
                    log.exception("messaggio non gestito")
                hub.flush()
        except (WebSocketDisconnect, RuntimeError, KeyError):
            pass
        finally:
            task.cancel()
            hub.wakeups.pop(conn, None)
            room.drop_conn(conn)

    app.mount("/static", StaticFiles(directory=WEB), name="static")
    return app
