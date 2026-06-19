import os

os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import logging

import uvicorn

from src.api.app import create_app
from src.dependencies import get_config
from src.logger import setup_app_level_logger

config = get_config()

setup_app_level_logger(
    level=config.log_level,
)

logger = logging.getLogger(__name__)

logger.info("Initializing application")
app = create_app()
logger.info(
    f"Application initialized and ready to serve on {config.api.host}:{config.api.port}"
)


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=config.api.host,
        port=config.api.port,
    )
