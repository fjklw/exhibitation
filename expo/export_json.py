"""휴대폰 웹앱(docs/)이 읽는 데이터 파일 docs/events.json 생성."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .models import Event
from .export_html import rows_for


def write(events: list[Event], new: list[Event], status: dict[str, str], now: datetime,
          path: Path, cats: list[str]) -> Path:
    rows = rows_for(events, new)
    for row, e in zip(rows, events):
        row["key"] = e.key()
    data = {
        "updated": now.strftime("%Y-%m-%d %H:%M"),
        "today": now.date().isoformat(),
        "cats": cats,
        "status": status,
        "events": rows,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return path
