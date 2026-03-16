import os

# Override env before any app module is imported so pydantic-settings picks up
# the test database values rather than the dev .env file.
os.environ["MONGODB_URL"] = (
    "mongodb://admin:secret@localhost:27018/mongo_crud_test?authSource=admin"
)
os.environ["DATABASE_NAME"] = "mongo_crud_test"
os.environ["GRIDFS_BUCKET_NAME"] = "uploads"

import pytest_asyncio
from httpx import ASGITransport, AsyncClient


@pytest_asyncio.fixture()
async def client():
    """Per-test AsyncClient. Creates a fresh AsyncMongoClient each time so it
    is always bound to the same event loop as the running test."""
    from app.database import close_db, get_gridfs_bucket, init_db
    from app.main import app
    from app.models.file_metadata import FileMetadata
    from app.models.item import Item
    from app.models.workflow import Workflow
    from app.models.workflow_file import WorkflowFile

    await init_db()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    # Cleanup after each test
    await WorkflowFile.delete_all()
    await Workflow.delete_all()
    await Item.delete_all()
    await FileMetadata.delete_all()
    bucket = get_gridfs_bucket()
    async for grid_file in bucket.find():
        await bucket.delete(grid_file._id)

    await close_db()
