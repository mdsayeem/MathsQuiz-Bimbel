from pydantic import BaseModel


class ImageUploadResponse(BaseModel):
    image_url: str
    public_id: str
    width: int
    height: int
    format: str
    bytes: int