"""Local image resize/crop helpers for listing prep."""

from __future__ import annotations

import io
from pathlib import Path
from PIL import Image

from app.config import get_settings


def crop_vertical_3_4(image: Image.Image) -> Image.Image:
    """Center-crop to 3:4 aspect ratio."""

    w, h = image.size
    target_ratio = 3 / 4
    if w / h > target_ratio:
        new_w = int(h * target_ratio)
        left = (w - new_w) // 2
        return image.crop((left, 0, left + new_w, h))
    new_h = int(w / target_ratio)
    top = (h - new_h) // 2
    return image.crop((0, top, w, top + new_h))


def save_listing_image(
    source_path: Path,
    dest_path: Path,
    min_width: int = 1080,
    max_bytes: int = 5 * 1024 * 1024,
) -> Path:
    """Crop 3:4, enforce min width, JPEG compress under max size."""

    settings = get_settings()
    base = Path(settings.images_dir)
    dest_path = base / dest_path
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source_path) as img:
        img = img.convert("RGB")
        img = crop_vertical_3_4(img)
        if img.width < min_width:
            scale = min_width / img.width
            img = img.resize(
                (int(img.width * scale), int(img.height * scale)),
                Image.Resampling.LANCZOS,
            )
        quality = 90
        data = b""
        while quality > 40:
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=quality, optimize=True)
            data = buffer.getvalue()
            if len(data) <= max_bytes:
                dest_path.write_bytes(data)
                return dest_path
            quality -= 5
        dest_path.write_bytes(data)
        return dest_path
