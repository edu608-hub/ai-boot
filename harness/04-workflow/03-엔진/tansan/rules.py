# -*- coding: utf-8 -*-
"""spec 문서에서 기계 판정 규칙을 읽어 온다.

규칙을 코드에 하드코딩하지 않는 이유: 담당자가 spec 문서를 고치면 검증도 함께
따라와야 한다. 문서와 코드가 따로 놀면 문서는 곧 거짓말이 된다.

- `spec/brand-messages.md`      → 브랜드 표준 문구 4종 (CORE/SUP1/SUP2/SUP3)
- `spec/counterpart-playbook.md` → 상대 유형별 필수/금지 키워드
"""

from __future__ import annotations

import os
import re

from . import paths

_MD_ROW = re.compile(r"^\|(?P<cells>.+)\|\s*$")
# 셀 구분자는 "이스케이프되지 않은 |" 뿐이다. 셀 안의 `\|` 는 값의 일부(대안 구분자)다.
_CELL_SPLIT = re.compile(r"(?<!\\)\|")


def _table_rows(text: str, begin_marker: str, end_marker: str):
    """<!-- MACHINE-READABLE-BEGIN: x --> ... END 사이의 마크다운 표 행을 뽑는다."""
    start = text.find(begin_marker)
    end = text.find(end_marker)
    if start < 0 or end < 0 or end < start:
        raise ValueError("기계 판독 구간을 찾을 수 없다: %s" % begin_marker)
    block = text[start + len(begin_marker):end]
    rows = []
    for line in block.splitlines():
        m = _MD_ROW.match(line.strip())
        if not m:
            continue
        cells = [c.strip() for c in _CELL_SPLIT.split(m.group("cells"))]
        if not cells or set("".join(cells)) <= set("-: "):
            continue
        rows.append(cells)
    return rows


def _read(path):
    if not os.path.isfile(path):
        raise FileNotFoundError("규격 문서를 찾을 수 없다: %s" % path)
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


# ---------------------------------------------------------------------------
# 브랜드 메시지 표준셋
# ---------------------------------------------------------------------------
BRAND_CODES = ("CORE", "SUP1", "SUP2", "SUP3")


def brand_messages(path=None):
    """{'ko': [4문구], 'en': [4문구]} — CORE→SUP1→SUP2→SUP3 순서."""
    text = _read(path or paths.BRAND_MESSAGES)
    rows = _table_rows(text,
                       "<!-- MACHINE-READABLE-BEGIN: brand-messages -->",
                       "<!-- MACHINE-READABLE-END: brand-messages -->")
    by_code = {}
    for cells in rows:
        if len(cells) < 5 or cells[0] not in BRAND_CODES:
            continue
        by_code[cells[0]] = (cells[2], cells[3])
    missing = [c for c in BRAND_CODES if c not in by_code]
    if missing:
        raise ValueError("brand-messages.md 에 표준 문구가 빠졌다: %s" % ", ".join(missing))
    return {
        "ko": [by_code[c][0] for c in BRAND_CODES],
        "en": [by_code[c][1] for c in BRAND_CODES],
    }


# ---------------------------------------------------------------------------
# 상대 유형별 규칙
# ---------------------------------------------------------------------------
TYPE_CODE = {
    "국내 유통사": "RETAIL",
    "호텔": "HOTEL",
    "레스토랑·바": "HORECA",
    "해외 바이어": "EXPORT",
}
CODE_TYPE = {v: k for k, v in TYPE_CODE.items()}

PLAYBOOK = os.path.join(paths.SPEC_DIR, "counterpart-playbook.md")


def counterpart_rules(path=None):
    """{(코드, 논리ID): {'require': [...], 'forbid': [...]}}"""
    text = _read(path or PLAYBOOK)
    rows = _table_rows(text,
                       "<!-- MACHINE-READABLE-BEGIN: counterpart-rules -->",
                       "<!-- MACHINE-READABLE-END: counterpart-rules -->")
    out = {}
    for cells in rows:
        if len(cells) < 4 or cells[0] not in CODE_TYPE:
            continue
        code, section = cells[0], cells[1]
        require = [w.strip() for w in cells[2].replace("\\|", "|").split("|") if w.strip()]
        forbid = [w.strip() for w in cells[3].replace("\\|", "|").split("|") if w.strip()]
        out[(code, section)] = {"require": require, "forbid": forbid}
    if not out:
        raise ValueError("counterpart-playbook.md 에서 규칙을 하나도 읽지 못했다")
    return out


# ---------------------------------------------------------------------------
# 원문 표기를 유지해야 하는 인증·규격 명칭 (spec 제약 L1)
# ---------------------------------------------------------------------------
KEEP_ORIGINAL_TERMS = (
    "HACCP", "PCT", "ITI Superior Taste Award", "Vegan",
    "JEJU WATER CERT", "APEC 2025", "PANTONE 2227C", "FDA", "Halal", "Incoterms",
)
