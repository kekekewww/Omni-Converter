# src/utils.py
import logging
import queue
import sys
from pathlib import Path

# Queue for thread-safe GUI logging
log_queue = queue.Queue()

class QueueHandler(logging.Handler):
    """Custom logging handler that puts logs into a queue."""
    def __init__(self, log_queue):
        super().__init__()
        self.log_queue = log_queue

    def emit(self, record):
        try:
            msg = self.format(record)
            self.log_queue.put(msg)
        except Exception:
            self.handleError(record)

def setup_logging():
    """Configures logging to file and the thread-safe queue."""
    logger = logging.getLogger("OmniConvert")
    logger.setLevel(logging.INFO)
    
    # Formatter
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S')

    # Stream Handler (Console)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Queue Handler (GUI)
    queue_handler = QueueHandler(log_queue)
    queue_handler.setFormatter(formatter)
    logger.addHandler(queue_handler)

    return logger

def get_config_path() -> Path:
    """Returns the path to the user configuration directory."""
    # Simple implementation, can be expanded to AppData if needed
    return Path.cwd() / "config"

SUPPORTED_DOC_EXTENSIONS = {
    '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx', '.txt', '.rtf', '.odt'
}

SUPPORTED_IMG_EXTENSIONS = {
    '.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp', '.heic', '.ico'
}

def is_document(file_path: Path) -> bool:
    return file_path.suffix.lower() in SUPPORTED_DOC_EXTENSIONS

def is_image(file_path: Path) -> bool:
    return file_path.suffix.lower() in SUPPORTED_IMG_EXTENSIONS
