from typing import Any
from urllib.parse import (
    unquote,
    urlparse,
)

import cloudinary
import cloudinary.uploader
from fastapi import (
    HTTPException,
    UploadFile,
    status,
)

from app.core.config import settings


ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}

MAX_IMAGE_SIZE_BYTES = (
    5 * 1024 * 1024
)


def configure_cloudinary() -> None:
    cloudinary_url = (
        settings.cloudinary_url
    )

    if not cloudinary_url:
        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
            detail=(
                "Penyimpanan gambar "
                "belum dikonfigurasi."
            ),
        )

    parsed_url = urlparse(
        cloudinary_url
    )

    if (
        parsed_url.scheme
        != "cloudinary"
    ):
        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
            detail=(
                "Format CLOUDINARY_URL "
                "tidak valid."
            ),
        )

    api_key = (
        unquote(parsed_url.username)
        if parsed_url.username
        else None
    )

    api_secret = (
        unquote(parsed_url.password)
        if parsed_url.password
        else None
    )

    cloud_name = (
        parsed_url.hostname
    )

    if not all(
        [
            api_key,
            api_secret,
            cloud_name,
        ]
    ):
        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
            detail=(
                "Kredensial Cloudinary "
                "tidak lengkap."
            ),
        )

    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True,
    )


async def upload_question_image(
    image: UploadFile,
) -> dict[str, Any]:
    if (
        image.content_type
        not in ALLOWED_IMAGE_TYPES
    ):
        raise HTTPException(
            status_code=(
                status.HTTP_422_UNPROCESSABLE_ENTITY
            ),
            detail=(
                "Format gambar harus JPG, "
                "PNG, atau WebP."
            ),
        )

    image_bytes = await image.read()

    if not image_bytes:
        raise HTTPException(
            status_code=(
                status.HTTP_422_UNPROCESSABLE_ENTITY
            ),
            detail=(
                "File gambar kosong."
            ),
        )

    if (
        len(image_bytes)
        > MAX_IMAGE_SIZE_BYTES
    ):
        raise HTTPException(
            status_code=(
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
            ),
            detail=(
                "Ukuran gambar maksimal "
                "adalah 5 MB."
            ),
        )

    configure_cloudinary()

    try:
        upload_result = (
            cloudinary.uploader.upload(
                image_bytes,
                folder=(
                    "mathquest/questions"
                ),
                resource_type="image",
                unique_filename=True,
                overwrite=False,
                use_filename=False,
                transformation=[
                    {
                        "width": 1600,
                        "height": 1600,
                        "crop": "limit",
                        "quality": "auto",
                        "fetch_format": (
                            "auto"
                        ),
                    }
                ],
            )
        )
    except Exception as exception:
        raise HTTPException(
            status_code=(
                status.HTTP_502_BAD_GATEWAY
            ),
            detail=(
                "Gambar tidak dapat "
                "diunggah. Silakan "
                "coba lagi."
            ),
        ) from exception
    finally:
        await image.close()

    secure_url = (
        upload_result.get(
            "secure_url"
        )
    )

    if not secure_url:
        raise HTTPException(
            status_code=(
                status.HTTP_502_BAD_GATEWAY
            ),
            detail=(
                "Cloudinary tidak "
                "mengembalikan URL gambar."
            ),
        )

    return {
        "image_url": secure_url,
        "public_id": (
            upload_result[
                "public_id"
            ]
        ),
        "width": (
            upload_result.get(
                "width",
                0,
            )
        ),
        "height": (
            upload_result.get(
                "height",
                0,
            )
        ),
        "format": (
            upload_result.get(
                "format",
                "",
            )
        ),
        "bytes": (
            upload_result.get(
                "bytes",
                len(image_bytes),
            )
        ),
    }