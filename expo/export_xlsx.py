from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .models import Event

HEAD_FILL = PatternFill("solid", fgColor="1F4E78")
HEAD_FONT = Font(color="FFFFFF", bold=True)
ONGOING_FILL = PatternFill("solid", fgColor="FFF2CC")
NEW_FILL = PatternFill("solid", fgColor="E2EFDA")
LINK_FONT = Font(color="0563C1", underline="single")
WEEK = "월화수목금토일"

COLUMNS = [("박람회명", 46), ("분야", 20), ("시작일", 13), ("종료일", 13), ("D-day", 9), ("기간", 6),
           ("전시장", 10), ("지역", 6), ("홀/장소", 18), ("비고", 22), ("링크", 10), ("출처", 10)]
LINK_COL = [c for c, _ in COLUMNS].index("링크") + 1


def _dday(e: Event, today: date) -> str:
    if e.start <= today <= e.end:
        return "진행중"
    return f"D-{(e.start - today).days}"


def _fmt(d: date) -> str:
    return f"{d:%Y-%m-%d}({WEEK[d.weekday()]})"


def _header(ws, cols) -> None:
    for i, (title, width) in enumerate(cols, 1):
        c = ws.cell(row=1, column=i, value=title)
        c.fill, c.font = HEAD_FILL, HEAD_FONT
        c.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A2"
    ws.row_dimensions[1].height = 22


def _event_sheet(ws, events: list[Event], today: date, new_keys: set[str]) -> None:
    _header(ws, COLUMNS)
    for r, e in enumerate(events, 2):
        row = [e.name, ", ".join(e.tags), _fmt(e.start), _fmt(e.end), _dday(e, today),
               f"{(e.end - e.start).days + 1}일", e.venue, e.region, e.hall, e.category,
               "바로가기" if e.url else "", ", ".join(e.sources)]
        for c, v in enumerate(row, 1):
            ws.cell(row=r, column=c, value=v)
        if e.url:
            link = ws.cell(row=r, column=LINK_COL)
            link.hyperlink, link.font = e.url, LINK_FONT
        fill = ONGOING_FILL if e.start <= today <= e.end else (NEW_FILL if e.key() in new_keys else None)
        if fill:
            for c in range(1, len(COLUMNS) + 1):
                ws.cell(row=r, column=c).fill = fill
    if events:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}{len(events) + 1}"


def _sheet_title(name: str) -> str:
    for ch in '[]:*?/\\':
        name = name.replace(ch, "·")
    return name[:31]


def _category_summary(ws, events: list[Event], cats: list[str]) -> None:
    months = sorted({f"{e.start:%Y-%m}" for e in events})
    _header(ws, [("분야", 22), ("합계", 8)] + [(m, 9) for m in months])
    r = 2
    for cat in cats:
        evs = [e for e in events if cat in e.tags]
        if not evs:
            continue
        c = ws.cell(row=r, column=1, value=cat)
        c.hyperlink, c.font = f"#'{_sheet_title(cat)}'!A1", LINK_FONT
        ws.cell(row=r, column=2, value=len(evs)).font = Font(bold=True)
        for i, m in enumerate(months, 3):
            n = sum(f"{e.start:%Y-%m}" == m for e in evs)
            ws.cell(row=r, column=i, value=n or None)
        r += 1
    ws.cell(row=r + 1, column=1, value="분야 이름을 클릭하면 해당 시트로 이동합니다. "
                                       "분류 키워드는 '분류키워드.txt' 에서 수정할 수 있습니다.")


def _summary_sheet(ws, events: list[Event], status: dict[str, str], now: datetime) -> None:
    venues = sorted({e.venue for e in events})
    months = sorted({f"{e.start:%Y-%m}" for e in events})
    cnt = Counter((f"{e.start:%Y-%m}", e.venue) for e in events)
    _header(ws, [("월", 10)] + [(v, 10) for v in venues] + [("합계", 8)])
    for r, m in enumerate(months, 2):
        ws.cell(row=r, column=1, value=m)
        for c, v in enumerate(venues, 2):
            ws.cell(row=r, column=c, value=cnt.get((m, v), 0) or None)
        ws.cell(row=r, column=len(venues) + 2, value=sum(cnt.get((m, v), 0) for v in venues)).font = Font(bold=True)

    r = len(months) + 4
    ws.cell(row=r, column=1, value="마지막 갱신").font = Font(bold=True)
    ws.cell(row=r, column=2, value=now.strftime("%Y-%m-%d %H:%M"))
    ws.cell(row=r + 1, column=1, value="수집 현황").font = Font(bold=True)
    for i, (k, v) in enumerate(status.items()):
        ws.cell(row=r + 2 + i, column=1, value=k)
        ws.cell(row=r + 2 + i, column=2, value=v)
    note = r + 3 + len(status)
    ws.cell(row=note, column=1, value="참고: 킨텍스·벡스코 등 일부 전시장은 약 1개월 앞 일정만 공개합니다. "
                                      "노란색=진행중, 초록색=지난 실행 이후 신규.")


def write(events: list[Event], new: list[Event], status: dict[str, str], now: datetime,
          path: Path, cats: list[str]) -> Path:
    today = now.date()
    new_keys = {e.key() for e in new}
    wb = Workbook()
    ws = wb.active
    ws.title = "전체일정"
    _event_sheet(ws, events, today, new_keys)
    _event_sheet(wb.create_sheet("신규"), new, today, set())
    _category_summary(wb.create_sheet("분야별요약"), events, cats)
    for cat in cats:  # 분야별 시트
        evs = [e for e in events if cat in e.tags]
        if evs:
            _event_sheet(wb.create_sheet(_sheet_title(cat)), evs, today, new_keys)
    _summary_sheet(wb.create_sheet("월별요약"), events, status, now)
    try:
        wb.save(path)
        return path
    except PermissionError:  # 엑셀에서 파일을 열어둔 경우
        alt = path.with_name(f"{path.stem}_{now:%Y%m%d_%H%M}{path.suffix}")
        wb.save(alt)
        return alt
