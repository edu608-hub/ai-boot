# -*- coding: utf-8 -*-
"""슬라이드에 남은 `[확인 필요]` 를 **항목명과 함께** 뽑아낸다.

`[확인 필요]` 만 덩그러니 있으면 확인필요목록이 "(항목 미지정)" 덩어리가 되어
쓸모가 없다. 그래서 항목명을 아래 순서로 확정한다.

1. 토큰 안에 직접 적힌 이름   — `[확인 필요: MOQ]`
2. 표라면 같은 행에서 토큰 칸 **앞**의 마지막 비어 있지 않은 칸 — `["MOQ", "[확인 필요]", …]`
3. 한 줄 텍스트라면 토큰 **앞**의 마지막 구절 — `"월 생산능력 [확인 필요]"`

셋 다 실패하면 `None` 을 돌려주고, 검증기가 이를 오류로 잡는다
(= 작성자가 `[확인 필요: 항목명]` 으로 고쳐야 한다).

`SOURCE_NOTE` 계열 필드는 근거를 적는 자리이지 정보 공백 자체가 아니므로
수집 대상에서 제외한다.
"""

from __future__ import annotations

import re

from . import layouts as L

SKIP_FIELD_PREFIXES = ("SOURCE_NOTE",)
_SPLIT = re.compile(r"[/·,:|]")
_PARTICLE = re.compile(r"(은|는|이|가|을|를|의)$")


def _token_positions(text, token):
    out = []
    start = 0
    while True:
        idx = text.find(token, start)
        if idx < 0:
            return out
        out.append(idx)
        start = idx + 1


def _inline_name(text, idx, token):
    """`[확인 필요: 이름]` 에서 이름을 뽑는다. 없으면 None."""
    end = text.find("]", idx)
    if end < 0:
        return None
    inside = text[idx + len(token):end]
    inside = inside.lstrip(": ").strip()
    return inside or None


def _prefix_name(text, idx):
    """토큰 앞의 마지막 구절을 항목명으로 삼는다."""
    prefix = text[:idx].strip()
    if not prefix:
        return None
    chunk = _SPLIT.split(prefix)[-1].strip()
    if not chunk:
        return None
    if len(chunk) > 2:
        chunk = _PARTICLE.sub("", chunk).strip()
    return chunk or None


def slide_unknowns(slide, lang="ko"):
    """[(항목명 또는 None, 필드명)] — 이 슬라이드에 남은 정보 공백."""
    token = L.unknown_token(lang)
    lay = L.LAYOUTS.get(slide.get("layout")) or {}
    found = []
    for fname, value in (slide.get("fields") or {}).items():
        if fname.startswith(SKIP_FIELD_PREFIXES):
            continue
        fdef = (lay.get("fields") or {}).get(fname)
        kind = fdef.kind if fdef else None

        if kind == L.TABLE and isinstance(value, list):
            for row in value:
                if not isinstance(row, list):
                    continue
                for ci, cell in enumerate(row):
                    text = "" if cell is None else str(cell)
                    for idx in _token_positions(text, token):
                        name = _inline_name(text, idx, token) or _prefix_name(text, idx)
                        if not name:
                            for prev in reversed(row[:ci]):
                                prev_text = ("" if prev is None else str(prev)).strip()
                                if prev_text and token not in prev_text and prev_text != "—":
                                    name = prev_text
                                    break
                        found.append((name, fname))
            continue

        lines = value if isinstance(value, list) else [value]
        for line in lines:
            text = "" if line is None else str(line)
            for idx in _token_positions(text, token):
                name = _inline_name(text, idx, token) or _prefix_name(text, idx)
                found.append((name, fname))
    return found


def deck_unknowns(deck):
    """{항목명: [(자료명, 논리ID)]} + 이름을 못 정한 자리 목록."""
    lang = deck.get("lang", "ko")
    doc = deck.get("doc_type", "?")
    named = {}
    unnamed = []
    for slide in deck.get("slides", []):
        sid = slide.get("section_id", "?")
        for name, fname in slide_unknowns(slide, lang):
            if name:
                named.setdefault(name, []).append((doc, sid))
            else:
                unnamed.append((sid, fname))
    return named, unnamed
