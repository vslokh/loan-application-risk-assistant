import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any
from .config import settings


def load_policies() -> List[Dict[str, Any]]:
    path = settings.data_dir / "policies.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_applicants() -> List[Dict[str, Any]]:
    path = settings.data_dir / "applicants.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_review_history(record: Dict[str, Any]) -> None:
    history_path = settings.base_dir / settings.history_path
    history_path.parent.mkdir(parents=True, exist_ok=True)
    history = load_review_history()
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **record,
    }
    history.insert(0, entry)
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(history[:100], f, indent=2)


def load_review_history() -> List[Dict[str, Any]]:
    history_path = settings.base_dir / settings.history_path
    if not history_path.exists():
        return []
    with open(history_path, "r", encoding="utf-8") as f:
        return json.load(f)
