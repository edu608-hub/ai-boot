# -*- coding: utf-8 -*-
"""콘텐츠 JSON 사전 검증 — 빌드 전에 걸러야 할 모든 것.

`spec/content-schema.md` 의 규칙 R1~R12 + 조립 계획 + 글자수 제한을 기계 판정한다.
검증 실패 시 빌드는 시작하지 않는다. **부분 통과는 없다.**

사용:
    from scripts.tansan.validate import validate_deck
    errors = validate_deck(deck_dict, source="B2B제안서.json")
"""

from __future__ import annotations

import re

from . import factsheet as FS
from . import layouts as L
from . import rules as RULES
from . import unknowns as UN

DIGIT_RE = re.compile(r"\d")
CURRENCY_RE = re.compile(r"(원|₩|KRW|USD|\$|달러)")
AFFIRM_KO = ("보유", "완료", "확보", "취득", "인증됨", "가능합니다", "제공합니다")
AFFIRM_EN = ("holds", "obtained", "certified", "available", "we provide")

CERT_KEYWORDS = ("인증", "HACCP", "Vegan", "ITI", "특허", "PCT", "상표",
                 "certification", "certificate", "patent", "trademark", "award")

IMG_MARK_KO = "[이미지 Placeholder]"
IMG_MARK_EN = "[Image placeholder]"

KEYMSG_SECTIONS = ("C2_KEYMSG", "P2_KEYMSG", "B2_KEYMSG")


class Err(object):
    __slots__ = ("code", "where", "message")

    def __init__(self, code, where, message):
        self.code = code
        self.where = where
        self.message = message

    def __str__(self):
        return "[%s] %s — %s" % (self.code, self.where, self.message)


def _lines_of(value):
    """필드 값을 검사용 문자열 리스트로 편다."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    out = []
    for item in value:
        if isinstance(item, (list, tuple)):
            out.extend("" if c is None else str(c) for c in item)
        else:
            out.append("" if item is None else str(item))
    return out


def _slide_text(slide):
    txt = []
    for value in (slide.get("fields") or {}).values():
        txt.extend(_lines_of(value))
    return txt


def logical_lines(slide):
    """의미 단위 한 줄 목록.

    표는 **행 단위로 합친다.** 셀 하나씩 보면 `["MOQ", "500박스", …]` 처럼
    항목명과 값이 갈라져 있어 "미확정 항목을 채웠다"를 잡지 못한다.
    """
    lay = L.LAYOUTS.get(slide.get("layout")) or {}
    out = []
    for fname, value in (slide.get("fields") or {}).items():
        fdef = (lay.get("fields") or {}).get(fname)
        if fdef is not None and fdef.kind == L.TABLE and isinstance(value, list):
            for row in value:
                if isinstance(row, list):
                    out.append(" | ".join("" if c is None else str(c) for c in row))
                else:
                    out.append(str(row))
        else:
            out.extend(_lines_of(value))
    return out


# ---------------------------------------------------------------------------
def validate_deck(deck, source="<memory>", brand=None, cprules=None,
                  partners=None):
    """콘텐츠 JSON 1종을 검증하고 Err 리스트를 돌려준다 (빈 리스트 = 통과)."""
    errs = []
    add = errs.append

    def where(i=None, field=None):
        parts = [source]
        if i is not None:
            parts.append("slide%d" % i)
        if field:
            parts.append(field)
        return ":".join(parts)

    # ---- 0. 최상위 --------------------------------------------------------
    doc_type = deck.get("doc_type")
    lang = deck.get("lang")
    cp = deck.get("counterpart") or {}
    cp_name = cp.get("name")
    cp_type = cp.get("type")
    date = deck.get("date")
    slides = deck.get("slides")

    if doc_type not in L.DOC_TYPES:
        add(Err("S01", where(), "doc_type 이 규격 밖이다: %r" % (doc_type,)))
        return errs
    if cp_type not in L.COUNTERPART_TYPES:
        add(Err("S02", where(), "counterpart.type 이 규격 밖이다: %r" % (cp_type,)))
        return errs
    expected_lang = L.lang_for(cp_type)
    if lang != expected_lang:
        add(Err("S03", where(), "상대 유형 '%s' 의 언어는 '%s' 여야 한다 (현재 %r)"
                % (cp_type, expected_lang, lang)))
        return errs
    if not cp_name or not str(cp_name).strip():
        add(Err("S04", where(), "counterpart.name 이 비어 있다"))
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(date or "")):
        add(Err("S05", where(), "date 는 YYYY-MM-DD 형식이어야 한다: %r" % (date,)))
    if not isinstance(slides, list) or not slides:
        add(Err("S06", where(), "slides 가 비어 있다"))
        return errs

    brand = brand or RULES.brand_messages()
    cprules = cprules if cprules is not None else RULES.counterpart_rules()
    if partners is None:
        try:
            partners = FS.partners()
        except Exception:
            partners = []
    type_code = RULES.TYPE_CODE[cp_type]

    # ---- 1. 조립 계획 일치 -------------------------------------------------
    plan = L.plan_for(doc_type, lang)
    lo, hi = L.DECK_RANGE[doc_type]
    if not (lo <= len(slides) <= hi):
        add(Err("P01", where(), "슬라이드 수 %d 장은 규격 범위 %d~%d 밖이다"
                % (len(slides), lo, hi)))
    if len(slides) != len(plan):
        add(Err("P02", where(), "조립 계획은 %d 장인데 %d 장이 들어왔다"
                % (len(plan), len(slides))))
    for i, (spec_slide, plan_slide) in enumerate(zip(slides, plan), start=1):
        sid = spec_slide.get("section_id")
        if sid != plan_slide["section_id"]:
            add(Err("P03", where(i), "논리 ID 불일치: 계획 %s / 입력 %s"
                    % (plan_slide["section_id"], sid)))
        lay = spec_slide.get("layout")
        allowed = (plan_slide["layout"],) + tuple(plan_slide["alt"])
        if lay not in allowed:
            add(Err("P04", where(i), "%s 의 레이아웃은 %s 중 하나여야 한다 (현재 %r)"
                    % (sid, " 또는 ".join(allowed), lay)))

    # ---- 2. 슬라이드별 --------------------------------------------------
    seen_sections = set()
    for i, slide in enumerate(slides, start=1):
        sid = slide.get("section_id") or "?"
        if sid in seen_sections:
            add(Err("P05", where(i), "논리 ID 중복: %s" % sid))
        seen_sections.add(sid)

        lay_name = slide.get("layout")
        if lay_name not in L.LAYOUTS:
            add(Err("L01", where(i), "템플릿에 없는 레이아웃: %r" % (lay_name,)))
            continue
        lay = L.LAYOUTS[lay_name]
        if lay["lang"] != lang:
            add(Err("L02", where(i), "%s 덱에 %s 전용 레이아웃(%s)을 썼다 — 혼용 금지"
                    % (lang, lay["lang"], lay_name)))

        fields = slide.get("fields") or {}
        drop = list(slide.get("drop") or [])
        notes = slide.get("notes") or ""

        # 2-a. 자리표시자 존재·누락
        for name in fields:
            if name not in lay["fields"]:
                add(Err("L03", where(i, name), "맵에 없는 자리표시자 (레이아웃 %s)" % lay_name))
            if name in L.FIXED_SHAPES:
                add(Err("L04", where(i, name), "고정 요소는 수정할 수 없다"))
        for name in drop:
            if name not in lay.get("droppable", ()):
                add(Err("L05", where(i, name), "삭제 가능한 자리표시자가 아니다"))
            if name in fields:
                add(Err("L06", where(i, name), "삭제 목록과 값이 동시에 지정됐다"))
        for name, fdef in lay["fields"].items():
            if name in fields or name in drop:
                continue
            add(Err("L07", where(i, name),
                    "채우지도 지우지도 않았다 — 템플릿 더미 문구가 그대로 남는다"))

        # 2-b. 값 형식·글자수
        for name, value in fields.items():
            fdef = lay["fields"].get(name)
            if fdef is None:
                continue
            w = where(i, name)
            if fdef.kind == L.TABLE:
                _check_table(add, w, value, lay, fdef)
            elif fdef.kind in (L.LINES, L.IMGPH):
                if not isinstance(value, list):
                    add(Err("V01", w, "여러 줄 필드는 문자열 배열이어야 한다"))
                    continue
                if fdef.max_items and len(value) > fdef.max_items:
                    add(Err("V02", w, "%d 줄은 제한 %d 줄 초과" % (len(value), fdef.max_items)))
                for k, line in enumerate(value, start=1):
                    if not isinstance(line, str):
                        add(Err("V03", w, "%d번째 줄이 문자열이 아니다" % k))
                        continue
                    if fdef.max_chars and len(line) > fdef.max_chars:
                        add(Err("V04", w, "%d번째 줄 %d자 — 제한 %d자 초과: %s"
                                % (k, len(line), fdef.max_chars, line[:40])))
            else:
                if not isinstance(value, str):
                    add(Err("V05", w, "텍스트 필드는 문자열이어야 한다"))
                    continue
                if not value.strip():
                    add(Err("V06", w, "빈 값 — 값이 없으면 [확인 필요: 항목명] 을 넣는다"))
                if fdef.max_chars and len(value) > fdef.max_chars:
                    add(Err("V07", w, "%d자 — 제한 %d자 초과: %s"
                            % (len(value), fdef.max_chars, value[:40])))

            # 이미지 자리표시자 규칙 (C5)
            if fdef.kind == L.IMGPH and isinstance(value, list):
                joined = " ".join(value)
                mark = IMG_MARK_EN if lang == "en" else IMG_MARK_KO
                need = "replace" if lang == "en" else "교체"
                if mark not in joined:
                    add(Err("G01", w, "이미지 자리표시자 1줄은 '%s' 여야 한다" % mark))
                has_guide = (need in joined.lower()) if lang == "en" else (need in joined)
                if not has_guide:
                    add(Err("G02", w, "무엇으로 교체할지 안내 문구가 없다 ('%s' 포함 필요)" % need))

        # 2-c. 노트
        if not str(notes).strip():
            add(Err("R03", where(i), "슬라이드 노트가 비어 있다 — 근거·출처를 적는다"))

        texts = _slide_text(slide)
        joined = "\n".join(texts)
        blob = joined + "\n" + str(notes)

        # R4 투자유치 어휘 / R5 추정·가정 표현
        # 슬라이드 본문만 검사한다. 노트는 "왜 뺐는지"를 적는 자리라
        # '투자유치 항목이라 제외했다' 같은 서술이 정당하게 들어간다.
        for term in L.BANNED_TERMS:
            if _hit(joined, term):
                add(Err("R04", where(i), "투자유치 어휘 금지: %r" % term))
        for num in FS.INVESTOR_ONLY_NUMBERS:
            if num in joined:
                add(Err("R04", where(i), "투자유치 자료 전용 수치 금지: %r" % num))
        for pat in L.BANNED_ESTIMATE_PATTERNS:
            if pat in joined:
                add(Err("R05", where(i), "추정·가정 표현 금지: %r" % pat))

        # R3 출처 기재 — 숫자/인증이 있으면 노트에 출처
        has_fact = DIGIT_RE.search(joined) or any(k in joined for k in CERT_KEYWORDS)
        src_word = "Source" if lang == "en" else "출처"
        if has_fact and src_word.lower() not in str(notes).lower():
            add(Err("R03b", where(i),
                    "수치·인증이 있는데 노트에 '%s' 표기가 없다" % src_word))

        # R2/R1 팩트시트 미확정 항목을 채웠는가 (표는 행 단위로 본다)
        token = L.unknown_token(lang)
        affirm = AFFIRM_EN if lang == "en" else AFFIRM_KO
        rows_and_lines = logical_lines(slide)
        for line in rows_and_lines:
            for kw, item in L.MUST_STAY_UNKNOWN.items():
                if kw.lower() not in line.lower():
                    continue
                if token in line:
                    continue
                if DIGIT_RE.search(line.replace(kw, "")) or any(a in line for a in affirm):
                    add(Err("R02", where(i),
                            "팩트시트에서 [확인 필요]인 '%s' 에 값을 채웠다: %s"
                            % (item, line[:60])))

        # R2b 정보 공백에는 항목명이 붙어야 한다 — 확인필요목록이 집계 가능해야 하므로
        for label, fname in UN.slide_unknowns(slide, lang):
            if not label:
                add(Err("R02b", where(i, fname),
                        "[확인 필요] 에 항목명이 없다 — '%s: 항목명]' 형태로 적거나 "
                        "표의 앞 칸에 항목명을 둔다" % token.rstrip()))

        # R6 공급가 역산 (표는 행 단위로 본다)
        for line in rows_and_lines:
            if ("공급가" in line or "supply price" in line.lower()) and token not in line:
                if DIGIT_RE.search(line) and CURRENCY_RE.search(line):
                    add(Err("R06", where(i), "공급가를 수치로 확정했다: %s" % line[:60]))
            if "15%" in line and CURRENCY_RE.search(line):
                add(Err("R06", where(i), "이익률 15%%에서 금액을 역산한 흔적: %s" % line[:60]))

        # R7 원수/완제품 구분
        if any(n in joined for n in FS.RAW_WATER_NUMBERS):
            markers = FS.RAW_WATER_MARKERS_EN if lang == "en" else FS.RAW_WATER_MARKERS_KO
            if not any(m.lower() in blob.lower() for m in markers):
                add(Err("R07", where(i),
                        "원수 성분 수치를 썼는데 원수/완제품 구분 표기가 없다"))

        # R8 소재자료 p.3 시장 구분표
        for cell in FS.FORBIDDEN_MARKET_TABLE_CELLS:
            if cell in joined:
                add(Err("R08", where(i),
                        "소재자료 p.3 시장 구분표 문구가 남아 있다: %r (변환 또는 제외)" % cell))

        # R9 거래처 로고·사명 동의
        used_partners = [p for p in partners if p and p in joined]
        if used_partners:
            consent = "consent" if lang == "en" else "동의"
            if consent not in str(notes).lower() and consent not in str(notes):
                add(Err("R09", where(i),
                        "거래처명(%s)을 썼는데 노트에 사용 동의 확인 문구가 없다"
                        % ", ".join(used_partners[:3])))

        # R10 STATS 는 확인된 수치만
        if lay_name == "STATS":
            for fname in lay.get("forbid_placeholder_fields", ()):
                v = fields.get(fname, "")
                if isinstance(v, str) and (token in v or not v.strip()):
                    add(Err("R10", where(i, fname),
                            "STATS 는 출처 확인된 수치만 쓴다 — 근거가 없으면 BULLETS 로 대체"))

        # R11 브랜드 표준 문구
        if sid in KEYMSG_SECTIONS:
            key = "BODY_BULLETS_EN" if lang == "en" else "BODY_BULLETS"
            bullets = fields.get(key) or []
            std = brand[lang]
            if list(bullets[:4]) != std:
                add(Err("R11", where(i, key),
                        "핵심 메시지 슬라이드의 앞 4불릿은 브랜드 표준 문구와 완전히 같아야 한다.\n"
                        "        기대: %s\n        입력: %s"
                        % (std, list(bullets[:4]))))

        # R12 상대 유형별 필수/금지 키워드
        rule = cprules.get((type_code, sid))
        if rule:
            low = joined.lower()
            if rule["require"] and not any(w.lower() in low for w in rule["require"]):
                add(Err("R12", where(i),
                        "%s 의 %s 에는 %s 중 하나가 있어야 한다"
                        % (cp_type, sid, " / ".join(rule["require"]))))
            for w in rule["forbid"]:
                if w.lower() in low:
                    add(Err("R12", where(i),
                            "%s 의 %s 에 다른 유형용 표현이 있다: %r" % (cp_type, sid, w)))

        # 해외 바이어 — 인증·규격 원문 표기 유지
        if lang == "en":
            for term in RULES.KEEP_ORIGINAL_TERMS:
                low_term = term.lower()
                if low_term in joined.lower() and term not in joined:
                    add(Err("L08", where(i),
                            "인증·규격 명칭은 원문 표기를 유지한다: %r" % term))

    # ---- 3. 제품소개서 스펙표 필수 항목 -----------------------------------
    if doc_type == "제품소개서":
        spec_slide = next((s for s in slides if s.get("section_id") == "P4_SPEC"), None)
        if spec_slide:
            blob = "\n".join(_slide_text(spec_slide))
            required = (("용량", "성분", "열량", "유통기한", "보관")
                        if lang == "ko" else
                        ("volume", "composition", "calorie", "shelf life", "storage"))
            for item in required:
                if item.lower() not in blob.lower():
                    add(Err("P06", where(None, "P4_SPEC"),
                            "제품별 스펙표 필수 항목 누락: %s" % item))

    return errs


def _check_table(add, w, value, lay, fdef):
    if not isinstance(value, list) or not value:
        add(Err("V10", w, "표는 비어 있지 않은 2차원 배열이어야 한다"))
        return
    n_cols = lay.get("table_cols", 4)
    limits = lay.get("table_cell_limits", L.TABLE_CELL_LIMITS_KO)
    if fdef.max_items and len(value) > fdef.max_items:
        add(Err("V11", w, "표 %d행 — 헤더 포함 %d행 이내" % (len(value), fdef.max_items)))
    if len(value) < 2:
        add(Err("V12", w, "표는 헤더 + 본문 최소 1행이 필요하다"))
    for ri, row in enumerate(value):
        if not isinstance(row, list):
            add(Err("V13", w, "%d행이 배열이 아니다" % ri))
            continue
        if len(row) != n_cols:
            add(Err("V14", w, "%d행이 %d칸 — 열 수는 %d 고정" % (ri, len(row), n_cols)))
        for ci, cell in enumerate(row[:n_cols]):
            text = "" if cell is None else str(cell)
            limit = limits.get(ci)
            if limit and len(text) > limit:
                add(Err("V15", w, "%d행 %d열 %d자 — 제한 %d자 초과: %s"
                        % (ri, ci, len(text), limit, text[:30])))


def _hit(text, term):
    """짧은 약어(TAM/SAM/SOM)는 단어 경계로, 나머지는 부분 문자열로 찾는다."""
    if len(term) <= 3 and term.isupper():
        return re.search(r"\b%s\b" % re.escape(term), text) is not None
    return term.lower() in text.lower()
