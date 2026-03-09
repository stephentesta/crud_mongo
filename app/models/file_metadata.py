from datetime import datetime, timezone

from beanie import Document, PydanticObjectId
from pydantic import BaseModel, Field


class FileMetadataUpdate(BaseModel):
    description: str | None = None
    tags: list[str] | None = None


class FileMetadata(Document):
    filename: str
    content_type: str
    size_bytes: int
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    gridfs_id: PydanticObjectId  # reference → GridFS fs.files._id
    uploader: str | None = None
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "file_metadata"
