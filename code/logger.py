from config import LOG_FILE
from datetime import datetime


def log(message: str):
    """
    Simple logger to append messages to log.txt
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {message}\n")