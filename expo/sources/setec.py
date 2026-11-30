"""SETEC (서울 대치동) - https://www.setec.or.kr"""
import re
from datetime import date

from bs4 import BeautifulSoup

from ..models import Event, parse_dates
from ._http import get

NAME = "SETEC"
BASE = "https://www.setec.or.kr"
URL = BASE + "/front/schedule/list.do"


def fetch(start: date, end: date) -> list[Event]:
    events: list[Event] = []
    seen_page_sig = None
    for page in range(1, 30):
        r = get(URL, params={"pageIndex": page, "searchSDate": start.isoformat(),
                             "searchEDate": end.isoformat()})
        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select("div.exhibit_list > ul > li")
        sig = tuple(li.get_text(strip=True)[:40] for li in items)
        if not items or sig == seen_page_sig:
            break
        seen_page_sig = sig
        for li in items:
            title = li.select_one(".txt strong")
            text = li.get_text(" ", strip=True)
            dates = parse_dates(text)
            if not title or not dates:
                continue
            m_place = re.search(r"장소\s*:\s*([^\n]+?)(?:$|\s{2,})", text)
            a = li.select_one("a[onclick]")
            m = re.search(r"fn_view\('(\d+)'", a.get("onclick", "")) if a else None
            events.append(Event(title.get_text(strip=True), dates[0], dates[1], NAME, "서울",
                                hall=m_place.group(1).strip() if m_place else "",
                                url=f"{BASE}/front/schedule/view.do?sIdx={m.group(1)}" if m else URL,
                                source=NAME))
        pages = [int(p) for p in re.findall(r"fn_link_page\((\d+)\)", r.text)]
        if not pages or page >= max(pages):
            break
    return events
