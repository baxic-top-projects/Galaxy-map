from __future__ import annotations

from fastapi import FastAPI

from app.controller.flag_controller import router as flag_router
from app.controller.health_controller import router as health_router

app = FastAPI(title="Galaxy Flag Service", version="1.0.0")
app.include_router(health_router)
app.include_router(flag_router)
