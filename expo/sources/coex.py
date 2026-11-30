"""코엑스 (서울 삼성동) - https://www.coex.co.kr/event/full-schedules/"""
from datetime import date

from bs4 import BeautifulSoup

from ..models import Event, parse_dates
from ._http import get

NAME = "코엑스"
URL = "https://www.coex.co.kr/event/full-schedules/"


def fetch(start: date, end: date) -> list[Event]:
    events: list[Event] = []
    for page in range(1, 60):
        r = get(URL, params={
            "var_page": page,
            "search_start_date": start.strftime("%Y.%m.%d"),
            "search_end_date": end.strftime("%Y.%m.%d"),
            "list_type": "LIST",
        })
        soup = BeautifulSoup(r.text, "html.parser")
        sec = soup.select_one("#EXHIBITIONS_LIST_TYPE_SECTION") or soup
        items = sec.select("li.BlogPost-item")
        if not items:
            break
        for li in items:
            a = li.select_one("a.BlogEventItem-link")
            inner = li.select("div.BlogEventItemCont-inner")[-1]
            cate = inner.select_one(".BlogEventItemCont-cate").get_text(strip=True)
            if cate.lower() != "exhibition":
                continue  # 컨벤션/팝업/이벤트 제외
            title = inner.select_one(".BlogEventItemCont-tit").get_text(strip=True)
            dates = parse_dates(inner.select_one(".BlogEventItemCont-date").get_text())
            if not dates:
                continue
            hall_el = inner.select_one(".BlogEventItemCont-hall")
            url = a["href"].split("?")[0] if a else ""
            events.append(Event(title, dates[0], dates[1], NAME, "서울",
                                hall=hall_el.get_text(strip=True) if hall_el else "",
                                url=url, source=NAME))
        if not soup.select_one("a.PagingNextButton-link") or \
                f"var_page={page + 1}&" not in r.text:
            break
    return events
