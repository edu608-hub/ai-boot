# -*- coding: utf-8 -*-
"""[사용 중단 — 이력 보존용] 회사소개서 채우기 1세대 스크립트.

실행하면 `Presentation.save()` 로 저장하기 때문에 **파일이 손상된다**
(Duplicate name 경고 + PDF 변환 시 0페이지). HANDOFF §7.3 참조.

대체: `runs/<잡>/content/{자료명}.json` 작성 → `python -m scripts.build_all --run runs/<잡>`
"""
raise SystemExit(
    "scripts/gen_all.py 는 사용 중단됐다 (저장 시 파일 손상). "
    "`python -m scripts.build_all --run runs/<잡>` 을 쓴다."
)

import datetime, engine  # noqa: E402,F401  (아래는 이력 보존용 원문)

DATE_STR = datetime.date(2026, 8, 6).strftime("%Y.%m.%d")
DATE_FILE = datetime.date(2026, 8, 6).strftime("%Y%m%d")
from pptx.util import Pt
from pptx.enum.text import PP_ALIGN
INK = engine.INK; MUTED = engine.MUTED
TEAL_DEEP = engine.TEAL_DEEP; TEAL_DARK = engine.TEAL_DARK; WHITE = engine.WHITE

# =========================================================
# 1) 회사소개서 (10장): COVER(0) / SECTION(1) / BULLETS(2) / TABLE(3) /
#    IMAGE(4)x3 / TABLE(3) / BULLETS(2) / CLOSING(7)
# =========================================================
seq_ci = [0,1,2,3,4,4,4,3,2,7]
engine.build_zip(seq_ci, "z_ci.pptx")
prs = engine.Presentation("z_ci.pptx")
slides = list(prs.slides)
# slides[0]=COVER, [1]=SECTION, [2]=BULLETS(회사개요), [3]=TABLE(인증), [4]=IMAGE(용암해수),
# [5]=IMAGE(탄산화기술), [6]=IMAGE(천연향료), [7]=TABLE(라인업), [8]=BULLETS(생산역량), [9]=CLOSING

# COVER
engine.fill(slides[0], "[자료명]", "회사소개서", size=20, color=TEAL_DEEP, bold=True, align=PP_ALIGN.LEFT)
engine.fill(slides[0], "제주 용암해수로 만든\n프리미엄 미네랄 탄산수",
            "제주 용암해수로 만든\n프리미엄 미네랄 탄산수", size=28, color=INK)
engine.fill(slides[0], "[상대명 · 제안 맥락 한 줄]",
            "그랜드호텔 제주  ·  객실 200  ·  신규 입점 제안", size=18, color=TEAL_DARK)
engine.fill(slides[0], "탄산오름 | YYYY.MM.DD", f"탄산오름  |  {DATE_STR}", size=14, color=MUTED)
engine.fill(slides[0], "IMG_COVER\n제품 키비주얼 이미지 교체 지점",
            "IMG_COVER\n[이미지 Placeholder — 제품 키비주얼을 넣어 주세요]", size=12, color=MUTED)

# SECTION
engine.fill(slides[1], "01", "01", size=40, color=TEAL_DARK)
engine.fill(slides[1], "[섹션 제목]", "회사 개요", size=28, color=TEAL_DARK, bold=True)
engine.fill(slides[1], "[이 섹션에서 다루는 내용 한 줄 요약]",
            "제주 용암해수를 기반으로 한 프리미엄 미네랄 탄산수 제조사", size=14, color=MUTED)

# BULLETS(회사 개요)
engine.fill(slides[2], "[슬라이드 제목 — 한 줄 핵심 문장]",
            "제주 용암해수로 만든 프리미엄 미네랄 탄산수", size=22, color=TEAL_DARK, bold=True)
engine.fill(slides[2], "[보조 설명 한 줄]",
            "탄산오름은 용암해수·천연 향료·자체 탄산화 기술로 제품을 만듭니다", size=14, color=MUTED)
engine.bullets(slides[2], "불릿 1 — 한 줄 30자 이내로 씁니다\n불릿 2 — 최대 5개까지 넣습니다\n불릿 3 — 수치를 쓸 때는 출처를 노트에 남깁니다\n불릿 4 — 없는 값은 [확인 필요]로 표기\n불릿 5 — 마지막 항목", [
    "수원: 제주 용암해수 (소재자료 p.4)",
    "용기: 유리병 · 250ml · 1박스 12병 (담당자 확정)",
    "탄산 강도: 강 (경쟁사 대비, 소재자료 p.16)",
    "카보네이션: 4Vol 이상 (소재자료 p.11)",
    "미네랄 경도: 200 (최적 물맛 기준, 소재자료 p.16)",
], size=16)
engine.fill(slides[2], "출처: [보유 자료명 · 위치]", "출처: 소재자료 p.4, p.11, p.13, p.16", size=11, color=MUTED)
engine.remove_shape(slides[2], "IMG_SIDE\n보조 이미지 (선택)")
engine.remove_by_text(slides[2], "보조 이미지 (선택)")
engine.note(slides[2], "회사 개요 — 근거: 소재자료 p.4(수원), p.11(탄산화 기술), p.13(용량·케이스·거래처), p.16(미네랄 경도·탄산 강도). 용량 250ml·유리병·케이스 12병은 담당자 확정값.")

# TABLE(인증·품질)
engine.fill(slides[3], "[제품 스펙 · 공급 조건 등 표 제목]", "인증·품질관리 현황", size=20, color=TEAL_DARK, bold=True)
engine.fill(slides[3], "[표가 보여주는 것 한 줄]", "보유 인증·지식재산·외부평가 현황", size=14, color=MUTED)
engine.fill_table(slides[3], [
    ["구분", "항목", "상태", "출처"],
    ["인증", "용암해수 인증 (JEJU WATER CERT)", "보유", "소재자료 p.1"],
    ["인증", "Vegan 인증", "보유", "소재자료 p.1"],
    ["인증", "HACCP", "[확인 필요]", "소재자료 미언급"],
    ["지식재산", "특허 등록", "1건", "소재자료 p.12"],
    ["지식재산", "특허 출원", "3건", "소재자료 p.12"],
    ["지식재산", "PCT 출원 (수출용)", "1건", "소재자료 p.12"],
    ["지식재산", "상표 등록/출원", "등록 2·출원 2", "소재자료 p.12"],
])
engine.fill(slides[3], "출처: [보유 자료명 · 위치]", "출처: 소재자료 p.1, p.12 / HACCP: 확인 필요", size=11, color=MUTED)
engine.note(slides[3], "인증·품질관리 — HACCP은 유통사·호텔이 가장 먼저 확인하는 항목이나 소재자료에 언급이 없어 [확인 필요]로 남김. 보유 시 최우선 보완 필요. Vegan·용암해수 인증은 보유(소재자료 p.1).")

# IMAGE(용암해수)
engine.fill(slides[4], "[원료 · 기술 · 제품 등 이미지 슬라이드 제목]", "원료: 제주 용암해수", size=22, color=TEAL_DARK, bold=True)
engine.fill(slides[4], "[한 줄 설명]", "현무암 필터로 정화된 천연 미네랄워터", size=14, color=MUTED)
engine.fill(slides[4], "IMG_MAIN\n주요 이미지 교체 지점 (6.9 × 3.9 in)",
            "IMG_MAIN\n[이미지 Placeholder — 제주 용암해수 / 취수·여과 이미지 교체]", size=12, color=MUTED)
engine.fill(slides[4], "[이미지 캡션]", "제주 동부 한정 천연 미네랄워터 수원지", size=12, color=TEAL_DARK)
engine.fill(slides[4], "[핵심 포인트]", "희소성", size=14, color=INK, bold=True)
engine.bullets(slides[4], "설명 문장 1 — 18자 이내\n설명 문장 2\n설명 문장 3", [
    "전 세계 유일한 천연 미네랄워터 수원지(소재자료 p.4)",
    "용암해수 인증 보유 (JEJU WATER CERT, 소재자료 p.1)",
    "오염·고갈 없는 천연 자원 (소재자료 p.6)",
], size=13)
engine.fill(slides[4], "출처: [보유 자료명 · 위치]", "출처: 소재자료 p.1, p.4, p.6", size=11, color=MUTED)
engine.note(slides[4], "제주 용암해수 — 근거: 소재자료 p.1(마크·인증), p.4(수원·희소성), p.6(특성). 원수 성분 분석표(p.7)는 원수 기준이며 완제품이 아님. 완제품 경도는 200(소재자료 p.16).")

# IMAGE(탄산화 기술)
engine.fill(slides[5], "[원료 · 기술 · 제품 등 이미지 슬라이드 제목]", "자체 탄산화 기술", size=22, color=TEAL_DARK, bold=True)
engine.fill(slides[5], "[한 줄 설명]", "감각적 탄산화 알고리즘 고정 기술", size=14, color=MUTED)
engine.fill(slides[5], "IMG_MAIN\n주요 이미지 교체 지점 (6.9 × 3.9 in)",
            "IMG_MAIN\n[이미지 Placeholder — 탄산화 기술 개념도/공정 이미지 교체]", size=12, color=MUTED)
engine.fill(slides[5], "[이미지 캡션]", "Mg + CO2 결합으로 강한 청량감 구현", size=12, color=TEAL_DARK)
engine.fill(slides[5], "[핵심 포인트]", "차별 기술", size=14, color=INK, bold=True)
engine.bullets(slides[5], "설명 문장 1 — 18자 이내\n설명 문장 2\n설명 문장 3", [
    "감각적 탄산화 알고리즘 고정 기술(소재자료 p.8~10)",
    "Mg(통각)+CO2(통각) 결합으로 강한 청량감(소재자료 p.7)",
    "HLB 자회사로부터 4Vol 이상 기술 이전(소재자료 p.11)",
], size=13)
engine.fill(slides[5], "출처: [보유 자료명 · 위치]", "출처: 소재자료 p.7, p.8~10, p.11", size=11, color=MUTED)
engine.note(slides[5], "탄산화 기술 — 근거: 소재자료 p.7(원리), p.8~10(기술), p.11(기술 이전·공동 R&D). 제주대학교 R&D 협약은 2024.09.02(소재자료 p.11).")

# IMAGE(천연 향료)
engine.fill(slides[6], "[원료 · 기술 · 제품 등 이미지 슬라이드 제목]", "천연 향료", size=22, color=TEAL_DARK, bold=True)
engine.fill(slides[6], "[한 줄 설명]", "합성 아닌 천연 향료 기반 라인업", size=14, color=MUTED)
engine.fill(slides[6], "IMG_MAIN\n주요 이미지 교체 지점 (6.9 × 3.9 in)",
            "IMG_MAIN\n[이미지 Placeholder — 천연 향료 원료/제품 이미지 교체]", size=12, color=MUTED)
engine.fill(slides[6], "[이미지 캡션]", "천연 향료 기반 제품 라인업", size=12, color=TEAL_DARK)
engine.fill(slides[6], "[핵심 포인트]", "향 라인업", size=14, color=INK, bold=True)
engine.bullets(slides[6], "설명 문장 1 — 18자 이내\n설명 문장 2\n설명 문장 3", [
    "천연 향료 기반 라인업 (보유 자료 기준)",
    "향 라인업 정확한 종류·제품명은 확인 필요",
    "시트러스·베리 선호는 조사 결과일 뿐 라인업 아님(소재자료 p.14)",
], size=13)
engine.fill(slides[6], "출처: [보유 자료명 · 위치]", "출처: 소재자료 p.14(선호도 조사) / 향 라인업: 확인 필요", size=11, color=MUTED)
engine.note(slides[6], "천연 향료 — 시트러스 계열(청귤·유자)과 베리류 선호는 소비자 조사 결과(p.14)일 뿐 실제 라인업이 아님. 향 라인업 정확한 종류·제품명은 담당자 확인 필요.")

# TABLE(라인업 요약)
engine.fill(slides[7], "[제품 스펙 · 공급 조건 등 표 제목]", "제품 라인업 요약", size=20, color=TEAL_DARK, bold=True)
engine.fill(slides[7], "[표가 보여주는 것 한 줄]", "250ml 유리병 기준 주요 제품 정보", size=14, color=MUTED)
engine.fill_table(slides[7], [
    ["구분", "항목", "값", "비고"],
    ["기본", "브랜드명", "탄산오름 / Tansan Oreum", "로고 가이드"],
    ["기본", "용량", "250ml", "담당자 확정"],
    ["기본", "용기", "유리병 (고정)", "담당자 확정"],
    ["기본", "케이스", "1박스 = 12병", "소재자료 p.13"],
    ["품질", "미네랄 경도", "200", "소재자료 p.16"],
    ["품질", "탄산 강도", "강 (경쟁사 대비)", "소재자료 p.16"],
    ["향", "향 라인업", "[확인 필요]", "정확한 종류·제품명 확인 필요"],
])
engine.fill(slides[7], "출처: [보유 자료명 · 위치]", "출처: 소재자료 p.13, p.16 / 향 라인업: 확인 필요", size=11, color=MUTED)
engine.note(slides[7], "제품 라인업 요약 — 용량 250ml·유리병·케이스 12병은 담당자 확정/소재자료 p.13 기준. 향 라인업은 정확한 종류·제품명이 확인 필요이며, 시트러스·베리 선호(p.14)는 라인업이 아님.")

# BULLETS(생산 역량)
engine.fill(slides[8], "[슬라이드 제목 — 한 줄 핵심 문장]", "생산 역량", size=22, color=TEAL_DARK, bold=True)
engine.fill(slides[8], "[보조 설명 한 줄]", "자체 탄산화 기술과 유리병 협업 기반의 생산 구조", size=14, color=MUTED)
engine.bullets(slides[8], "불릿 1 — 한 줄 30자 이내로 씁니다\n불릿 2 — 최대 5개까지 넣습니다\n불릿 3 — 수치를 쓸 때는 출처를 노트에 남깁니다\n불릿 4 — 없는 값은 [확인 필요]로 표기\n불릿 5 — 마지막 항목", [
    "핵심 기술: 감각적 탄산화 알고리즘 고정 기술 (소재자료 p.8~10)",
    "유리병: SGC솔루션과 재사용 유리병 ESG 협약 (2025.04.03, 소재자료 p.11)",
    "공동 R&D: 제주대학교 미네랄워터 R&D (2024.09.02, 소재자료 p.11)",
    "생산 설비 형태·월 생산능력: 확인 필요",
    "제주대 R&D 협력으로 기술 기반 강화 (소재자료 p.11)",
], size=16)
engine.fill(slides[8], "출처: [보유 자료명 · 위치]", "출처: 소재자료 p.8~11 / 생산 설비·월 생산능력: 확인 필요", size=11, color=MUTED)
engine.remove_shape(slides[8], "IMG_SIDE\n보조 이미지 (선택)")
engine.remove_by_text(slides[8], "보조 이미지 (선택)")
engine.note(slides[8], "생산 역량 — 확인 필요: 자사 공장 여부·OEM 여부·소재지, 월 생산능력. 확정 전이므로 빈칸 처리. 유리병 ESG 협약은 SGC솔루션(2025.04.03, 소재자료 p.11).")

# CLOSING
engine.fill(slides[9], "[마무리 한 줄 — 다음 단계 제안]", "그랜드호텔 제주 입문 제안 — 함께 검토해 주세요", size=20, color=TEAL_DARK, bold=True)
engine.fill(slides[9], "[다음 단계 1]", "1. 샘플·테이스팅 협의", size=14, color=INK)
engine.fill(slides[9], "[다음 단계 2]", "2. 공급 조건 협의 (MOQ·리드타임·물류)", size=14, color=INK)
engine.fill(slides[9], "[다음 단계 3]", "3. 입점 일정 협의 (이번 시즌 내)", size=14, color=INK)
engine.fill(slides[9], "탄산오름  |  담당 [이름]  |  [연락처]  |  [이메일]",
            "탄산오름  |  담당 [이름]  |  [연락처]  |  [이메일]", size=12, color=MUTED)
engine.note(slides[9], "마무리 — 넥스트 스텝은 담당자·경영진이 확정. MOQ·리드타임·공급가·물류는 [확인 필요]이며 공급가 역산 금지(팩트시트 섹션 7).")

prs.save("탄산오름_회사소개서_그랜드호텔제주_" + DATE_FILE + ".pptx")
print("SAVED 회사소개서 (10 slides)")
