import pytest
from httpx import AsyncClient

BASE = "/api/v1/items"

PAYLOAD = {"name": "Widget", "description": "A test widget", "price": 9.99, "in_stock": True}


async def test_create_item(client: AsyncClient):
    response = await client.post(f"{BASE}/", json=PAYLOAD)
    assert response.status_code == 201
    body = response.json()
    assert body["id"]
    assert body["name"] == PAYLOAD["name"]
    assert body["price"] == PAYLOAD["price"]
    assert body["in_stock"] is True
    assert "created_at" in body


async def test_list_items(client: AsyncClient):
    await client.post(f"{BASE}/", json=PAYLOAD)
    await client.post(f"{BASE}/", json={**PAYLOAD, "name": "Gadget"})

    response = await client.get(f"{BASE}/")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_get_item(client: AsyncClient):
    created = (await client.post(f"{BASE}/", json=PAYLOAD)).json()
    item_id = created["id"]

    response = await client.get(f"{BASE}/{item_id}")
    assert response.status_code == 200
    assert response.json()["id"] == item_id


async def test_get_item_not_found(client: AsyncClient):
    response = await client.get(f"{BASE}/507f1f77bcf86cd799439011")
    assert response.status_code == 404


async def test_update_item(client: AsyncClient):
    item_id = (await client.post(f"{BASE}/", json=PAYLOAD)).json()["id"]

    response = await client.patch(f"{BASE}/{item_id}", json={"price": 19.99, "in_stock": False})
    assert response.status_code == 200
    body = response.json()
    assert body["price"] == 19.99
    assert body["in_stock"] is False
    assert body["name"] == PAYLOAD["name"]   # unchanged field preserved
    assert body["updated_at"] is not None


async def test_delete_item(client: AsyncClient):
    item_id = (await client.post(f"{BASE}/", json=PAYLOAD)).json()["id"]

    delete_response = await client.delete(f"{BASE}/{item_id}")
    assert delete_response.status_code == 204

    get_response = await client.get(f"{BASE}/{item_id}")
    assert get_response.status_code == 404
