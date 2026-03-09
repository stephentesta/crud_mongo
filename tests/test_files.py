import pytest
from httpx import AsyncClient

BASE = "/api/v1/files"

FILE_CONTENT = b"hello test file"
FILE_NAME = "test.txt"
CONTENT_TYPE = "text/plain"


def _upload_kwargs(**extra_data):
    """Build multipart kwargs for httpx."""
    return {
        "files": {"file": (FILE_NAME, FILE_CONTENT, CONTENT_TYPE)},
        "data": extra_data,
    }


async def test_upload_file(client: AsyncClient):
    response = await client.post(
        f"{BASE}/",
        **_upload_kwargs(description="A test file", tags=["test", "sample"]),
    )
    assert response.status_code == 201
    body = response.json()
    assert body["id"]
    assert body["gridfs_id"]
    assert body["filename"] == FILE_NAME
    assert body["content_type"] == CONTENT_TYPE
    assert body["size_bytes"] == len(FILE_CONTENT)
    assert "test" in body["tags"]


async def test_list_files(client: AsyncClient):
    await client.post(f"{BASE}/", **_upload_kwargs())
    await client.post(f"{BASE}/", **_upload_kwargs())

    response = await client.get(f"{BASE}/")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_list_files_filter_content_type(client: AsyncClient):
    await client.post(f"{BASE}/", **_upload_kwargs())
    await client.post(
        f"{BASE}/",
        files={"file": ("img.png", b"\x89PNG", "image/png")},
    )

    response = await client.get(f"{BASE}/", params={"content_type": "text/plain"})
    assert response.status_code == 200
    results = response.json()
    assert len(results) == 1
    assert results[0]["content_type"] == "text/plain"


async def test_get_file_metadata(client: AsyncClient):
    metadata_id = (await client.post(f"{BASE}/", **_upload_kwargs())).json()["id"]

    response = await client.get(f"{BASE}/{metadata_id}")
    assert response.status_code == 200
    assert response.json()["id"] == metadata_id


async def test_get_file_not_found(client: AsyncClient):
    response = await client.get(f"{BASE}/507f1f77bcf86cd799439011")
    assert response.status_code == 404


async def test_download_file(client: AsyncClient):
    metadata_id = (await client.post(f"{BASE}/", **_upload_kwargs())).json()["id"]

    response = await client.get(f"{BASE}/{metadata_id}/download")
    assert response.status_code == 200
    assert response.content == FILE_CONTENT
    assert response.headers["content-type"].startswith(CONTENT_TYPE)
    assert FILE_NAME in response.headers["content-disposition"]


async def test_update_file_metadata(client: AsyncClient):
    metadata_id = (
        await client.post(f"{BASE}/", **_upload_kwargs(description="original"))
    ).json()["id"]

    response = await client.patch(
        f"{BASE}/{metadata_id}",
        json={"description": "updated", "tags": ["updated"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["description"] == "updated"
    assert "updated" in body["tags"]


async def test_delete_file(client: AsyncClient):
    metadata_id = (await client.post(f"{BASE}/", **_upload_kwargs())).json()["id"]

    delete_response = await client.delete(f"{BASE}/{metadata_id}")
    assert delete_response.status_code == 204

    get_response = await client.get(f"{BASE}/{metadata_id}")
    assert get_response.status_code == 404
