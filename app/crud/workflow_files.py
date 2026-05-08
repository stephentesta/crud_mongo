from beanie import PydanticObjectId
from beanie.operators import In

from app.models.file_metadata import FileMetadata
from app.models.workflow import Workflow
from app.models.workflow_file import FolderCategory, WorkflowFile, WorkflowFileCreate, WorkflowFileResponse, WorkflowFileUpdate


async def add_file_to_workflow(
    workflow: Workflow,
    data: WorkflowFileCreate,
) -> WorkflowFileResponse | None:
    """Returns None if the referenced file does not exist. Raises ValueError if folder is not allowed."""
    if data.folder not in workflow.folder_categories:
        allowed = ", ".join(c.value for c in workflow.folder_categories)
        raise ValueError(f"Folder '{data.folder.value}' is not allowed for this workflow. Allowed: {allowed}")

    metadata = await FileMetadata.get(data.file_id)
    if metadata is None:
        return None

    wf = WorkflowFile(
        workflow_id=workflow.id,
        file_id=data.file_id,
        folder=data.folder,
    )
    await wf.insert()

    return WorkflowFileResponse(
        id=wf.id,
        workflow_id=wf.workflow_id,
        file_id=wf.file_id,
        folder=wf.folder,
        metadata=metadata,
    )


async def _build_responses(wf_entries: list[WorkflowFile]) -> list[WorkflowFileResponse]:
    if not wf_entries:
        return []

    file_ids = [entry.file_id for entry in wf_entries]
    metadatas = await FileMetadata.find(In(FileMetadata.id, file_ids)).to_list()
    metadata_map = {m.id: m for m in metadatas}

    return [
        WorkflowFileResponse(
            id=entry.id,
            workflow_id=entry.workflow_id,
            file_id=entry.file_id,
            folder=entry.folder,
            metadata=metadata_map[entry.file_id],
        )
        for entry in wf_entries
        if entry.file_id in metadata_map
    ]


async def list_files_in_workflow(
    workflow_id: PydanticObjectId,
) -> list[WorkflowFileResponse]:
    wf_entries = await WorkflowFile.find(
        WorkflowFile.workflow_id == workflow_id
    ).to_list()
    return await _build_responses(wf_entries)


async def list_files_in_workflow_folder(
    workflow_id: PydanticObjectId,
    folder: FolderCategory,
) -> list[WorkflowFileResponse]:
    wf_entries = await WorkflowFile.find(
        WorkflowFile.workflow_id == workflow_id,
        WorkflowFile.folder == folder,
    ).to_list()
    return await _build_responses(wf_entries)


async def get_workflow_file(wf_file_id: PydanticObjectId) -> WorkflowFile | None:
    return await WorkflowFile.get(wf_file_id)


async def update_workflow_file(
    wf: WorkflowFile, data: WorkflowFileUpdate, workflow: Workflow
) -> WorkflowFile:
    if data.folder not in workflow.folder_categories:
        allowed = ", ".join(c.value for c in workflow.folder_categories)
        raise ValueError(f"Folder '{data.folder.value}' is not allowed for this workflow. Allowed: {allowed}")
    wf.folder = data.folder
    await wf.save()
    return wf


async def remove_file_from_workflow(wf: WorkflowFile) -> None:
    await wf.delete()
