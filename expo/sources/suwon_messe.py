"""수원메쎄 (경기 수원) - https://suwonmesse.com/event_schedule/event_list/"""
from datetime import date

from bs4 import BeautifulSoup

from ..models import Event, parse_dates
from ._http import get

NAME = "수원메쎄"
URL = "https://suwonmesse.com/event_schedule/event_list/"


def fetch(start: date, end: date) -> list[Event]:
    events: list[Event] = []
    seen = set()
    for page in range(1, 30):
        r = get(URL, params={"mod": "list", "pageid": page,
                             "kboard_option_start_date": start.isoformat(),
                             "kboard_option_end_date": end.isoformat()})
        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select("a.event-content")
        new = [a for a in items if a.get("href") not in seen]
        if not new:
            break
        for a in new:
            seen.add(a.get("href"))
            name = a.select_one(".event-name")
            dt = a.select_one(".event-date")
            dates = parse_dates(dt.get_text()) if dt else None
            if not name or not dates:
                continue
            events.append(Event(name.get_text(strip=True), dates[0], dates[1], NAME, "경기",
                                url=a["href"], source=NAME))
        if f"pageid={page + 1}" not in r.text:
            break
    return events
