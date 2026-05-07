from enum import Enum

from beanie import Document, PydanticObjectId
from pydantic import BaseModel
from pymongo import IndexModel

from app.models.file_metadata import FileMetadata


class FolderCategory(str, Enum):
    initial = "initial"
    draft = "draft"
    approved = "approved"
    post_approval = "post-approval"


class WorkflowFileCreate(BaseModel):
    file_id: PydanticObjectId
    folder: FolderCategory


class WorkflowFileUpdate(BaseModel):
    folder: FolderCategory


class WorkflowFileResponse(BaseModel):
    """WorkflowFile fields with FileMetadata embedded — used as the API response shape."""
    id: PydanticObjectId
    workflow_id: PydanticObjectId
    file_id: PydanticObjectId
    folder: FolderCategory
    metadata: FileMetadata


class WorkflowFile(Document):
    workflow_id: PydanticObjectId
    file_id: PydanticObjectId
    folder: FolderCategory

    class Settings:
        name = "workflow_files"
        indexes = [
            # Covers: all files in a workflow, and files in a workflow under a folder
            IndexModel([("workflow_id", 1), ("folder", 1)]),
            # Covers: all workflows containing a given file (cascade deletes)
            IndexModel([("file_id", 1)]),
        ]
