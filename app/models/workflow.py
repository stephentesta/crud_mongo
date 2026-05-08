from datetime import datetime, timezone

from beanie import Document
from pydantic import BaseModel, Field

from app.models.workflow_file import FolderCategory


class WorkflowCreate(BaseModel):
    name: str
    description: str | None = None
    folder_categories: list[FolderCategory]


class WorkflowUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    folder_categories: list[FolderCategory] | None = None


class Workflow(Document):
    name: str
    description: str | None = None
    folder_categories: list[FolderCategory]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime | None = None

    class Settings:
        name = "workflows"
