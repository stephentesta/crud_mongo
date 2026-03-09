from typing import AsyncGenerator

from beanie import PydanticObjectId
from fastapi import UploadFile
from gridfs import AsyncGridFSBucket

from app.models.file_metadata import FileMetadata, FileMetadataUpdate

# Chunk size used when streaming a file download (256 KB)
_CHUNK_SIZE = 256 * 1024


async def upload_file(
    bucket: AsyncGridFSBucket,
    file: UploadFile,
    description: str | None = None,
    tags: list[str] | None = None,
    uploader: str | None = None,
) -> FileMetadata:
    content = await file.read()

    # Phase 1: write bytes into GridFS
    gridfs_oid = await bucket.upload_from_stream(
        file.filename or "unnamed",
        content,
        metadata={"content_type": file.content_type},
    )

    # Phase 2: persist searchable metadata with a reference to the GridFS file
    metadata = FileMetadata(
        filename=file.filename or "unnamed",
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
        description=description,
        tags=tags or [],
        gridfs_id=PydanticObjectId(gridfs_oid),
        uploader=uploader,
    )
    await metadata.insert()
    return metadata


async def get_file_metadata(metadata_id: PydanticObjectId) -> FileMetadata | None:
    return await FileMetadata.get(metadata_id)


async def list_file_metadata(
    tags: list[str] | None = None,
    content_type: str | None = None,
) -> list[FileMetadata]:
    query = FileMetadata.find()
    if content_type:
        query = query.find(FileMetadata.content_type == content_type)
    if tags:
        query = query.find({"tags": {"$in": tags}})
    return await query.to_list()


async def stream_file(
    bucket: AsyncGridFSBucket,
    metadata: FileMetadata,
) -> AsyncGenerator[bytes, None]:
    grid_out = await bucket.open_download_stream(metadata.gridfs_id)
    while chunk := await grid_out.readchunk():
        yield chunk


async def update_file_metadata(
    metadata: FileMetadata, data: FileMetadataUpdate
) -> FileMetadata:
    updates = data.model_dump(exclude_unset=True)
    if updates:
        for field, value in updates.items():
            setattr(metadata, field, value)
        await metadata.save()
    return metadata


async def delete_file(bucket: AsyncGridFSBucket, metadata: FileMetadata) -> None:
    # Delete GridFS file first; if it fails the metadata record is still intact
    await bucket.delete(metadata.gridfs_id)
    await metadata.delete()
