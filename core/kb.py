"""Authority knowledge-base loader. Data lives in data/authorities.json."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

KB_PATH = Path(__file__).resolve().parent.parent / "data" / "authorities.json"


def load_kb() -> Dict[str, Any]:
    with KB_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


def ladder_for(category: str) -> List[Dict[str, Any]]:
    return load_kb()["categories"].get(category, [])


def authority_for(category: str, level: int) -> Dict[str, Any] | None:
    for entry in ladder_for(category):
        if entry["level"] == level:
            return entry
    ladder = ladder_for(category)
    return ladder[-1] if ladder else None
