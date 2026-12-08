from __future__ import annotations

from pydantic import BaseModel, Field


class HymnItemDto(BaseModel):
    stem: str
    objectKey: str
    url: str
    kind: str = "hymn"


class HymnManifestDto(BaseModel):
    bucket: str
    prefix: str
    publicBaseUrl: str
    presigned: bool
    hymns: list[HymnItemDto] = Field(default_factory=list)


class HymnResolveDto(BaseModel):
    stem: str
    objectKey: str
    url: str
    kind: str = "hymn"
    found: bool = True
