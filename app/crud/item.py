from datetime import datetime, timezone

from beanie import PydanticObjectId

from app.models.item import Item, ItemCreate, ItemUpdate


async def create_item(data: ItemCreate) -> Item:
    item = Item(**data.model_dump())
    await item.insert()
    return item


async def get_item(item_id: PydanticObjectId) -> Item | None:
    return await Item.get(item_id)


async def list_items() -> list[Item]:
    return await Item.find_all().to_list()


async def update_item(item: Item, data: ItemUpdate) -> Item:
    updates = data.model_dump(exclude_unset=True)
    if updates:
        for field, value in updates.items():
            setattr(item, field, value)
        item.updated_at = datetime.now(timezone.utc)
        await item.save()
    return item


async def delete_item(item: Item) -> None:
    await item.delete()
