from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, status
from gridfs import AsyncGridFSBucket

from app.crud.files import upload_file
from app.crud.workflow import (
    create_workflow,
    delete_workflow,
    get_workflow,
    list_workflows,
    update_workflow,
)
from app.crud.workflow_files import (
    add_file_to_workflow,
    get_workflow_file,
    list_files_in_workflow,
    list_files_in_workflow_folder,
    remove_file_from_workflow,
    update_workflow_file,
)
from app.database import get_gridfs_bucket
from app.models.workflow import Workflow, WorkflowCreate, WorkflowUpdate
from app.models.workflow_file import (
    FolderCategory,
    WorkflowFile,
    WorkflowFileCreate,
    WorkflowFileResponse,
    WorkflowFileUpdate,
)

router = APIRouter(prefix="/workflows", tags=["workflows"])


def _bucket() -> AsyncGridFSBucket:
    return get_gridfs_bucket()


async def _get_workflow_or_404(workflow_id: PydanticObjectId) -> Workflow:
    workflow = await get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found")
    return workflow


async def _get_wf_file_or_404(wf_file_id: PydanticObjectId) -> WorkflowFile:
    wf = await get_workflow_file(wf_file_id)
    if wf is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow file entry not found")
    return wf


# --- Workflow CRUD ---

@router.post("/", response_model=Workflow, response_model_by_alias=False, status_code=status.HTTP_201_CREATED)
async def create(data: WorkflowCreate) -> Workflow:
    return await create_workflow(data)


@router.get("/", response_model=list[Workflow], response_model_by_alias=False)
async def list_all() -> list[Workflow]:
    return await list_workflows()


@router.get("/{workflow_id}", response_model=Workflow, response_model_by_alias=False)
async def get_one(workflow_id: PydanticObjectId) -> Workflow:
    return await _get_workflow_or_404(workflow_id)


@router.patch("/{workflow_id}", response_model=Workflow, response_model_by_alias=False)
async def update(workflow_id: PydanticObjectId, data: WorkflowUpdate) -> Workflow:
    workflow = await _get_workflow_or_404(workflow_id)
    return await update_workflow(workflow, data)


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(workflow_id: PydanticObjectId) -> None:
    workflow = await _get_workflow_or_404(workflow_id)
    await delete_workflow(workflow)


# --- Workflow file assignments ---

@router.post(
    "/{workflow_id}/files",
    response_model=WorkflowFileResponse,
    response_model_by_alias=False,
    status_code=status.HTTP_201_CREATED,
)
async def add_file(workflow_id: PydanticObjectId, data: WorkflowFileCreate) -> WorkflowFileResponse:
    workflow = await _get_workflow_or_404(workflow_id)
    try:
        result = await add_file_to_workflow(workflow, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return result


@router.get(
    "/{workflow_id}/files",
    response_model=list[WorkflowFileResponse],
    response_model_by_alias=False,
)
async def list_files(workflow_id: PydanticObjectId) -> list[WorkflowFileResponse]:
    await _get_workflow_or_404(workflow_id)
    return await list_files_in_workflow(workflow_id)


@router.post(
    "/{workflow_id}/files/upload",
    response_model=WorkflowFileResponse,
    response_model_by_alias=False,
    status_code=status.HTTP_201_CREATED,
)
async def upload_and_add_file(
    workflow_id: PydanticObjectId,
    file: UploadFile,
    folder: FolderCategory = Form(...),
    bucket: AsyncGridFSBucket = Depends(_bucket),
) -> WorkflowFileResponse:
    workflow = await _get_workflow_or_404(workflow_id)
    if folder not in workflow.folder_categories:
        allowed = ", ".join(c.value for c in workflow.folder_categories)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Folder '{folder.value}' is not allowed for this workflow. Allowed: {allowed}",
        )
    metadata = await upload_file(bucket, file)
    result = await add_file_to_workflow(
        workflow, WorkflowFileCreate(file_id=metadata.id, folder=folder)
    )
    return result


@router.get(
    "/{workflow_id}/files/folder/{folder}",
    response_model=list[WorkflowFileResponse],
    response_model_by_alias=False,
)
async def list_files_by_folder(
    workflow_id: PydanticObjectId,
    folder: FolderCategory,
) -> list[WorkflowFileResponse]:
    await _get_workflow_or_404(workflow_id)
    return await list_files_in_workflow_folder(workflow_id, folder)


@router.patch(
    "/{workflow_id}/files/{wf_file_id}",
    response_model=WorkflowFile,
    response_model_by_alias=False,
)
async def update_file(
    workflow_id: PydanticObjectId,
    wf_file_id: PydanticObjectId,
    data: WorkflowFileUpdate,
) -> WorkflowFile:
    workflow = await _get_workflow_or_404(workflow_id)
    wf = await _get_wf_file_or_404(wf_file_id)
    try:
        return await update_workflow_file(wf, data, workflow)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))


@router.delete("/{workflow_id}/files/{wf_file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_file(workflow_id: PydanticObjectId, wf_file_id: PydanticObjectId) -> None:
    await _get_workflow_or_404(workflow_id)
    wf = await _get_wf_file_or_404(wf_file_id)
    await remove_file_from_workflow(wf)
