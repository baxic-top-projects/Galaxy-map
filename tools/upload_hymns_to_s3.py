"""Upload EfolsMiradinsPact polity hymns into S3 (galaxyhymns)."""

from __future__ import annotations

import mimetypes
import sys
from pathlib import Path

import boto3
from botocore.client import Config

try:
    from dotenv import dotenv_values
except ImportError:  # pragma: no cover

    def dotenv_values(path):  # type: ignore[misc]
        values = {}
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
        return values


ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / "server" / "services" / "hymn-service" / ".env"
DEFAULT_SOURCE = Path(r"d:\GitHub\EfolsMiradinsPact\assets\music")
AUDIO_SUFFIXES = {".wav", ".mp3", ".ogg", ".m4a", ".flac"}


def main() -> int:
    env = dotenv_values(ENV_PATH)
    bucket = env.get("HYMN_S3_BUCKET") or "galaxyhymns"
    region = env.get("HYMN_S3_REGION") or "ru-central1"
    endpoint = env.get("HYMN_S3_ENDPOINT_URL") or None
    access_key = env.get("HYMN_S3_ACCESS_KEY_ID") or ""
    secret_key = env.get("HYMN_S3_SECRET_ACCESS_KEY") or ""
    prefix = (env.get("HYMN_S3_PREFIX") or "music/").strip("/")
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SOURCE

    if not access_key or not secret_key:
        print("Missing HYMN_S3_ACCESS_KEY_ID / HYMN_S3_SECRET_ACCESS_KEY", file=sys.stderr)
        return 1
    if not source.is_dir():
        print(f"Source directory missing: {source}", file=sys.stderr)
        return 1

    client = boto3.client(
        "s3",
        region_name=region,
        endpoint_url=endpoint or None,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(signature_version="s3v4"),
    )

    files = sorted(
        path
        for path in source.iterdir()
        if path.is_file()
        and path.suffix.lower() in AUDIO_SUFFIXES
        and "_hymn" in path.stem.lower()
    )
    count = 0
    for path in files:
        key = f"{prefix}/{path.name}"
        content_type = mimetypes.guess_type(path.name)[0] or "audio/wav"
        extra = {"ContentType": content_type}
        try:
            client.upload_file(str(path), bucket, key, ExtraArgs={**extra, "ACL": "public-read"})
        except Exception:
            client.upload_file(str(path), bucket, key, ExtraArgs=extra)
        count += 1
        if count == 1 or count % 25 == 0 or count == len(files):
            size_kb = path.stat().st_size / 1024
            print(f"[{count}/{len(files)}] s3://{bucket}/{key} ({size_kb:.1f} KB)", flush=True)

    print(f"Done. Uploaded {count} hymns from {source}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
