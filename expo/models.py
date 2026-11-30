from __future__ import annotations

import re
from dataclasses import dataclass, asdict, field
from datetime import date


@dataclass
class Event:
    name: str
    start: date
    end: date
    venue: str            # 전시장 (예: 코엑스)
    region: str           # 지역 (예: 서울)
    hall: str = ""        # 홀/세부 장소
    category: str = ""    # 분야
    url: str = ""
    source: str = ""      # 수집 출처
    sources: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)   # 분야 (키워드 분류 결과)

    def key(self) -> str:
        return f"{norm_name(self.name)}|{self.start.isoformat()}|{self.venue}"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["start"] = self.start.isoformat()
        d["end"] = self.end.isoformat()
        return d


def norm_name(name: str) -> str:
    """중복 판정용 이름 정규화: 공백/기호 제거, 소문자."""
    s = name.lower()
    s = re.sub(r"[\s\-_·.,:()\[\]<>『』「」'\"’‘“”]+", "", s)
    return s


_DATE_RE = re.compile(r"(\d{4})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})")


def parse_dates(text: str) -> tuple[date, date] | None:
    """'2026.11.25 - 2026.11.29', '2026-12-02 ~ 12-05' 같은 문자열에서 시작/종료일 추출."""
    found = [date(int(y), int(m), int(d)) for y, m, d in _DATE_RE.findall(text)]
    if not found:
        return None
    start = found[0]
    if len(found) >= 2:
        return start, found[1]
    # '2026.12.02 ~ 12.05' 처럼 종료일 연도 생략된 경우
    rest = text[_DATE_RE.search(text).end():]
    m = re.search(r"(\d{1,2})\s*[.\-/월]\s*(\d{1,2})", rest)
    if m:
        end = date(start.year, int(m.group(1)), int(m.group(2)))
        if end < start:
            end = end.replace(year=start.year + 1)
        return start, end
    return start, start
