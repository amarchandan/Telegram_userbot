import os
import importlib
from pybot.core.logger import logger


def load_plugins():
    plugin_path = os.path.join(os.getcwd(), "plugins")
    
    if not os.path.exists(plugin_path):
        logger.warning("🧩 Plugins folder not found.")
        return
    
    for filename in os.listdir(plugin_path):
        if filename.endswith(".py") and not filename.startswith("_"):
            modulename = filename[:-3]
            try:
                importlib.import_module(f"plugins.{modulename}")
                logger.info(f"Loaded plugin: {modulename}")
            except Exception as e:
                logger.error(f"Failed to load plugin {modulename}: {e}")
