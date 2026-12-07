import json
from datetime import datetime
from pathlib import Path

HISTORY_FILE = Path(__file__).resolve().parent.parent / "history.json"
MAXIMUM_HISTORY_RECORDS = 100
DEFAULT_LANGUAGE = "Mixed / Auto"
DEFAULT_MESSAGE_FORMAT = "SMS"
DATE_FORMAT = "%Y-%m-%d %H:%M"


def save_history(
    message: str,
    result: dict,
    language: str = DEFAULT_LANGUAGE,
    msg_format: str = DEFAULT_MESSAGE_FORMAT,
) -> None:
    history = get_history()

    history.append(
        {
            "date": datetime.now().strftime(DATE_FORMAT),
            "format": msg_format,
            "language": language,
            "risk": result["risk"],
            "score": result["score"],
            "message": message,
        }
    )

    with open(HISTORY_FILE, "w", encoding="utf-8") as file:
        json.dump(history[-MAXIMUM_HISTORY_RECORDS:], file, indent=4, ensure_ascii=False)


def get_history() -> list[dict]:
    if not HISTORY_FILE.exists():
        return []

    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def clear_history() -> None:
    if HISTORY_FILE.exists():
        HISTORY_FILE.unlink()