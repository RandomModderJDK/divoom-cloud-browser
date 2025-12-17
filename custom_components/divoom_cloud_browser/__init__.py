import asyncio
import threading

import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

DOMAIN = "divoom_cloud_browser"

CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema(
            {
                vol.Required("media_directory", default="pixelart"): cv.string,
            }
        )
    },
    extra=vol.ALLOW_EXTRA,
)

from .backend_server import app, test_meta_list_and_export
from waitress import serve
THREAD = threading.Thread(target=serve, args=[app], kwargs={"host":'0.0.0.0', "port":5000, "threads": 8}, daemon=True)

def setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up Divoom from a config."""

    hass.data.setdefault(DOMAIN, {})
    THREAD.start()

    # Return boolean to indicate that initialization was successful.
    return True
def setup_entry(hass: HomeAssistant, config: ConfigEntry) -> bool:
    """Set up config entry"""

    hass.data.setdefault(DOMAIN, {})
    THREAD.start()

    # Return boolean to indicate that initialization was successful.
    return True

def unload_entry(hass: HomeAssistant, config: ConfigEntry) -> bool:
    """Set up config entry"""

    hass.data.setdefault(DOMAIN, {})
    THREAD.start() # TODO: create a real stop method

    # Return boolean to indicate that initialization was successful.
    return True
#if __name__ == '__main__':
#    THREAD.start()
#    threading.Thread(target=asyncio.run, args=[test_meta_list_and_export()], daemon=True).start()

#async def async_setup(hass, config):

    # Return boolean to indicate that initialization was successful.
    #return True