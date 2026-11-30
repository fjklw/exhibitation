"""벡스코 (부산 해운대) - https://www.bexco.co.kr"""
import re
from datetime import date

from bs4 import BeautifulSoup

from ..models import Event, parse_dates
from ._http import get

NAME = "벡스코"
BASE = "https://www.bexco.co.kr"
URL = BASE + "/kor/CMS/EventScheduleMgr/list.do"


def fetch(start: date, end: date) -> list[Event]:
    events: list[Event] = []
    for page in range(1, 30):
        r = get(URL, params={
            "mCode": "MN214", "page": page, "schEvent": "001",  # 001 = 전시회
            "schStartDate": start.isoformat(), "schEndDate": end.isoformat(),
        })
        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select("div.EventList li > a")
        if not items:
            break
        for a in items:
            icon = a.select_one(".eventIcon")
            if icon and "전시" not in icon.get_text():
                continue
            subj = a.select_one(".subject")
            dt = a.select_one(".date")
            dates = parse_dates(dt.get_text()) if dt else None
            if not subj or not dates:
                continue
            place = a.select_one(".place")
            events.append(Event(subj.get_text(strip=True), dates[0], dates[1], NAME, "부산",
                                hall=place.get_text(strip=True) if place else "",
                                url=BASE + a["href"].replace("&&", "&"), source=NAME))
        pages = [int(p) for p in re.findall(r"[?&]page=(\d+)", r.text)]
        if not pages or page >= max(pages):
            break
    return events
