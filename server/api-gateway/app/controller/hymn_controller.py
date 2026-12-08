from __future__ import annotations

from fastapi import APIRouter, Response

from app.service.hymn_client_service import hymn_client

router = APIRouter()


@router.get("/api/v1/hymns/manifest")
async def hymns_manifest(force: bool = False):
    suffix = "?force=true" if force else ""
    response = await hymn_client.request("GET", f"/internal/v1/hymns/manifest{suffix}")
    return Response(
        content=response.content,
        status_code=response.status_code,
        media_type="application/json",
    )


@router.get("/api/v1/hymns/{stem}")
async def hymns_resolve(stem: str):
    response = await hymn_client.request("GET", f"/internal/v1/hymns/{stem}")
    return Response(
        content=response.content,
        status_code=response.status_code,
        media_type="application/json",
    )
