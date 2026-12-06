"""Configure file logging for application events."""

import logging
from pathlib import Path


LOG_DIRECTORY = Path(__file__).resolve().parents[1] / "logs"
LOG_DIRECTORY.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIRECTORY / "app.log"

logger = logging.getLogger("sahulat")
logger.setLevel(logging.INFO)
logger.propagate = False

if not any(
    isinstance(handler, logging.FileHandler)
    and Path(handler.baseFilename) == LOG_FILE
    for handler in logger.handlers
):
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    )
    logger.addHandler(file_handler)
