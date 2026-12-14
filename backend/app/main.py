import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.auth.admin import router as admin_router
from app.auth.router import router as auth_router
from app.config import settings
from app.db import init_db
from app.ingest.router import router as ingest_router
from app.ingest.service import start_inbox_watcher
from app.modules.anime.router import router as anime_router
from app.modules.digest.router import router as digest_router
from app.modules.news.router import router as news_router
from app.notify.router import router as notify_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    stop = threading.Event()
    if settings.inbox_enabled:
        start_inbox_watcher(stop)
    yield
    stop.set()


app = FastAPI(title="Daily Website", lifespan=lifespan)

for r in (auth_router, admin_router, news_router, anime_router, digest_router, ingest_router, notify_router):
    app.include_router(r)


dist = settings.frontend_dist
if (dist / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404)
        file = (dist / path).resolve()
        if path and file.is_file() and file.is_relative_to(dist.resolve()):
            return FileResponse(file)
        return FileResponse(dist / "index.html")
