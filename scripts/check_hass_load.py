import asyncio
import shutil
import tempfile
from unittest.mock import patch

from homeassistant import bootstrap, config_entries, loader
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component

import custom_components.grocy_ica as ha
from custom_components.grocy_ica import config_flow


async def run():
    with tempfile.TemporaryDirectory() as folder:
        shutil.copytree("custom_components", folder + "/custom_components")
        hass = HomeAssistant(folder)
        hass.config.skip_pip = True
        loader.async_setup(hass)
        hass.config_entries = config_entries.ConfigEntries(hass, {})
        await loader.async_get_custom_components(hass)
        await bootstrap.async_load_base_functionality(hass)
        from homeassistant.auth import auth_manager_from_config

        hass.auth = await auth_manager_from_config(hass, [], [])
        await async_setup_component(hass, "homeassistant", {})

        async def fake(*args, **kwargs):
            return dict(orders=1, net=5000, month=5000, items=[], reviews=0, demo=True)

        with patch.object(ha, "fetch", fake), patch.object(config_flow, "fetch", fake):
            f = await hass.config_entries.flow.async_init(
                "grocy_ica", context={"source": "user"}
            )
            assert f["type"] == FlowResultType.FORM
            result = await hass.config_entries.flow.async_configure(
                f["flow_id"], {"host": "fake-grocy-ica-beta", "token": "fictional" * 5}
            )
            await hass.async_block_till_done()
            print(result["result"].state, hass.states.async_entity_ids())
            assert (
                "todo.grocy_ica_inkop" in hass.states.async_entity_ids()
                and len(
                    [
                        entity
                        for entity in hass.states.async_entity_ids()
                        if ".grocy_ica_" in entity
                    ]
                )
                == 7
            )
            assert await hass.config_entries.async_unload(result["result"].entry_id)
        await hass.async_stop(force=True)


asyncio.run(run())
