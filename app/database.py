from gridfs import AsyncGridFSBucket
from beanie import init_beanie
from pymongo import AsyncMongoClient

from app.config import settings

_client: AsyncMongoClient | None = None
_gridfs_bucket: AsyncGridFSBucket | None = None


async def init_db() -> None:
    global _client, _gridfs_bucket

    # Local imports prevent circular import between database.py and models
    from app.models.file_metadata import FileMetadata
    from app.models.item import Item
    from app.models.workflow import Workflow
    from app.models.workflow_file import WorkflowFile

    _client = AsyncMongoClient(settings.mongodb_url)
    db = _client[settings.database_name]

    await init_beanie(database=db, document_models=[Item, FileMetadata, Workflow, WorkflowFile])

    _gridfs_bucket = AsyncGridFSBucket(db, bucket_name=settings.gridfs_bucket_name)


async def close_db() -> None:
    global _client
    if _client is not None:
        await _client.close()
        _client = None


def get_gridfs_bucket() -> AsyncGridFSBucket:
    if _gridfs_bucket is None:
        raise RuntimeError("Database not initialised — call init_db() first")
    return _gridfs_bucket
