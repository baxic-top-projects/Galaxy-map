from __future__ import annotations

from fastapi import FastAPI

from app.controller.health_controller import router as health_router
from app.controller.hymn_controller import router as hymn_router

app = FastAPI(title="Galaxy Hymn Service", version="1.0.0")
app.include_router(health_router)
app.include_router(hymn_router)
