import os
import importlib
import pkgutil
import sys
from pybot.core.logger import logger

PLUGIN_PACKAGE = "plugins"
PLUGIN_FOLDER = os.path.join(os.getcwd(), PLUGIN_PACKAGE)


def load_plugins():
    if not os.path.isdir(PLUGIN_FOLDER):
        logger.warning("🧩 Plugins folder not found.")
        return

    for finder, module_name, ispkg in pkgutil.iter_modules([PLUGIN_FOLDER]):
        if ispkg or module_name.startswith("_"):
            continue

        full_name = f"{PLUGIN_PACKAGE}.{module_name}"
        try:
            if full_name in sys.modules:
                importlib.reload(sys.modules[full_name])
            else:
                importlib.import_module(full_name)
            logger.info(f"Loaded plugin: {module_name}")
        except Exception as e:
            logger.error(f"Failed to load plugin {module_name}: {e}")
