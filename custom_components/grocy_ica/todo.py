from aiohttp import ClientError
from homeassistant.components.todo import TodoItem, TodoListEntity
from homeassistant.components.todo.const import TodoItemStatus, TodoListEntityFeature
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import fetch


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Shopping(entry.runtime_data)])


def label(row):
    return row["name"] if row["count"] == 1 else f"{row['count']} × {row['name']}"


class Shopping(CoordinatorEntity, TodoListEntity):
    _attr_unique_id = "grocy_ica_shopping"
    _attr_name = "Grocy ICA Inköp"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM | TodoListEntityFeature.UPDATE_TODO_ITEM
    )

    @property
    def todo_items(self):
        return [
            TodoItem(
                uid=row["uid"],
                summary=label(row),
                status=TodoItemStatus.COMPLETED
                if row["done"]
                else TodoItemStatus.NEEDS_ACTION,
            )
            for row in self.coordinator.data["items"]
        ]

    async def change(self, **kwargs):
        try:
            await fetch(
                self.hass,
                self.coordinator.entry.data,
                dict(kwargs, demo=self.coordinator.data["demo"]),
            )
        except (ClientError, TimeoutError, PermissionError, ValueError):
            raise HomeAssistantError(
                "Kontrollera listan innan du försöker igen."
            ) from None
        finally:
            await self.coordinator.async_refresh()

    async def async_create_todo_item(self, item):
        await self.change(action="add", name=item.summary)

    async def async_update_todo_item(self, item):
        row = next(
            (r for r in self.coordinator.data["items"] if r["uid"] == item.uid), None
        )
        if not row:
            raise HomeAssistantError("Uppdatera listan.")
        name = row["name"] if item.summary in (None, label(row)) else item.summary
        await self.change(
            action="update",
            uid=row["uid"],
            name=name,
            count=row["count"],
            version=row["version"],
            done=item.status == TodoItemStatus.COMPLETED
            if item.status
            else bool(row["done"]),
        )
