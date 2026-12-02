from fastapi import (
    APIRouter,
    File,
    UploadFile,
)

from app.api.dependencies import (
    CurrentAdmin,
)
from app.schemas.media import (
    ImageUploadResponse,
)
from app.services.media_service import (
    upload_question_image,
)


router = APIRouter(
    prefix="/api/admin/media",
    tags=["Admin Media"],
)


@router.post(
    "/question-image",
    response_model=(
        ImageUploadResponse
    ),
)
async def upload_admin_question_image(
    current_admin: CurrentAdmin,
    image: UploadFile = File(...),
) -> ImageUploadResponse:
    result = (
        await upload_question_image(
            image=image,
        )
    )

    return ImageUploadResponse(
        **result,
    )