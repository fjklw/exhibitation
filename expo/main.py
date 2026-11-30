"""국내 박람회 일정 수집 → 엑셀/HTML 정리.

실행: run.bat  (또는 .venv\\Scripts\\python -m expo.main)
"""
from __future__ import annotations

import importlib
import json
import logging
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from .models import Event, norm_name
from . import export_xlsx, export_html, export_json, notify
from .categorize import categorize

ROOT = Path(__file__).resolve().parent.parent
KEYWORDS = ROOT / "분류키워드.txt"
OUT = ROOT / "output"
LOGS = ROOT / "logs"
LAST = OUT / "last.json"
APP_DATA = ROOT / "docs" / "events.json"   # 휴대폰 웹앱 데이터

# 수집기 목록 (모듈명). 새 전시장은 sources/ 에 파일을 추가하고 여기에 이름만 넣으면 된다.
SOURCES = ["coex", "kintex", "setec", "bexco", "exco", "suwon_messe"]
MONTHS_AHEAD = 12

log = logging.getLogger("expo")


def setup_logging() -> None:
    LOGS.mkdir(exist_ok=True)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%H:%M:%S")
    fh = logging.FileHandler(LOGS / f"run_{date.today():%Y%m%d}.log", encoding="utf-8")
    fh.setFormatter(fmt)
    log.setLevel(logging.INFO)
    log.handlers[:] = [fh]
    if sys.stdout is not None:  # pythonw(창 없는 자동 실행)에서는 콘솔이 없음
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        log.addHandler(sh)
    # 오래된 로그 정리 (60일)
    for f in LOGS.glob("run_*.log"):
        try:
            if datetime.strptime(f.stem[4:], "%Y%m%d").date() < date.today() - timedelta(days=60):
                f.unlink()
        except ValueError:
            pass


def clean(s: str) -> str:
    s = re.sub(r"\s+", " ", s or "")
    return re.sub(r"\s+,", ",", s).strip(" ,")


def collect(start: date, end: date) -> tuple[list[Event], dict[str, str]]:
    events: list[Event] = []
    status: dict[str, str] = {}
    for name in SOURCES:
        try:
            mod = importlib.import_module(f".sources.{name}", __package__)
            got = mod.fetch(start, end)
            status[mod.NAME] = f"{len(got)}건"
            log.info("%-8s %d건", mod.NAME, len(got))
            events.extend(got)
        except Exception as e:  # 한 사이트 실패가 전체를 막지 않도록
            status[name] = f"실패: {type(e).__name__}"
            log.exception("%s 수집 실패", name)
    return events, status


def merge(events: list[Event], today: date) -> list[Event]:
    by_key: dict[str, Event] = {}
    for e in events:
        e.name, e.hall, e.category = clean(e.name), clean(e.hall), clean(e.category)
        if e.end < today or not e.name:
            continue
        k = e.key()
        if k in by_key:
            cur = by_key[k]
            cur.sources = sorted(set(cur.sources) | {e.source})
            cur.hall = cur.hall or e.hall
            cur.category = cur.category or e.category
        else:
            e.sources = [e.source]
            by_key[k] = e
    return sorted(by_key.values(), key=lambda e: (e.start, e.end, e.venue, e.name))


def diff_new(events: list[Event]) -> list[Event]:
    if not LAST.exists():
        return []
    try:
        prev = set(json.loads(LAST.read_text(encoding="utf-8"))["keys"])
    except Exception:
        return []
    return [e for e in events if e.key() not in prev]


def save_last(events: list[Event]) -> None:
    # 이전 키도 유지(공개 기간이 짧은 사이트에서 사라졌다 다시 생겨도 '신규'로 오인하지 않게)
    keys = {e.key() for e in events}
    if LAST.exists():
        try:
            old = json.loads(LAST.read_text(encoding="utf-8"))
            cutoff = (date.today() - timedelta(days=30)).isoformat()
            keys |= {k for k in old.get("keys", []) if k.split("|")[1] >= cutoff}
        except Exception:
            pass
    LAST.write_text(json.dumps({"updated": datetime.now().isoformat(timespec="seconds"),
                                "keys": sorted(keys)}, ensure_ascii=False, indent=0),
                    encoding="utf-8")


def main() -> int:
    setup_logging()
    OUT.mkdir(exist_ok=True)
    today = date.today()
    end = today + timedelta(days=31 * MONTHS_AHEAD)
    log.info("수집 시작: %s ~ %s", today, end)

    raw, status = collect(today, end)
    events = merge(raw, today)
    new = diff_new(events)
    cats = categorize(events, KEYWORDS)
    log.info("정리 완료: 총 %d건 (신규 %d건)", len(events), len(new))
    log.info("분야별: %s", ", ".join(f"{c} {sum(c in e.tags for e in events)}" for c in cats))

    now = datetime.now()
    xlsx = export_xlsx.write(events, new, status, now, OUT / "박람회일정.xlsx", cats)
    html = export_html.write(events, new, status, now, OUT / "박람회일정.html", cats)
    log.info("저장: %s", xlsx)
    log.info("저장: %s", html)
    app = export_json.write(events, new, status, now, APP_DATA, cats)
    log.info("저장: %s", app)
    try:  # 알림 실패가 수집 결과 저장을 막지 않도록
        notify.run(json.loads(app.read_text(encoding="utf-8"))["events"], today)
    except Exception:
        log.exception("알림 처리 실패")
    save_last(events)

    failed = [k for k, v in status.items() if v.startswith("실패")]
    if failed:
        log.warning("실패한 수집기: %s", ", ".join(failed))
    return 0 if len(failed) < len(SOURCES) else 1


if __name__ == "__main__":
    sys.exit(main())
