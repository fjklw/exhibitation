"""킨텍스 (경기 고양) - 공개 일정은 약 1개월 앞까지만 제공됨."""
import re
from datetime import date

from bs4 import BeautifulSoup

from ..models import Event, parse_dates
from ._http import get

NAME = "킨텍스"
URL = "https://www.kintex.com/web/ko/event/list.do"
VIEW = "https://www.kintex.com/web/ko/event/view.do?seq={}"


def fetch(start: date, end: date) -> list[Event]:
    events: list[Event] = []
    for page in range(1, 30):
        r = get(URL, params={
            "searchType": "11",  # 전시회
            "pageIndex": page,
            "searchStartDt": start.isoformat(),
            "searchEndDt": end.isoformat(),
        })
        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select("a.btn-square-item")
        if not items:
            break
        for a in items:
            subj = a.select_one(".item-subject")
            dt = a.select_one(".item-date")
            if not subj or not dt:
                continue
            dates = parse_dates(dt.get_text())
            if not dates:
                continue
            m = re.search(r"view\.do',\s*(\d+)", a.get("href", ""))
            hall = a.select_one(".item-client")
            events.append(Event(subj.get_text(strip=True), dates[0], dates[1], NAME, "경기",
                                hall=hall.get_text(strip=True) if hall else "",
                                url=VIEW.format(m.group(1)) if m else URL, source=NAME))
        last = re.findall(r"fnPaging\('(\d+)'\)\" class=\"btn-last", r.text)
        if not last or page >= int(last[0]):
            break
    return events
