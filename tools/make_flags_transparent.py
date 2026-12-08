"""Remove white paper backgrounds from coat-of-arms PNGs and re-upload to S3.

Only near-white pixels connected to the image edge become transparent, so white
charges inside the heraldry stay intact. Softens the fringe for anti-aliased edges.
"""

from __future__ import annotations

import io
import sys
import tempfile
from pathlib import Path

import boto3
import cv2
import numpy as np
from botocore.client import Config
from PIL import Image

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
ENV_PATH = ROOT / "server" / "services" / "flag-service" / ".env"
DEFAULT_SOURCE = Path(r"d:\GitHub\EfolsMiradinsPact\assets\state_symbols")


def remove_white_background(
    image: Image.Image,
    *,
    hard_threshold: int = 242,
    soft_threshold: int = 228,
) -> Image.Image:
    """Make edge-connected near-white pixels transparent."""
    rgba = np.array(image.convert("RGBA"))
    rgb = rgba[:, :, :3]
    alpha = rgba[:, :, 3].astype(np.float32)

    luminance = (
        0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    ).astype(np.float32)
    max_channel = rgb.max(axis=2)
    min_channel = rgb.min(axis=2)
    near_white = (
        (luminance >= hard_threshold)
        & (max_channel >= hard_threshold)
        & ((max_channel - min_channel) <= 18)
    ).astype(np.uint8)

    height, width = near_white.shape
    # cv2.floodFill mask is 2px larger than the image on each side.
    mask = np.zeros((height + 2, width + 2), dtype=np.uint8)
    seeds = (
        [(0, x) for x in range(0, width, 8)]
        + [(height - 1, x) for x in range(0, width, 8)]
        + [(y, 0) for y in range(0, height, 8)]
        + [(y, width - 1) for y in range(0, height, 8)]
    )
    flood_img = near_white.copy()
    for y, x in seeds:
        if near_white[y, x] == 0:
            continue
        if mask[y + 1, x + 1] != 0:
            continue
        cv2.floodFill(
            flood_img,
            mask,
            seedPoint=(x, y),
            newVal=1,
            loDiff=0,
            upDiff=0,
            flags=4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY,
        )

    background = mask[1:-1, 1:-1] > 0

    soft = (
        (luminance >= soft_threshold)
        & ((max_channel - min_channel) <= 28)
        & (~background)
    )
    neighbor = np.zeros_like(background)
    neighbor[1:, :] |= background[:-1, :]
    neighbor[:-1, :] |= background[1:, :]
    neighbor[:, 1:] |= background[:, :-1]
    neighbor[:, :-1] |= background[:, 1:]
    fringe = soft & neighbor

    alpha[background] = 0.0
    if fringe.any():
        fade = np.clip((255.0 - luminance[fringe]) / max(255.0 - soft_threshold, 1.0), 0.0, 1.0)
        alpha[fringe] = np.minimum(alpha[fringe], fade * 255.0)

    rgba[:, :, 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


def encode_png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    args = [arg for arg in sys.argv[1:] if arg != "--dry-run"]
    source = Path(args[0]) if args else DEFAULT_SOURCE

    env = dotenv_values(ENV_PATH)
    bucket = env.get("FLAG_S3_BUCKET") or "galaxyflags"
    region = env.get("FLAG_S3_REGION") or "ru-central1"
    endpoint = env.get("FLAG_S3_ENDPOINT_URL") or None
    access_key = env.get("FLAG_S3_ACCESS_KEY_ID") or ""
    secret_key = env.get("FLAG_S3_SECRET_ACCESS_KEY") or ""
    prefix = (env.get("FLAG_S3_PREFIX") or "state_symbols/").strip("/")

    if not source.is_dir():
        print(f"Source directory missing: {source}", file=sys.stderr)
        return 1

    files = sorted(
        path
        for path in source.iterdir()
        if path.is_file() and path.suffix.lower() == ".png"
    )
    if not files:
        print(f"No PNG flags in {source}", file=sys.stderr)
        return 1

    client = None
    if not dry_run:
        if not access_key or not secret_key:
            print("Missing FLAG_S3_ACCESS_KEY_ID / FLAG_S3_SECRET_ACCESS_KEY", file=sys.stderr)
            return 1
        client = boto3.client(
            "s3",
            region_name=region,
            endpoint_url=endpoint or None,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=Config(signature_version="s3v4"),
        )

    sample_out = Path(tempfile.gettempdir()) / "miradin_empire_coat_of_arms_transparent.png"
    count = 0
    for path in files:
        transparent = remove_white_background(Image.open(path))
        payload = encode_png(transparent)
        key = f"{prefix}/{path.name}"

        if path.name == "miradin_empire_coat_of_arms.png":
            sample_out.write_bytes(payload)
            print(f"Sample written: {sample_out}", flush=True)

        if dry_run:
            count += 1
            if count <= 3 or path.name.startswith("miradin"):
                print(f"[dry-run {count}] {path.name} ({len(payload) / 1024:.1f} KB)", flush=True)
            continue

        assert client is not None
        extra = {"ContentType": "image/png", "CacheControl": "public, max-age=60"}
        try:
            client.put_object(
                Bucket=bucket,
                Key=key,
                Body=payload,
                ACL="public-read",
                **extra,
            )
        except Exception:
            client.put_object(Bucket=bucket, Key=key, Body=payload, **extra)
        count += 1
        if count == 1 or count % 25 == 0 or count == len(files):
            print(f"[{count}/{len(files)}] s3://{bucket}/{key} ({len(payload) / 1024:.1f} KB)", flush=True)

    mode = "Dry-run processed" if dry_run else "Uploaded"
    print(f"Done. {mode} {count} transparent flags from {source}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
