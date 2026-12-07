import json
from datetime import datetime
from pathlib import Path

HISTORY_FILE = Path(__file__).resolve().parent.parent / "history.json"


def save_history(
    message: str,
    result: dict,
    language: str = "Mixed / Auto",
    msg_format: str = "SMS",
) -> None:
    history = get_history()

    history.append(
        {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "format": msg_format,
            "language": language,
            "risk": result["risk"],
            "score": result["score"],
            "message": message,
        }
    )

    with open(HISTORY_FILE, "w", encoding="utf-8") as file:
        json.dump(history[-100:], file, indent=4, ensure_ascii=False)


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