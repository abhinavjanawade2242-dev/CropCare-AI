from io import BytesIO

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

MIN_IMAGE_DIM = 32
MAX_IMAGE_DIM = 4096
Image.MAX_IMAGE_PIXELS = 25_000_000


def validate_image(image_bytes: bytes) -> Image.Image:
    try:
        image = Image.open(BytesIO(image_bytes))
        image.verify()

        image = Image.open(BytesIO(image_bytes))
        image = ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid readable image or exceeds pixel limits.",
        )

    if image.width < MIN_IMAGE_DIM or image.height < MIN_IMAGE_DIM:
        raise HTTPException(
            status_code=400,
            detail=f"Image resolution is too small ({image.width}x{image.height}). Minimum {MIN_IMAGE_DIM}x{MIN_IMAGE_DIM} px required."
        )

    if image.width > MAX_IMAGE_DIM or image.height > MAX_IMAGE_DIM:
        raise HTTPException(
            status_code=400,
            detail=f"Image resolution ({image.width}x{image.height}) exceeds maximum {MAX_IMAGE_DIM}x{MAX_IMAGE_DIM} px.",
        )

    return image