from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from gridfs import AsyncGridFSBucket

from app.crud.files import (
    delete_file,
    get_file_metadata,
    list_file_metadata,
    stream_file,
    update_file_metadata,
    upload_file,
)
from app.database import get_gridfs_bucket
from app.models.file_metadata import FileMetadata, FileMetadataUpdate

router = APIRouter(prefix="/files", tags=["files"])


def _bucket() -> AsyncGridFSBucket:
    return get_gridfs_bucket()


async def _get_or_404(metadata_id: PydanticObjectId) -> FileMetadata:
    metadata = await get_file_metadata(metadata_id)
    if metadata is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return metadata


@router.post("/", response_model=FileMetadata, response_model_by_alias=False, status_code=status.HTTP_201_CREATED)
async def upload(
    file: UploadFile,
    description: str | None = Form(None),
    tags: list[str] = Form(default=[]),
    uploader: str | None = Form(None),
    bucket: AsyncGridFSBucket = Depends(_bucket),
) -> FileMetadata:
    return await upload_file(bucket, file, description=description, tags=tags, uploader=uploader)


@router.get("/", response_model=list[FileMetadata], response_model_by_alias=False)
async def list_all(
    content_type: str | None = None,
    tags: list[str] | None = None,
) -> list[FileMetadata]:
    return await list_file_metadata(tags=tags, content_type=content_type)


@router.get("/{metadata_id}", response_model=FileMetadata, response_model_by_alias=False)
async def get_one(metadata_id: PydanticObjectId) -> FileMetadata:
    return await _get_or_404(metadata_id)


@router.get("/{metadata_id}/download")
async def download(
    metadata_id: PydanticObjectId,
    bucket: AsyncGridFSBucket = Depends(_bucket),
) -> StreamingResponse:
    metadata = await _get_or_404(metadata_id)
    return StreamingResponse(
        stream_file(bucket, metadata),
        media_type=metadata.content_type,
        headers={"Content-Disposition": f'attachment; filename="{metadata.filename}"'},
    )


@router.patch("/{metadata_id}", response_model=FileMetadata, response_model_by_alias=False)
async def update_metadata(metadata_id: PydanticObjectId, data: FileMetadataUpdate) -> FileMetadata:
    metadata = await _get_or_404(metadata_id)
    return await update_file_metadata(metadata, data)


@router.delete("/{metadata_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(
    metadata_id: PydanticObjectId,
    bucket: AsyncGridFSBucket = Depends(_bucket),
) -> None:
    metadata = await _get_or_404(metadata_id)
    await delete_file(bucket, metadata)
