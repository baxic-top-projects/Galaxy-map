from __future__ import annotations

from fastapi import Body, FastAPI
from fastapi.testclient import TestClient
import pytest

from app import main as gateway
from app.security import require_admin
from app.service import (
    asset_client_service,
    catalog_client_service,
    flag_client_service,
    hymn_client_service,
    storm_client_service,
)


@pytest.fixture()
def storm_backend():
    backend = FastAPI()

    @backend.get("/health")
    def health():
        return {"status": "ok", "service": "storm-service", "tick": 3, "stormCount": 1}

    @backend.get("/internal/v1/storms")
    def storms():
        return {
            "tick": 3,
            "generatedAt": "2026-09-28T00:00:00+00:00",
            "storms": [],
            "systems": [
                {
                    "systemId": "A:One",
                    "intensity": 0.8,
                    "stage": "active",
                    "type": "electric",
                    "stormId": "storm-1",
                    "color": "#6ec8ff",
                }
            ],
        }

    @backend.get("/internal/v1/storms/systems/{system_id:path}")
    def system_storm(system_id: str):
        return {
            "systemId": system_id,
            "active": True,
            "storm": {
                "systemId": system_id,
                "intensity": 0.8,
                "stage": "active",
                "type": "electric",
                "stormId": "storm-1",
                "color": "#6ec8ff",
            },
        }

    return backend


@pytest.fixture()
def asset_backend():
    backend = FastAPI()

    @backend.get("/health")
    def health():
        return {
            "status": "ok",
            "service": "asset-service",
            "bucket": "galaxy-map-assets",
            "configured": True,
            "bucketReachable": True,
        }

    @backend.get("/internal/v1/assets/manifest")
    def manifest():
        return {
            "bucket": "galaxy-map-assets",
            "prefix": "models/",
            "publicBaseUrl": "https://cdn.example/galaxy-map-assets",
            "presigned": False,
            "stars": [
                {
                    "kind": "stars",
                    "key": "class_g",
                    "objectKey": "models/stars/star_type_class_g.glb",
                    "url": "https://cdn.example/galaxy-map-assets/models/stars/star_type_class_g.glb",
                    "previewUrl": None,
                }
            ],
            "planets": [],
            "features": [],
        }

    return backend


@pytest.fixture()
def flag_backend():
    backend = FastAPI()

    @backend.get("/health")
    def health():
        return {
            "status": "ok",
            "service": "flag-service",
            "bucket": "galaxyflags",
            "configured": True,
            "bucketReachable": True,
        }

    @backend.get("/internal/v1/flags/manifest")
    def manifest():
        return {
            "bucket": "galaxyflags",
            "prefix": "state_symbols/",
            "publicBaseUrl": "https://cdn.example/galaxyflags",
            "presigned": False,
            "flags": [
                {
                    "stem": "Miradin_Empire",
                    "objectKey": "state_symbols/miradin_empire_coat_of_arms.png",
                    "url": "https://cdn.example/galaxyflags/state_symbols/miradin_empire_coat_of_arms.png",
                    "kind": "coat_of_arms",
                }
            ],
        }

    @backend.get("/internal/v1/flags/{stem}")
    def resolve(stem: str):
        return {
            "stem": "Miradin_Empire",
            "objectKey": "state_symbols/miradin_empire_coat_of_arms.png",
            "url": "https://cdn.example/galaxyflags/state_symbols/miradin_empire_coat_of_arms.png",
            "kind": "coat_of_arms",
            "found": True,
        }

    return backend


@pytest.fixture()
def hymn_backend():
    backend = FastAPI()

    @backend.get("/health")
    def health():
        return {
            "status": "ok",
            "service": "hymn-service",
            "bucket": "galaxyhymns",
            "configured": True,
            "bucketReachable": True,
        }

    @backend.get("/internal/v1/hymns/manifest")
    def manifest():
        return {
            "bucket": "galaxyhymns",
            "prefix": "music/",
            "publicBaseUrl": "https://cdn.example/galaxyhymns",
            "presigned": False,
            "hymns": [
                {
                    "stem": "Miradin_Empire",
                    "objectKey": "music/miradin_empire_hymn.wav",
                    "url": "https://cdn.example/galaxyhymns/music/miradin_empire_hymn.wav",
                    "kind": "hymn",
                }
            ],
        }

    @backend.get("/internal/v1/hymns/{stem}")
    def resolve(stem: str):
        return {
            "stem": "Miradin_Empire",
            "objectKey": "music/miradin_empire_hymn.wav",
            "url": "https://cdn.example/galaxyhymns/music/miradin_empire_hymn.wav",
            "kind": "hymn",
            "found": True,
        }

    return backend


@pytest.fixture()
def catalog_backend():
    backend = FastAPI()

    @backend.get("/health")
    def health():
        return {"status": "ok", "service": "catalog-service", "hasSystems": True}

    @backend.get("/internal/v1/galaxy")
    def galaxy():
        return {
            "meta": {"source": "EfolsMiradinsPact"},
            "polities": [],
            "systems": [
                {
                    "id": "Miradin_Empire:MiradinSirius",
                    "token": "MiradinSirius",
                    "shard": "systems/Miradin_Empire__MiradinSirius.json",
                }
            ],
            "edgesCanon": [],
            "edgesDisplay": [{"a": "Miradin_Empire:MiradinSirius", "b": "A:Two"}],
            "search": [{"id": "Miradin_Empire:MiradinSirius", "kind": "system"}],
        }

    @backend.get("/internal/v1/galaxy/map")
    def galaxy_map():
        return {
            "meta": {"source": "EfolsMiradinsPact"},
            "polities": [{"stem": "Miradin_Empire", "nameEn": "Miradin Empire"}],
            "systems": [
                {
                    "id": "Miradin_Empire:MiradinSirius",
                    "token": "MiradinSirius",
                    "stem": "Miradin_Empire",
                    "capital": True,
                    "shard": "systems/Miradin_Empire__MiradinSirius.json",
                }
            ],
            "tileGrid": {"size": 16, "mapLim": 1.06},
        }

    @backend.get("/internal/v1/galaxy/systems")
    def galaxy_systems(tx: int = 0, ty: int = 0):
        return {
            "tx": tx,
            "ty": ty,
            "systems": [
                {
                    "id": "Miradin_Empire:MiradinSirius",
                    "token": "MiradinSirius",
                    "stem": "Miradin_Empire",
                    "capital": True,
                }
            ]
            if tx == 8 and ty == 8
            else [],
        }

    @backend.get("/internal/v1/galaxy/edges")
    def galaxy_edges():
        return {
            "edgesCanon": [],
            "edgesDisplay": [{"a": "Miradin_Empire:MiradinSirius", "b": "A:Two"}],
        }

    @backend.get("/internal/v1/galaxy/search")
    def galaxy_search():
        return {"search": [{"id": "Miradin_Empire:MiradinSirius", "kind": "system"}]}

    @backend.patch("/internal/v1/systems/{system_id:path}/owner")
    def system_owner(system_id: str, stem: str = Body(..., embed=True)):
        return {
            "id": system_id,
            "stem": stem,
            "canonicalStem": "Miradin_Empire",
            "token": "MiradinSirius",
        }

    @backend.get("/internal/v1/systems/{system_id:path}")
    def system(system_id: str):
        return {"id": system_id, "token": "MiradinSirius", "worlds": []}

    return backend


def _backend_request(app: FastAPI, method: str, path: str, *, json=None):
    with TestClient(app) as client:
        return client.request(method, path, json=json)


def _patch_clients(
    monkeypatch, *, storm_backend, asset_backend, flag_backend, hymn_backend, catalog_backend
):
    async def storm_request(method: str, path: str, **_kwargs):
        return _backend_request(storm_backend, method, path)

    async def asset_request(method: str, path: str, **_kwargs):
        return _backend_request(asset_backend, method, path)

    async def flag_request(method: str, path: str, **_kwargs):
        return _backend_request(flag_backend, method, path)

    async def hymn_request(method: str, path: str, **_kwargs):
        return _backend_request(hymn_backend, method, path)

    async def catalog_request(method: str, path: str, **kwargs):
        return _backend_request(catalog_backend, method, path, json=kwargs.get("json"))

    monkeypatch.setattr(storm_client_service.storm_client, "request", storm_request)
    monkeypatch.setattr(asset_client_service.asset_client, "request", asset_request)
    monkeypatch.setattr(flag_client_service.flag_client, "request", flag_request)
    monkeypatch.setattr(hymn_client_service.hymn_client, "request", hymn_request)
    monkeypatch.setattr(catalog_client_service.catalog_client, "request", catalog_request)
    monkeypatch.setattr("app.controller.storm_controller.storm_client", storm_client_service.storm_client)
    monkeypatch.setattr("app.controller.asset_controller.asset_client", asset_client_service.asset_client)
    monkeypatch.setattr("app.controller.flag_controller.flag_client", flag_client_service.flag_client)
    monkeypatch.setattr("app.controller.hymn_controller.hymn_client", hymn_client_service.hymn_client)
    monkeypatch.setattr("app.controller.catalog_controller.catalog_client", catalog_client_service.catalog_client)
    monkeypatch.setattr("app.controller.health_controller.storm_client", storm_client_service.storm_client)
    monkeypatch.setattr("app.controller.health_controller.asset_client", asset_client_service.asset_client)
    monkeypatch.setattr("app.controller.health_controller.flag_client", flag_client_service.flag_client)
    monkeypatch.setattr("app.controller.health_controller.hymn_client", hymn_client_service.hymn_client)
    monkeypatch.setattr("app.controller.health_controller.catalog_client", catalog_client_service.catalog_client)


def test_gateway_proxies_storm_asset_and_catalog(
    monkeypatch, storm_backend, asset_backend, flag_backend, hymn_backend, catalog_backend
):
    _patch_clients(
        monkeypatch,
        storm_backend=storm_backend,
        asset_backend=asset_backend,
        flag_backend=flag_backend,
        hymn_backend=hymn_backend,
        catalog_backend=catalog_backend,
    )

    client = TestClient(gateway.app)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["stormService"]["body"]["service"] == "storm-service"
    assert health.json()["assetService"]["body"]["service"] == "asset-service"
    assert health.json()["flagService"]["body"]["service"] == "flag-service"
    assert health.json()["hymnService"]["body"]["service"] == "hymn-service"
    assert health.json()["catalogService"]["body"]["service"] == "catalog-service"

    storms = client.get("/api/v1/storms")
    assert storms.status_code == 200
    assert storms.json()["systems"][0]["systemId"] == "A:One"

    one = client.get("/api/v1/storms/systems/A:One")
    assert one.status_code == 200
    assert one.json()["active"] is True

    manifest = client.get("/api/v1/assets/manifest")
    assert manifest.status_code == 200
    assert manifest.json()["stars"][0]["key"] == "class_g"

    flags = client.get("/api/v1/flags/manifest")
    assert flags.status_code == 200
    assert flags.json()["flags"][0]["stem"] == "Miradin_Empire"

    one_flag = client.get("/api/v1/flags/Miradin_Empire")
    assert one_flag.status_code == 200
    assert one_flag.json()["found"] is True

    hymns = client.get("/api/v1/hymns/manifest")
    assert hymns.status_code == 200
    assert hymns.json()["hymns"][0]["stem"] == "Miradin_Empire"

    one_hymn = client.get("/api/v1/hymns/Miradin_Empire")
    assert one_hymn.status_code == 200
    assert one_hymn.json()["found"] is True

    galaxy = client.get("/api/v1/galaxy")
    assert galaxy.status_code == 200
    assert galaxy.json()["systems"][0]["id"] == "Miradin_Empire:MiradinSirius"

    galaxy_map = client.get("/api/v1/galaxy/map")
    assert galaxy_map.status_code == 200
    assert galaxy_map.json()["systems"][0]["id"] == "Miradin_Empire:MiradinSirius"
    assert galaxy_map.json()["tileGrid"]["size"] == 16
    assert "edgesDisplay" not in galaxy_map.json()

    galaxy_systems = client.get("/api/v1/galaxy/systems", params={"tx": 8, "ty": 8})
    assert galaxy_systems.status_code == 200
    assert galaxy_systems.json()["tx"] == 8
    assert galaxy_systems.json()["systems"][0]["token"] == "MiradinSirius"

    galaxy_edges = client.get("/api/v1/galaxy/edges")
    assert galaxy_edges.status_code == 200
    assert galaxy_edges.json()["edgesDisplay"][0]["a"] == "Miradin_Empire:MiradinSirius"

    galaxy_search = client.get("/api/v1/galaxy/search")
    assert galaxy_search.status_code == 200
    assert galaxy_search.json()["search"][0]["kind"] == "system"

    system = client.get("/api/v1/systems/Miradin_Empire:MiradinSirius")
    assert system.status_code == 200
    assert system.json()["token"] == "MiradinSirius"

    owner = client.patch(
        "/api/v1/systems/Miradin_Empire:MiradinSirius/owner",
        json={"stem": "Efol_Raih"},
    )
    assert owner.status_code == 401

    gateway.app.dependency_overrides[require_admin] = lambda: {
        "sub": "admin-1",
        "role": "ADMIN",
    }
    owner = client.patch(
        "/api/v1/systems/Miradin_Empire:MiradinSirius/owner",
        json={"stem": "Efol_Raih"},
        headers={"Authorization": "Bearer test-admin"},
    )
    assert owner.status_code == 200, owner.text
    assert owner.json()["stem"] == "Efol_Raih"
    assert owner.json()["canonicalStem"] == "Miradin_Empire"
    gateway.app.dependency_overrides.clear()
