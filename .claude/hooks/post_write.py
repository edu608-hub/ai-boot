# -*- coding: utf-8 -*-
"""PostToolUse(Write|Edit) — 게이트 G8. 저장 직후 자동 검증 + 상태 전이.

모델이 "다 됐다"고 말하기 전에, 기계가 먼저 본다.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as H  # noqa: E402

from scripts.tansan import layouts as L, state as ST  # noqa: E402
from scripts.tansan import factsheet as FS, rules as RULES  # noqa: E402
from scripts.tansan.validate import validate_deck  # noqa: E402

FIVE = {
    "counterpart_type": "상대 유형",
    "industry_scale": "업종·규모",
    "purpose": "제안 목적",
    "info_level": "요구 정보 수준",
    "deadline": "납기",
}


@H.guard
def main():
    data = H.read_input()
    for path in H.tool_paths(data):
        if re.match(r"^runs/[^/]+/situation\.json$", path):
            _on_situation(path)
        elif re.match(r"^runs/[^/]+/judgment\.md$", path):
            _on_judgment(path)
        elif re.match(r"^runs/[^/]+/content/.+\.json$", path):
            _on_content(path)
    H.ok()


def _on_situation(path):
    run = H.run_of(path)
    sit = H.read_json(path, None)
    if sit is None:
        H.feedback("[G8] `%s` 을 JSON 으로 읽을 수 없다. 형식을 고친다." % path)
    missing = [ko for key, ko in FIVE.items() if not str(sit.get(key) or "").strip()]
    if missing:
        H.feedback("[G8] 5요소 미확정: %s\n확정 전에는 판단표 작성이 차단된다 (게이트 G3)."
                   % ", ".join(missing))
    ctype = sit.get("counterpart_type")
    if ctype not in L.COUNTERPART_TYPES:
        H.feedback("[G8] `counterpart_type` 은 %s 중 하나여야 한다 (현재 %r)."
                   % (" / ".join(L.COUNTERPART_TYPES), ctype))
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(sit.get("date") or "")):
        H.feedback("[G8] `date` 는 YYYY-MM-DD 형식이어야 한다 (파일명 규칙에 쓰인다).")
    if not str(sit.get("counterpart_name") or "").strip():
        H.feedback("[G8] `counterpart_name` 이 비어 있다.")

    ST.set_stage("S1_SITUATION", run=run, note="5요소 확정")
    lang = L.lang_for(ctype)
    H.context(
        "PostToolUse",
        "[상태 전이] S1_SITUATION — 5요소 확정 완료.\n"
        "  상대 유형: %s → 산출 언어 **%s**\n"
        "  다음: 재구성 판단표를 채팅에 출력하고 `%s/judgment.md` 로 저장한다.\n"
        "  판단표는 4열 고정(보유 자료 항목 / 분류 / 판단 근거 / 반영 대상 파일·슬라이드)이고,\n"
        "  유지·변환·제외·추가필요 4분류가 모두 등장해야 하며,\n"
        "  250ml 프레이밍 · 소재자료 p.3 시장 구분표 · 투자유치 항목 3건은 반드시 다룬다."
        % (ctype, lang, run))


def _on_judgment(path):
    run = H.run_of(path)
    text = H.read_text(path) or ""
    problems = []
    if not re.search(r"\|.*보유 자료 항목.*\|.*분류.*\|.*근거.*\|.*슬라이드.*\|", text):
        problems.append("4열 헤더(보유 자료 항목 / 분류 / 판단 근거 / 반영 대상 파일·슬라이드)가 없다")
    for cls in ("유지", "변환", "제외", "추가필요"):
        if cls not in text:
            problems.append("분류 '%s' 가 한 번도 쓰이지 않았다" % cls)
    if not re.search(r"250\s*m[lL]", text):
        problems.append("250ml 상대별 프레이밍 판단이 없다 (팩트시트 §8)")
    if "p.3" not in text:
        problems.append("소재자료 p.3 시장 구분표 처리(변환 또는 제외) 판단이 없다")
    if not any(w in text for w in ("투자유치", "시장규모", "매출 목표", "성장률")):
        problems.append("투자유치 고유 항목 제외 판단이 없다")
    if problems:
        H.feedback("[G8] 판단표가 규격을 만족하지 않는다:\n%s\n"
                   "spec/pipeline.md §5 를 따른다. 이 상태로는 승인 절차가 성립하지 않는다."
                   % "\n".join("  - " + p for p in problems))

    ST.set_stage("S2_JUDGED", run=run, note="판단표 규격 통과")
    H.context(
        "PostToolUse",
        "[상태 전이] S2_JUDGED — 판단표가 규격을 만족한다.\n"
        "  다음: **같은 내용을 채팅에도 표로 출력**하고 담당자 승인을 요청한다.\n"
        "  승인 발화가 오면 훅이 `%s/approval.json` 을 기록한다. 모델이 만들 수 없다.\n"
        "  승인 전 콘텐츠 작성·빌드는 차단된다." % run)


def _on_content(path):
    run = H.run_of(path)
    deck = H.read_json(path, None)
    if deck is None:
        H.feedback("[G8] `%s` 을 JSON 으로 읽을 수 없다." % path)
    errs = validate_deck(deck, source=os.path.basename(path),
                         brand=RULES.brand_messages(),
                         cprules=RULES.counterpart_rules(),
                         partners=FS.partners())
    if errs:
        head = "\n".join("  " + str(e) for e in errs[:12])
        more = "\n  … 외 %d건" % (len(errs) - 12) if len(errs) > 12 else ""
        H.feedback("[G8] 콘텐츠 검증 실패 %d건 — 이 상태로는 빌드되지 않는다.\n%s%s\n"
                   "규칙은 spec/content-schema.md §5 를 본다."
                   % (len(errs), head, more))

    ready = [d for d in L.DOC_TYPES
             if os.path.isfile(os.path.join(H.PROJECT_ROOT, run, "content", d + ".json"))]
    if len(ready) < 3:
        H.context("PostToolUse", "[검증 통과] `%s` OK. 남은 자료: %s"
                   % (os.path.basename(path),
                      ", ".join(d for d in L.DOC_TYPES if d not in ready)))

    ST.set_stage("S4_CONTENT", run=run, note="콘텐츠 3종 검증 통과")
    H.context(
        "PostToolUse",
        "[상태 전이] S4_CONTENT — 3종 콘텐츠가 모두 검증을 통과했다.\n"
        "  다음: `python -m scripts.build_all --run %s`\n"
        "  빌드는 검증 → 임시 생성 → 무결성 검증 → 원자적 이동 순으로만 진행된다." % run)


main()
