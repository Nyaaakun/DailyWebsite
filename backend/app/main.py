import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.alerts.router import router as alerts_router
from app.auth.admin import router as admin_router
from app.auth.router import router as auth_router
from app.feedback.router import router as feedback_router
from app.takedown.router import router as takedown_router
from app.blocklist.router import router as blocklist_router
from app.config import settings
from app.db import init_db
from app.ingest.router import router as ingest_router
from app.maintenance.gate import maintenance_gate
from app.maintenance.router import router as maintenance_router
from app import monitor
from app.modules.acg.router import router as acg_router
from app.modules.anime.router import router as anime_router
from app.modules.digest.router import router as digest_router
from app.modules.news.router import router as news_router
from app.notify.router import router as notify_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Daily Website", lifespan=lifespan)
app.middleware("http")(maintenance_gate)
monitor.install(app)  # after the gate, so flood counting runs first

for r in (auth_router, admin_router, alerts_router, maintenance_router, news_router, anime_router, acg_router, digest_router, ingest_router, notify_router, feedback_router, takedown_router, blocklist_router):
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
