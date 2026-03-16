from datetime import datetime, timezone

from beanie import PydanticObjectId

from app.models.workflow import Workflow, WorkflowCreate, WorkflowUpdate
from app.models.workflow_file import WorkflowFile


async def create_workflow(data: WorkflowCreate) -> Workflow:
    workflow = Workflow(**data.model_dump())
    await workflow.insert()
    return workflow


async def get_workflow(workflow_id: PydanticObjectId) -> Workflow | None:
    return await Workflow.get(workflow_id)


async def list_workflows() -> list[Workflow]:
    return await Workflow.find_all().to_list()


async def update_workflow(workflow: Workflow, data: WorkflowUpdate) -> Workflow:
    updates = data.model_dump(exclude_unset=True)
    if updates:
        for field, value in updates.items():
            setattr(workflow, field, value)
        workflow.updated_at = datetime.now(timezone.utc)
        await workflow.save()
    return workflow


async def delete_workflow(workflow: Workflow) -> None:
    # Cascade: remove all file assignments for this workflow first
    await WorkflowFile.find(WorkflowFile.workflow_id == workflow.id).delete()
    await workflow.delete()
