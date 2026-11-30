"""☆ 표시한 박람회 D-7 알림 + 관심 분야 신규 박람회 알림 (ntfy 푸시).

- 설정: 저장소 루트 prefs.json (휴대폰 앱이 GitHub API로 저장)
    {"starred": {key: {name, start, end, venue, url}}, "cats": ["항공·드론·국방", ...]}
- 토픽: 환경변수 NTFY_TOPIC (없으면 아무것도 보내지 않음)
- 보낸 기록: output/notified.json  → 같은 알림을 두 번 보내지 않음

단독 실행 (docs/events.json 기준):
    python -m expo.notify --dry-run     보낼 내용만 출력
    python -m expo.notify               실제 전송 (NTFY_TOPIC 필요)
"""
from __future__ import annotations

import json
import logging
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
PREFS = ROOT / "prefs.json"
SENT = ROOT / "output" / "notified.json"
EVENTS = ROOT / "docs" / "events.json"

REMIND_DAYS = 7          # D-7 알림
MAX_LIST = 15            # 신규 알림 한 번에 나열할 최대 건수
WEEK = "월화수목금토일"

log = logging.getLogger("expo")


def _md(s: str) -> str:
    d = date.fromisoformat(s)
    return f"{d.month}.{d.day}({WEEK[d.weekday()]})"


def _period(e: dict) -> str:
    return _md(e["start"]) if e["start"] == e.get("end", e["start"]) else f"{_md(e['start'])} ~ {_md(e['end'])}"


def _load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except Exception:
        log.exception("%s 읽기 실패", path.name)
        return default


def build(rows: list[dict], prefs: dict, sent: dict, today: date) -> list[tuple[list[str], dict]]:
    """보낼 메시지 목록 [([기록키...], ntfy 메시지)]. 이미 보낸 것은 제외."""
    by_key = {r["key"]: r for r in rows}
    out: list[tuple[list[str], dict]] = []

    # 1) ☆ D-7 (D-7 ~ 당일 사이에 아직 안 보냈으면 한 번)
    for key, snap in (prefs.get("starred") or {}).items():
        e = by_key.get(key) or snap
        if not e.get("start"):
            continue
        left = (date.fromisoformat(e["start"]) - today).days
        sk = f"{key}|d{REMIND_DAYS}"
        if not (0 <= left <= REMIND_DAYS) or sk in sent:
            continue
        when = "오늘 개막" if left == 0 else f"D-{left}"
        where = " ".join(x for x in (e.get("venue", ""), e.get("hall", "")) if x)
        out.append(([sk], {
            "title": f"[{when}] {e['name']}",
            "message": f"{_period(e)} · {where}" + ("" if key in by_key else "\n(전시장 사이트에서 일정이 바뀌었을 수 있습니다)"),
            "click": e.get("url") or "",
            "tags": ["calendar"],
        }))

    # 2) 관심 분야 신규
    cats = set(prefs.get("cats") or [])
    if cats:
        fresh = [r for r in rows if r.get("isNew") and cats & set(r.get("tags", []))
                 and f"{r['key']}|new" not in sent]
        if fresh:
            lines = [f"• {r['name']} ({_period(r)}, {r['venue']}) [{', '.join(t for t in r['tags'] if t in cats)}]"
                     for r in fresh[:MAX_LIST]]
            if len(fresh) > MAX_LIST:
                lines.append(f"…외 {len(fresh) - MAX_LIST}건")
            msg = {
                "title": f"관심 분야 새 박람회 {len(fresh)}건",
                "message": "\n".join(lines),
                "click": os.environ.get("APP_URL", ""),
                "tags": ["new"],
            }
            # 여러 건을 한 메시지로 묶되, 기록은 건별로 남긴다
            out.append(([f"{r['key']}|new" for r in fresh], msg))
    return out


def send(topic: str, msg: dict) -> None:
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    body = {"topic": topic, **{k: v for k, v in msg.items() if v}}
    r = requests.post(server + "/", json=body, timeout=15)
    r.raise_for_status()


def run(rows: list[dict], today: date, dry_run: bool = False) -> int:
    """알림 전송. 보낸 건수 반환."""
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    prefs = _load(PREFS, {})
    sent: dict[str, str] = _load(SENT, {})
    msgs = build(rows, prefs, sent, today)
    if not msgs:
        log.info("알림: 보낼 것 없음 (☆ %d개, 관심 분야 %d개)",
                 len(prefs.get("starred") or {}), len(prefs.get("cats") or []))
        return 0
    if not topic and not dry_run:
        log.info("알림: NTFY_TOPIC 이 없어 %d건 전송 생략", len(msgs))
        return 0

    n = 0
    for sks, msg in msgs:
        if dry_run:
            print(f"--- {msg['title']}\n{msg['message']}\n{msg.get('click', '')}")
            continue
        try:
            send(topic, msg)
        except Exception:
            log.exception("알림 전송 실패: %s", msg["title"])
            continue
        for k in sks:
            sent[k] = today.isoformat()
        n += 1
        log.info("알림 전송: %s", msg["title"])

    if not dry_run:
        cutoff = (today - timedelta(days=60)).isoformat()
        sent = {k: v for k, v in sent.items() if v >= cutoff}
        SENT.parent.mkdir(exist_ok=True)
        SENT.write_text(json.dumps(sent, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    return n


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    data = _load(EVENTS, None)
    if data is None:
        sys.exit("docs/events.json 이 없습니다. 먼저 python -m expo.main 을 실행하세요.")
    run(data["events"], date.today(), dry_run="--dry-run" in sys.argv)
