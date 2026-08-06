# -*- coding: utf-8 -*-
"""`source/탄산오름_제품팩트시트.md` 읽기 — 사실값의 단일 원천.

챗봇도, 검증기도 사실은 여기서만 가져온다. 이 모듈은 팩트시트를 **해석하지 않고
그대로 읽어** 다음 세 가지만 제공한다.

1. `known_values()`   — 출처가 있는 값 (항목 → (값, 출처))
2. `unknown_items()`  — `[확인 필요]` 로 남은 항목명
3. `partners()`       — 입점 완료·예정 거래처명 (로고 동의 확인 대상)
"""

from __future__ import annotations

import os
import re

from . import paths

UNKNOWN_RE = re.compile(r"\[확인 필요(?::\s*(?P<what>[^\]]+))?\]")
ROW_RE = re.compile(r"^\|\s*(?P<c1>[^|]*)\|\s*(?P<c2>[^|]*)\|\s*(?P<c3>[^|]*)\|\s*$")

# 원수 성분 — 완제품 성분으로 오독되면 안 되는 수치 (팩트시트 섹션 2)
RAW_WATER_NUMBERS = ("1216", "321", "12990")
RAW_WATER_MARKERS_KO = ("원수", "RO영수", "원수 기준")
RAW_WATER_MARKERS_EN = ("raw water", "source water")

# 투자유치 자료에만 남길 수치 (팩트시트 섹션 8) — B2B 산출물 등장 금지
INVESTOR_ONLY_NUMBERS = ("1,500억", "1500억", "150조", "1억→5억", "1억 → 5억", "에비앙 2조")

# 소재자료 p.3 시장 구분표 — 그대로 옮기면 안 되는 칸 이름
FORBIDDEN_MARKET_TABLE_CELLS = ("일반 캔", "일반캔", "가정용")


def _read(path=None) -> str:
    path = path or paths.FACTSHEET
    if not os.path.isfile(path):
        raise FileNotFoundError("팩트시트를 찾을 수 없다: %s" % path)
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def _clean(cell: str) -> str:
    """마크다운 표 셀에서 강조 표기(**, `)와 여백을 벗겨 낸다."""
    s = (cell or "").strip()
    s = s.replace("**", "").replace("`", "")
    return s.strip()


def _rows(text: str):
    for line in text.splitlines():
        m = ROW_RE.match(line.strip())
        if not m:
            continue
        c1, c2, c3 = (_clean(m.group(k)) for k in ("c1", "c2", "c3"))
        if not c1 or c1 in ("항목", "성분", "구분") or set(c1) <= set("-: "):
            continue
        yield c1, c2, c3


def known_values(path=None):
    out = {}
    for item, value, src in _rows(_read(path)):
        clean = value.strip("`").strip()
        if UNKNOWN_RE.search(clean) or not clean or clean == "—":
            continue
        out[item] = (clean, src)
    return out


def unknown_items(path=None):
    """`[확인 필요]` 로 남은 항목명 목록 (표기된 세부 항목명이 있으면 그것을 붙인다)."""
    out = []
    for item, value, _src in _rows(_read(path)):
        m = UNKNOWN_RE.search(value)
        if m:
            what = (m.group("what") or "").strip()
            out.append(item if not what else "%s (%s)" % (item, what))
    return out


def priority_map(path=None):
    """섹션 9 '확인 필요 항목 — 우선순위' 를 (항목 → 높음/보통/낮음) 으로."""
    text = _read(path)
    out = {}
    level = None
    started = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("## 9."):
            started = True
            continue
        if not started:
            continue
        if s.startswith("### 높음"):
            level = "높음"
        elif s.startswith("### 보통"):
            level = "보통"
        elif s.startswith("### 낮음"):
            level = "낮음"
        elif s.startswith("## "):
            break
        elif level and re.match(r"^\d+\.\s+", s):
            out[re.sub(r"^\d+\.\s+", "", s).strip()] = level
    return out


def partners(path=None):
    """거래처명 — 로고 사용 동의 확인이 필요한 대상."""
    names = []
    for item, value, _src in _rows(_read(path)):
        if item.startswith("입점"):
            for n in re.split(r"[,·]", value):
                n = n.strip()
                if n and n != "—":
                    names.append(n)
    return names
