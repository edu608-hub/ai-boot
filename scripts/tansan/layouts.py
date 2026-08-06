# -*- coding: utf-8 -*-
"""탄산오름 표준 템플릿 레지스트리 — 레이아웃·자리표시자·글자수의 단일 원천(코드).

이 파일은 `source/탄산오름_자리표시자_맵.md` 및 `source/탄산오름_표준템플릿.pptx`
실측 결과와 1:1로 대응한다. 맵 문서와 이 파일이 어긋나면 **템플릿 실측값이 우선**이며,
`python -m scripts.tansan.selfcheck` 가 그 정합을 매 실행마다 검사한다.

용어
----
- LAYOUT      : 논리 레이아웃 이름 (COVER, BULLETS, ...)
- tpl_index   : 표준 템플릿 pptx 안에서 그 레이아웃 원본이 놓인 슬라이드 인덱스(0-based)
- field       : 채울 수 있는 자리표시자. 도형의 `p:cNvPr/@name` 과 정확히 일치한다.
- FIXED       : 절대 건드리지 않는 고정 요소(로고·브랜드 태그·장식·패널·테두리)
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 필드 종류
# ---------------------------------------------------------------------------
TEXT = "text"        # 한 줄 텍스트
LINES = "lines"      # 여러 줄(불릿/멀티라인). 값은 list[str]
TABLE = "table"      # 표. 값은 list[list[str]] (0행 = 헤더)
IMGPH = "imgph"      # 이미지 자리표시자(텍스트 안내문만 교체)


class F:
    """필드 정의."""

    __slots__ = ("kind", "max_chars", "max_items", "required", "note")

    def __init__(self, kind, max_chars=None, max_items=None, required=False, note=""):
        self.kind = kind
        self.max_chars = max_chars      # 한 줄당 최대 글자수
        self.max_items = max_items      # LINES: 줄 수 / TABLE: 헤더 포함 최대 행수
        self.required = required
        self.note = note


# ---------------------------------------------------------------------------
# 고정 요소 — 삭제·수정 금지
# ---------------------------------------------------------------------------
FIXED_SHAPES = {
    "LOGO_MARK", "LOGO_MARK_EN", "LOGO_MARK_EN2",
    "COVER_LOGO", "COVER_LOGO_EN", "CLOSING_LOGO",
    "BRAND_TAG", "BRAND_TAG_EN", "BRAND_TAG_EN2",
    "COVER_RULE", "COVER_RULE_EN",
    "DECO_BUBBLE_1", "DECO_BUBBLE_2", "DECO_BUBBLE_3", "DECO_BUBBLE_4",
    "IMG_COVER_FRAME", "IMG_COVER_EN_FRAME", "IMG_SIDE_FRAME",
    "IMG_SIDE_EN_FRAME", "IMG_MAIN_FRAME",
    "BODY_PANEL", "COMPARE_L_PANEL", "COMPARE_R_PANEL",
    "STAT1_PANEL", "STAT2_PANEL", "STAT3_PANEL",
    "STEP1_PANEL", "STEP2_PANEL", "STEP3_PANEL",
    "STEP1_NUM", "STEP2_NUM", "STEP3_NUM",
}

# 표 셀 글자수 (열 인덱스 → 최대 글자수). 국문 기준.
TABLE_CELL_LIMITS_KO = {0: 12, 1: 18, 2: 18, 3: 16}
TABLE_CELL_LIMITS_EN = {0: 24, 1: 32, 2: 32, 3: 28}

# 표 행 높이(EMU) — 템플릿 실측값. 행 증감 시 graphicFrame 높이 재계산에 쓴다.
TABLE_ROW_HEIGHT_EMU = 384048


# ---------------------------------------------------------------------------
# 레이아웃 정의
# ---------------------------------------------------------------------------
LAYOUTS = {
    # 1 · COVER -------------------------------------------------------------
    "COVER": dict(
        tpl_index=0, lang="ko",
        fields={
            "COVER_DOCTYPE":  F(TEXT, 34, required=True, note="자료명"),
            "COVER_HEADLINE": F(LINES, 16, 2, required=True, note="한 행 16자 × 2행"),
            "COVER_TARGET":   F(TEXT, 30, required=True, note="상대명·제안 맥락"),
            "COVER_DATE":     F(TEXT, 30, required=True),
            "IMG_COVER":      F(IMGPH, 40, 2, note="이미지 교체 안내문 2행"),
        },
        droppable=(),
    ),
    # 2 · SECTION -----------------------------------------------------------
    "SECTION": dict(
        tpl_index=1, lang="ko",
        fields={
            "SECTION_NUM":   F(TEXT, 2, required=True, note="2자리 숫자"),
            "SECTION_TITLE": F(TEXT, 18, required=True),
            "SECTION_DESC":  F(TEXT, 46, required=True),
        },
        droppable=(),
    ),
    # 3 · BULLETS -----------------------------------------------------------
    "BULLETS": dict(
        tpl_index=2, lang="ko",
        fields={
            "TITLE":        F(TEXT, 28, required=True),
            "SUBTITLE":     F(TEXT, 58, required=True),
            "BODY_BULLETS": F(LINES, 30, 5, required=True),
            "IMG_SIDE":     F(IMGPH, 40, 2, note="선택 — 미사용 시 drop"),
            "SOURCE_NOTE":  F(TEXT, 60, required=True),
        },
        # IMG_SIDE 를 drop 하면 IMG_SIDE_FRAME 도 함께 지우고 BODY_BULLETS 폭을 넓힌다.
        droppable=("IMG_SIDE",),
        drop_companions={"IMG_SIDE": ("IMG_SIDE_FRAME",)},
        widen_on_drop={"IMG_SIDE": ("BODY_BULLETS", 10921620)},  # 11.93in → EMU
    ),
    # 4 · TABLE -------------------------------------------------------------
    "TABLE": dict(
        tpl_index=3, lang="ko",
        fields={
            "TITLE":       F(TEXT, 28, required=True),
            "SUBTITLE":    F(TEXT, 58, required=True),
            "SPEC_TABLE":  F(TABLE, None, 8, required=True, note="열 4 고정 · 헤더 포함 8행 이내"),
            "SOURCE_NOTE": F(TEXT, 60, required=True),
        },
        droppable=(),
        table_cols=4, table_cell_limits=TABLE_CELL_LIMITS_KO,
    ),
    # 5 · IMAGE -------------------------------------------------------------
    "IMAGE": dict(
        tpl_index=4, lang="ko",
        fields={
            "TITLE":       F(TEXT, 28, required=True),
            "SUBTITLE":    F(TEXT, 58, required=True),
            "IMG_MAIN":    F(IMGPH, 46, 2, required=True, note="6.9 × 3.9 in 교체 안내"),
            "IMG_CAPTION": F(TEXT, 50, required=True),
            "BODY_HEAD":   F(TEXT, 16, required=True),
            "BODY_TEXT":   F(LINES, 18, 3, required=True),
            "SOURCE_NOTE": F(TEXT, 60, required=True),
        },
        droppable=(),
    ),
    # 6 · COMPARE -----------------------------------------------------------
    "COMPARE": dict(
        tpl_index=5, lang="ko",
        fields={
            "TITLE":           F(TEXT, 28, required=True),
            "SUBTITLE":        F(TEXT, 58, required=True),
            "COMPARE_L_LABEL": F(TEXT, 18, required=True),
            "COMPARE_L_BODY":  F(LINES, 22, 4, required=True),
            "COMPARE_R_LABEL": F(TEXT, 18, required=True, note="우측 = 탄산오름 고정"),
            "COMPARE_R_BODY":  F(LINES, 22, 4, required=True),
            "SOURCE_NOTE":     F(TEXT, 60, required=True),
        },
        droppable=(),
    ),
    # 7 · STATS -------------------------------------------------------------
    "STATS": dict(
        tpl_index=6, lang="ko",
        fields={
            "TITLE":       F(TEXT, 28, required=True),
            "SUBTITLE":    F(TEXT, 58, required=True),
            "STAT1_NUM":   F(TEXT, 5, required=True),
            "STAT1_LABEL": F(TEXT, 14, required=True),
            "STAT1_DESC":  F(LINES, 20, 2, required=True),
            "STAT2_NUM":   F(TEXT, 5, required=True),
            "STAT2_LABEL": F(TEXT, 14, required=True),
            "STAT2_DESC":  F(LINES, 20, 2, required=True),
            "STAT3_NUM":   F(TEXT, 5, required=True),
            "STAT3_LABEL": F(TEXT, 14, required=True),
            "STAT3_DESC":  F(LINES, 20, 2, required=True),
            "SOURCE_NOTE": F(TEXT, 60, required=True),
        },
        droppable=(),
        # 출처 확인된 수치가 3개 모두 없으면 이 레이아웃을 쓰지 않는다(검증기가 강제).
        forbid_placeholder_fields=("STAT1_NUM", "STAT2_NUM", "STAT3_NUM"),
    ),
    # 8 · CLOSING -----------------------------------------------------------
    "CLOSING": dict(
        tpl_index=7, lang="ko",
        fields={
            "CLOSING_HEADLINE": F(TEXT, 20, required=True),
            "STEP1_TEXT":       F(TEXT, 14, required=True),
            "STEP2_TEXT":       F(TEXT, 14, required=True),
            "STEP3_TEXT":       F(TEXT, 14, required=True),
            "CONTACT_INFO":     F(TEXT, 60, required=True),
        },
        droppable=(),
    ),
    # 9 · COVER_EN ----------------------------------------------------------
    "COVER_EN": dict(
        tpl_index=8, lang="en",
        fields={
            "COVER_DOCTYPE_EN":  F(TEXT, 60, required=True),
            "COVER_HEADLINE_EN": F(LINES, 26, 2, required=True),
            "COVER_TARGET_EN":   F(TEXT, 60, required=True),
            "COVER_DATE_EN":     F(TEXT, 60, required=True),
            "IMG_COVER_EN":      F(IMGPH, 60, 2),
        },
        droppable=(),
    ),
    # 10 · BULLETS_EN -------------------------------------------------------
    "BULLETS_EN": dict(
        tpl_index=9, lang="en",
        fields={
            "TITLE_EN":         F(TEXT, 56, required=True),
            "SUBTITLE_EN":      F(TEXT, 110, required=True),
            "BODY_BULLETS_EN":  F(LINES, 60, 5, required=True),
            "IMG_SIDE_EN":      F(IMGPH, 60, 2, note="선택 — 미사용 시 drop"),
            "SOURCE_NOTE_EN":   F(TEXT, 110, required=True),
        },
        droppable=("IMG_SIDE_EN",),
        drop_companions={"IMG_SIDE_EN": ("IMG_SIDE_EN_FRAME",)},
        widen_on_drop={"IMG_SIDE_EN": ("BODY_BULLETS_EN", 10921620)},
    ),
    # 11 · TABLE_EN ---------------------------------------------------------
    "TABLE_EN": dict(
        tpl_index=10, lang="en",
        fields={
            "TITLE_EN2":        F(TEXT, 56, required=True),
            "SUBTITLE_EN2":     F(TEXT, 110, required=True),
            "SPEC_TABLE_EN":    F(TABLE, None, 8, required=True),
            "SOURCE_NOTE_EN2":  F(TEXT, 110, required=True),
        },
        droppable=(),
        table_cols=4, table_cell_limits=TABLE_CELL_LIMITS_EN,
    ),
}

KO_LAYOUTS = tuple(k for k, v in LAYOUTS.items() if v["lang"] == "ko")
EN_LAYOUTS = tuple(k for k, v in LAYOUTS.items() if v["lang"] == "en")


# ---------------------------------------------------------------------------
# 자료 종류별 조립 계획 (spec/deck-plans.md 와 1:1)
#
#   section_id : spec 출력형식의 "논리 슬라이드 번호". 물리 장수와 무관하게 고정된다.
#                체크리스트의 "B2B 제안서 3·6·7번 슬라이드" 판정은 section_id
#                (B3_FIT / B6_SCENARIO / B7_SUPPLY) 로 한다.
#   custom     : 상대 유형별로 반드시 달라져야 하는 슬라이드
#   alt        : 허용되는 대체 레이아웃(근거 부족 시). 없으면 대체 불가.
# ---------------------------------------------------------------------------
def _s(section_id, layout, title, custom=False, alt=None):
    return dict(section_id=section_id, layout=layout, title=title,
                custom=custom, alt=tuple(alt or ()))


DECK_PLANS = {
    # ---------------- 회사소개서 (국문 12장 / 규격 10~14) --------------------
    ("회사소개서", "ko"): [
        _s("C1_COVER",     "COVER",   "표지"),
        _s("C2_KEYMSG",    "BULLETS", "핵심 메시지 요약"),
        _s("C2S_SEC1",     "SECTION", "간지 01 — 회사와 원료"),
        _s("C3_COMPANY",   "BULLETS", "회사 개요"),
        _s("C4_LAVA",      "IMAGE",   "원료: 제주 용암해수"),
        _s("C5_TECH",      "IMAGE",   "자체 탄산화 기술"),
        _s("C6_FLAVOR",    "IMAGE",   "천연 향료"),
        _s("C6S_SEC2",     "SECTION", "간지 02 — 생산·품질·제품"),
        _s("C7_PRODUCTION","BULLETS", "생산 역량"),
        _s("C8_CERT",      "TABLE",   "인증·품질관리"),
        _s("C9_LINEUP",    "TABLE",   "제품 라인업 요약"),
        _s("C10_NEXT",     "CLOSING", "거래 문의·넥스트 스텝"),
    ],
    # ---------------- 제품소개서 (국문 12장 / 규격 10~14) --------------------
    ("제품소개서", "ko"): [
        _s("P1_COVER",   "COVER",   "표지"),
        _s("P2_KEYMSG",  "BULLETS", "핵심 메시지 요약"),
        _s("P2S_SEC1",   "SECTION", "간지 01 — 제품"),
        _s("P3_LINEUP",  "BULLETS", "라인업 개요"),
        _s("P4_SPEC",    "TABLE",   "제품별 스펙표"),
        _s("P5_FLAVOR",  "IMAGE",   "향 라인업"),
        _s("P6_PACKAGE", "IMAGE",   "패키지 사양"),
        _s("P6S_SEC2",   "SECTION", "간지 02 — 공급·취급"),
        _s("P7_PALLET",  "TABLE",   "케이스/팔레트 단위"),
        _s("P8_CERT",    "TABLE",   "인증 현황"),
        _s("P9_HANDLING","BULLETS", "취급·진열 안내"),
        _s("P10_CONTACT","CLOSING", "문의"),
    ],
    # ---------------- B2B 제안서 (국문 13장 / 규격 12~18) --------------------
    ("B2B제안서", "ko"): [
        _s("B1_COVER",    "COVER",   "표지(상대 유형·맥락 명시)"),
        _s("B2_KEYMSG",   "BULLETS", "핵심 메시지 요약"),
        _s("B2S_SEC1",    "SECTION", "간지 01 — 왜 지금 탄산오름인가"),
        _s("B3_FIT",      "BULLETS", "상대 맞춤 도입 근거", custom=True),
        _s("B4_DIFF",     "COMPARE", "브랜드 차별성 3요소"),
        _s("B4S_EVIDENCE","IMAGE",   "차별성 근거"),
        _s("B5_PRODUCTS", "TABLE",   "제안 제품 구성"),
        _s("B5S_SEC2",    "SECTION", "간지 02 — 도입 실행"),
        _s("B6_SCENARIO", "IMAGE",   "상대 맞춤 활용 시나리오", custom=True),
        _s("B7_SUPPLY",   "TABLE",   "공급 조건 프레임(MOQ·리드타임·물류)", custom=True),
        _s("B7S_QUALITY", "STATS",   "품질 근거 지표", alt=["BULLETS"]),
        _s("B8_EFFECT",   "BULLETS", "기대 효과"),
        _s("B9_NEXT",     "CLOSING", "넥스트 스텝"),
    ],
    # ---------------- 해외 바이어 = 영문. 영문 레이아웃 3종만 사용 -----------
    ("회사소개서", "en"): [
        _s("C1_COVER",     "COVER_EN",   "Cover"),
        _s("C2_KEYMSG",    "BULLETS_EN", "Key messages"),
        _s("C3_COMPANY",   "BULLETS_EN", "Company overview"),
        _s("C4_LAVA",      "BULLETS_EN", "Raw water: Jeju lava seawater"),
        _s("C5_TECH",      "BULLETS_EN", "In-house carbonation technology"),
        _s("C6_FLAVOR",    "BULLETS_EN", "Natural flavour"),
        _s("C7_PRODUCTION","BULLETS_EN", "Production capability"),
        _s("C8_CERT",      "TABLE_EN",   "Certifications and quality"),
        _s("C9_LINEUP",    "TABLE_EN",   "Product lineup"),
        _s("C9S_IP",       "TABLE_EN",   "Intellectual property"),
        _s("C9S_TRACK",    "BULLETS_EN", "Track record"),
        _s("C10_NEXT",     "BULLETS_EN", "Next steps"),
    ],
    ("제품소개서", "en"): [
        _s("P1_COVER",   "COVER_EN",   "Cover"),
        _s("P2_KEYMSG",  "BULLETS_EN", "Key messages"),
        _s("P3_LINEUP",  "BULLETS_EN", "Lineup overview"),
        _s("P4_SPEC",    "TABLE_EN",   "Product specifications"),
        _s("P5_FLAVOR",  "BULLETS_EN", "Flavour lineup"),
        _s("P6_PACKAGE", "TABLE_EN",   "Package specifications"),
        _s("P7_PALLET",  "TABLE_EN",   "Case and pallet units"),
        _s("P8_CERT",    "TABLE_EN",   "Certification status"),
        _s("P9_HANDLING","BULLETS_EN", "Handling and display"),
        _s("P9S_EXPORT", "BULLETS_EN", "Export terms - framework only"),
        _s("P9S_OPEN",   "TABLE_EN",   "Open items to be confirmed"),
        _s("P10_CONTACT","BULLETS_EN", "Contact and next steps"),
    ],
    ("B2B제안서", "en"): [
        _s("B1_COVER",    "COVER_EN",   "Cover"),
        _s("B2_KEYMSG",   "BULLETS_EN", "Key messages"),
        _s("B3_FIT",      "BULLETS_EN", "Why Tansan Oreum fits you", custom=True),
        _s("B4_DIFF",     "TABLE_EN",   "Three differentiators"),
        _s("B4S_EVIDENCE","BULLETS_EN", "Evidence behind the differentiators"),
        _s("B5_PRODUCTS", "TABLE_EN",   "Proposed product composition"),
        _s("B6_SCENARIO", "BULLETS_EN", "Usage scenario for your operation", custom=True),
        _s("B7_SUPPLY",   "TABLE_EN",   "Supply terms framework", custom=True),
        _s("B7S_QUALITY", "BULLETS_EN", "Quality evidence"),
        _s("B7S_EXPORT",  "TABLE_EN",   "Export certification status"),
        _s("B8_EFFECT",   "BULLETS_EN", "Expected effect"),
        _s("B8S_OPEN",    "TABLE_EN",   "Open items to be confirmed"),
        _s("B9_NEXT",     "BULLETS_EN", "Next steps"),
    ],
}

# 자료 종류별 허용 장수 (spec 출력형식 "분량")
DECK_RANGE = {
    "회사소개서": (10, 14),
    "제품소개서": (10, 14),
    "B2B제안서": (12, 18),
}

DOC_TYPES = ("회사소개서", "제품소개서", "B2B제안서")

# 상대 유형 → 언어
COUNTERPART_TYPES = ("국내 유통사", "호텔", "레스토랑·바", "해외 바이어")
EN_COUNTERPART = "해외 바이어"

# B2B 제안서에서 상대 유형별로 반드시 서로 달라야 하는 논리 슬라이드
B2B_CUSTOM_SECTIONS = ("B3_FIT", "B6_SCENARIO", "B7_SUPPLY")


def lang_for(counterpart_type: str) -> str:
    return "en" if counterpart_type == EN_COUNTERPART else "ko"


def plan_for(doc_type: str, lang: str):
    key = (doc_type, lang)
    if key not in DECK_PLANS:
        raise KeyError("조립 계획 없음: %r" % (key,))
    return DECK_PLANS[key]


def layout_of(name: str):
    if name not in LAYOUTS:
        raise KeyError("템플릿에 없는 레이아웃: %s" % name)
    return LAYOUTS[name]


# ---------------------------------------------------------------------------
# 금칙 어휘 — 투자유치 고유 항목 (spec 제약 [일관성])
# ---------------------------------------------------------------------------
BANNED_TERMS = [
    "TAM", "SAM", "SOM",
    "투자금 사용계획", "투자금사용계획", "자금 사용계획",
    "지분구조", "지분 구조", "캡테이블", "cap table",
    "밸류에이션", "valuation", "기업가치",
    "Exit 전략", "엑시트", "exit strategy",
    "시리즈A", "시리즈 A", "시리즈B", "시리즈 B",
    "IR 자료", "투자유치", "투자 유치", "투자제안", "투자 제안",
    "시장규모", "시장 규모", "연평균 성장률", "CAGR",
    "매출 목표", "매출목표",
]

# 추정·가정 표현 금지 (spec 제약 [사실])
BANNED_ESTIMATE_PATTERNS = [
    "업계 평균", "업계평균", "추정치", "추정 값", "추정값",
    "가정:", "(가정)", "[가정]", "가정하면",
    "유사 사례 기준", "예상 매출", "예상 수익", "로 추산",
]

# 팩트시트가 [확인 필요]로 남긴 값 — 슬라이드에서 구체값으로 채우면 안 되는 항목
MUST_STAY_UNKNOWN = {
    "HACCP": "HACCP 보유 여부",
    "MOQ": "MOQ",
    "리드타임": "리드타임",
    "B2B 공급가": "B2B 공급가",
    "유통기한": "유통기한",
    "보관 조건": "보관 조건",
    "열량": "열량",
    "당류": "당류",
    "나트륨": "나트륨",
    "팔레트": "팔레트 적재 사양",
    "Incoterms": "Incoterms",
    "결제 조건": "결제 조건",
    "월 생산능력": "월 생산능력",
}

UNKNOWN_TOKEN_KO = "[확인 필요"
UNKNOWN_TOKEN_EN = "[To be confirmed"


def unknown_token(lang: str) -> str:
    return UNKNOWN_TOKEN_EN if lang == "en" else UNKNOWN_TOKEN_KO
