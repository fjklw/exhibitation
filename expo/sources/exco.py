"""엑스코 (대구) - 연간 행사 일정표 https://www.exco.co.kr/schedule/schedule_list.html"""
from datetime import date

from bs4 import BeautifulSoup

from ..models import Event, parse_dates
from ._http import get

NAME = "엑스코"
URL = "https://www.exco.co.kr/schedule/schedule_list.html"


def fetch(start: date, end: date) -> list[Event]:
    events: list[Event] = []
    for year in range(start.year, end.year + 1):
        r = get(URL, params={"syear": year})
        soup = BeautifulSoup(r.text, "html.parser")
        for tr in soup.select("tbody tr"):
            tds = tr.find_all("td")
            if len(tds) < 6:
                continue
            gubun = tds[1].get_text(" ", strip=True)
            if "전시" not in gubun:
                continue  # 컨벤션/회의, 공연/이벤트 제외
            dates = parse_dates(tds[5].get_text(" ", strip=True))
            if not dates:
                continue
            name = tds[2].get_text(" ", strip=True)
            org = tds[3].get_text(" ", strip=True).replace("\xa0", "").strip()
            events.append(Event(name, dates[0], dates[1], NAME, "대구",
                                category=f"주최: {org}" if org and org != "-" else "",
                                url=f"{URL}?syear={year}", source=NAME))
    return events
