from __future__ import annotations

from fastapi import APIRouter, Response

from app.service.flag_client_service import flag_client

router = APIRouter()


@router.get("/api/v1/flags/manifest")
async def flags_manifest(force: bool = False):
    suffix = "?force=true" if force else ""
    response = await flag_client.request("GET", f"/internal/v1/flags/manifest{suffix}")
    return Response(
        content=response.content,
        status_code=response.status_code,
        media_type="application/json",
    )


@router.get("/api/v1/flags/{stem}")
async def flags_resolve(stem: str):
    response = await flag_client.request("GET", f"/internal/v1/flags/{stem}")
    return Response(
        content=response.content,
        status_code=response.status_code,
        media_type="application/json",
    )
