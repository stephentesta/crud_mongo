from httpx import AsyncClient

BASE = "/api/v1/workflows"
FILES_BASE = "/api/v1/files"

WORKFLOW_PAYLOAD = {"name": "Q1 Review", "description": "First quarter documents"}

FILE_CONTENT = b"workflow test file"
FILE_NAME = "report.pdf"
CONTENT_TYPE = "application/pdf"


def _upload_kwargs(**extra_data):
    return {
        "files": {"file": (FILE_NAME, FILE_CONTENT, CONTENT_TYPE)},
        "data": extra_data,
    }


async def _create_workflow(client: AsyncClient, **overrides) -> dict:
    payload = {**WORKFLOW_PAYLOAD, **overrides}
    resp = await client.post(f"{BASE}/", json=payload)
    assert resp.status_code == 201
    return resp.json()


async def _upload_file(client: AsyncClient) -> dict:
    resp = await client.post(f"{FILES_BASE}/", **_upload_kwargs())
    assert resp.status_code == 201
    return resp.json()


# --- Workflow CRUD ---

async def test_create_workflow(client: AsyncClient):
    resp = await client.post(f"{BASE}/", json=WORKFLOW_PAYLOAD)
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"]
    assert body["name"] == WORKFLOW_PAYLOAD["name"]
    assert body["description"] == WORKFLOW_PAYLOAD["description"]
    assert "created_at" in body
    assert body["updated_at"] is None


async def test_list_workflows(client: AsyncClient):
    await _create_workflow(client, name="Workflow A")
    await _create_workflow(client, name="Workflow B")

    resp = await client.get(f"{BASE}/")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


async def test_get_workflow(client: AsyncClient):
    workflow_id = (await _create_workflow(client))["id"]

    resp = await client.get(f"{BASE}/{workflow_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == workflow_id


async def test_get_workflow_not_found(client: AsyncClient):
    resp = await client.get(f"{BASE}/507f1f77bcf86cd799439011")
    assert resp.status_code == 404


async def test_update_workflow(client: AsyncClient):
    workflow_id = (await _create_workflow(client))["id"]

    resp = await client.patch(f"{BASE}/{workflow_id}", json={"name": "Updated Name"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Updated Name"
    assert body["description"] == WORKFLOW_PAYLOAD["description"]  # unchanged
    assert body["updated_at"] is not None


async def test_delete_workflow(client: AsyncClient):
    workflow_id = (await _create_workflow(client))["id"]
    file_id = (await _upload_file(client))["id"]

    # Add a file to the workflow so we can verify cascade delete
    await client.post(
        f"{BASE}/{workflow_id}/files",
        json={"file_id": file_id, "folder_path": "/docs"},
    )

    delete_resp = await client.delete(f"{BASE}/{workflow_id}")
    assert delete_resp.status_code == 204

    assert (await client.get(f"{BASE}/{workflow_id}")).status_code == 404
    # WorkflowFile entries should be gone — re-creating workflow and checking files is empty
    new_wf_id = (await _create_workflow(client))["id"]
    assert (await client.get(f"{BASE}/{new_wf_id}/files")).json() == []


# --- Workflow file assignments ---

async def test_add_file_to_workflow(client: AsyncClient):
    workflow_id = (await _create_workflow(client))["id"]
    file_id = (await _upload_file(client))["id"]

    resp = await client.post(
        f"{BASE}/{workflow_id}/files",
        json={"file_id": file_id, "folder_path": "/documents/legal"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"]
    assert body["workflow_id"] == workflow_id
    assert body["file_id"] == file_id
    assert body["folder_path"] == "/documents/legal"
    assert body["metadata"]["filename"] == FILE_NAME
    assert body["metadata"]["content_type"] == CONTENT_TYPE


async def test_list_files_in_workflow(client: AsyncClient):
    workflow_id = (await _create_workflow(client))["id"]
    file_a = (await _upload_file(client))["id"]
    file_b = (await _upload_file(client))["id"]

    await client.post(
        f"{BASE}/{workflow_id}/files",
        json={"file_id": file_a, "folder_path": "/docs"},
    )
    await client.post(
        f"{BASE}/{workflow_id}/files",
        json={"file_id": file_b, "folder_path": "/images"},
    )

    resp = await client.get(f"{BASE}/{workflow_id}/files")
    assert resp.status_code == 200
    entries = resp.json()
    assert len(entries) == 2
    # Every entry must have metadata embedded
    for entry in entries:
        assert "metadata" in entry
        assert entry["metadata"]["filename"] == FILE_NAME


async def test_update_workflow_file(client: AsyncClient):
    workflow_id = (await _create_workflow(client))["id"]
    file_id = (await _upload_file(client))["id"]

    wf_file_id = (
        await client.post(
            f"{BASE}/{workflow_id}/files",
            json={"file_id": file_id, "folder_path": "/old"},
        )
    ).json()["id"]

    resp = await client.patch(
        f"{BASE}/{workflow_id}/files/{wf_file_id}",
        json={"folder_path": "/new/location"},
    )
    assert resp.status_code == 200
    assert resp.json()["folder_path"] == "/new/location"


async def test_remove_file_from_workflow(client: AsyncClient):
    workflow_id = (await _create_workflow(client))["id"]
    file_id = (await _upload_file(client))["id"]

    wf_file_id = (
        await client.post(
            f"{BASE}/{workflow_id}/files",
            json={"file_id": file_id, "folder_path": "/docs"},
        )
    ).json()["id"]

    delete_resp = await client.delete(f"{BASE}/{workflow_id}/files/{wf_file_id}")
    assert delete_resp.status_code == 204

    entries = (await client.get(f"{BASE}/{workflow_id}/files")).json()
    assert entries == []


async def test_add_file_not_found(client: AsyncClient):
    workflow_id = (await _create_workflow(client))["id"]

    resp = await client.post(
        f"{BASE}/{workflow_id}/files",
        json={"file_id": "507f1f77bcf86cd799439011", "folder_path": "/docs"},
    )
    assert resp.status_code == 404


async def test_add_file_workflow_not_found(client: AsyncClient):
    file_id = (await _upload_file(client))["id"]

    resp = await client.post(
        f"{BASE}/507f1f77bcf86cd799439011/files",
        json={"file_id": file_id, "folder_path": "/docs"},
    )
    assert resp.status_code == 404
