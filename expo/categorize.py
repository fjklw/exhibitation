"""박람회 이름의 키워드로 분야를 분류한다. 규칙은 루트의 '분류키워드.txt' 에서 읽는다."""
from __future__ import annotations

import logging
import re
from pathlib import Path

from .models import Event

OTHER = "기타"
log = logging.getLogger("expo")


def load_rules(path: Path) -> list[tuple[str, list[re.Pattern], list[re.Pattern]]]:
    rules = []
    if not path.exists():
        log.warning("분류 키워드 파일 없음: %s (모두 '기타'로 분류)", path)
        return rules
    for no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            log.warning("분류키워드.txt %d번째 줄 형식 오류(= 없음): %s", no, line)
            continue
        name, kws = line.split("=", 1)
        pats, excl = [], []
        for kw in (k.strip() for k in kws.split(",")):
            neg = kw.startswith("!")  # !키워드 = 이 단어가 있으면 이 분야에서 제외
            kw = kw.lstrip("!").strip()
            if not kw:
                continue
            p = re.escape(kw)
            # 영문 키워드는 단어 경계로 매칭 (예: 'AI' 가 'PAIR' 에 걸리지 않게)
            if re.match(r"[A-Za-z]", kw):
                p = r"(?<![A-Za-z])" + p
            if re.search(r"[A-Za-z]$", kw):
                p = p + r"(?![A-Za-z])"
            (excl if neg else pats).append(re.compile(p, re.IGNORECASE))
        if pats:
            rules.append((name.strip(), pats, excl))
    return rules


def _match(text: str, pats: list[re.Pattern], excl: list[re.Pattern]) -> bool:
    return any(p.search(text) for p in pats) and not any(p.search(text) for p in excl)


def categorize(events: list[Event], path: Path) -> list[str]:
    """각 Event.tags 를 채우고, 분야 이름 순서(파일 순서 + 기타)를 돌려준다."""
    rules = load_rules(path)
    for e in events:
        e.tags = [name for name, pats, excl in rules if _match(e.name, pats, excl)] or [OTHER]
    return [r[0] for r in rules] + [OTHER]
