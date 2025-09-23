import json
import logging
import logging.config
import os

def load_config():
    with open(os.path.join("config", "settings.json")) as f:
        return json.load(f)

def setup_logging(level="INFO"):
    logging.config.fileConfig("config/logging.conf")
    logging.getLogger().setLevel(level)
