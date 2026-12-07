from __future__ import annotations

from pydantic import BaseModel, Field


class FlagItemDto(BaseModel):
    stem: str
    objectKey: str
    url: str
    kind: str = "coat_of_arms"


class FlagManifestDto(BaseModel):
    bucket: str
    prefix: str
    publicBaseUrl: str
    presigned: bool
    flags: list[FlagItemDto] = Field(default_factory=list)


class FlagResolveDto(BaseModel):
    stem: str
    objectKey: str
    url: str
    kind: str = "coat_of_arms"
    found: bool = True
