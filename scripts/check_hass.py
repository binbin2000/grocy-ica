"""Integration smoke test against the actual HA Core entity classes and event bus."""

import asyncio
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from homeassistant.components.todo import TodoItem
from homeassistant.components.todo.const import TodoItemStatus
from homeassistant.core import HomeAssistant

from custom_components import grocy_ica as ha
from custom_components.grocy_ica import button, config_flow, sensor, todo


async def main():
    with tempfile.TemporaryDirectory() as folder:
        hass = HomeAssistant(folder)
        entry = SimpleNamespace(data={})
        data = dict(orders=1, net=5200, month=5200, reviews=0, items=[], demo=True)

        async def fake(hass, options, body=None):
            if body:
                data["items"] = [
                    dict(
                        name=body["name"],
                        uid="sample",
                        version=1,
                        count=1,
                        done=body.get("done", False),
                    )
                ]
            return dict(data)

        events = []
        hass.bus.async_listen("grocy_ica_changed", events.append)
        with patch.object(ha, "fetch", fake), patch.object(todo, "fetch", fake):
            coord = entry.runtime_data = ha.Coordinator(hass, entry)
            await coord.async_refresh()
            entities = []
            for platform in [sensor, todo, button]:
                await platform.async_setup_entry(hass, entry, entities.extend)
            assert len(entities) == 7 and entities[1].native_value == 52
            shopping = entities[5]
            shopping.hass = hass
            await shopping.async_create_todo_item(TodoItem(summary="Mjölk"))
            assert shopping.todo_items[0].summary == "Mjölk"
            await shopping.async_update_todo_item(
                TodoItem(summary="Mjölk", uid="sample", status=TodoItemStatus.COMPLETED)
            )
            assert shopping.todo_items[0].status == TodoItemStatus.COMPLETED
            await hass.async_block_till_done()
            assert len(events) == 2
            assert config_flow.Flow.VERSION == 1
            await coord.async_shutdown()
            await hass.async_stop(force=True)
            print("HA sensors, list, registration and events OK")


asyncio.run(main())
