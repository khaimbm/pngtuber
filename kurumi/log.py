"""Writes problems into pet_error.log."""
import time
import traceback

from .settings import LOG_FILE


def log_error():
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S\n") + traceback.format_exc() + "\n")
    except OSError:
        pass
