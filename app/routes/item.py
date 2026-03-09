from beanie import PydanticObjectId
from fastapi import APIRouter, HTTPException, status

from app.crud.item import create_item, delete_item, get_item, list_items, update_item
from app.models.item import Item, ItemCreate, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


async def _get_or_404(item_id: PydanticObjectId) -> Item:
    item = await get_item(item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return item


@router.post("/", response_model=Item, response_model_by_alias=False, status_code=status.HTTP_201_CREATED)
async def create(data: ItemCreate) -> Item:
    return await create_item(data)


@router.get("/", response_model=list[Item], response_model_by_alias=False)
async def list_all() -> list[Item]:
    return await list_items()


@router.get("/{item_id}", response_model=Item, response_model_by_alias=False)
async def get_one(item_id: PydanticObjectId) -> Item:
    return await _get_or_404(item_id)


@router.patch("/{item_id}", response_model=Item, response_model_by_alias=False)
async def update(item_id: PydanticObjectId, data: ItemUpdate) -> Item:
    item = await _get_or_404(item_id)
    return await update_item(item, data)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(item_id: PydanticObjectId) -> None:
    item = await _get_or_404(item_id)
    await delete_item(item)
