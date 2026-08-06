# -*- coding: utf-8 -*-
"""PreToolUse(Write|Edit|NotebookEdit) — 게이트 G2·G3·G4·G5·G6·G7.

문서에 "하지 마라"라고 적힌 것 중 기계로 판정 가능한 것은 여기서 실제로 막는다.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as H  # noqa: E402

from scripts.tansan import layouts as L, state as ST  # noqa: E402

FIVE = ("counterpart_type", "industry_scale", "purpose", "info_level", "deadline")

# 금칙어 검사를 적용할 경로 (하네스 코드 자체는 금칙어 목록을 담고 있으므로 제외)
SCAN_PREFIXES = ("runs/", "outputs/")


@H.guard
def main():
    data = H.read_input()
    targets = H.tool_paths(data)
    if not targets:
        H.ok()
    text = H.tool_text(data)

    for path in targets:
        low = path.lower()

        # G2 — 원천 자료 보호
        if low.startswith("source/"):
            H.deny(
                "[G2] `source/` 는 변경 금지 원천이다. 팩트시트·자리표시자 맵·표준 템플릿은 "
                "읽기만 한다.\n"
                "팩트시트를 고쳐야 한다면 담당자에게 확인을 요청하고, 챗봇이 참조하는 사본을 "
                "갱신하는 절차를 따른다 (spec/spec.md '원천 자료').")

        # 상태 파일 보호
        if low.startswith(".claude/state/"):
            H.deny("[G0] 파이프라인 상태 파일은 훅과 스크립트만 쓴다. 직접 수정할 수 없다.")

        # G7 — .pptx 직접 쓰기 금지
        if low.endswith(".pptx"):
            H.deny(
                "[G7] `.pptx` 를 직접 쓸 수 없다. 슬라이드는 반드시 빌더를 통해 만든다.\n"
                "  1) `runs/<잡>/content/{자료명}.json` 작성 (spec/content-schema.md)\n"
                "  2) `python -m scripts.build_all --run runs/<잡>`\n"
                "빌더만이 자리표시자 이름·글자수·무결성을 보장한다.")

        # outputs/ 직접 쓰기 — 확인필요목록도 빌더가 만든다
        if low.startswith("outputs/"):
            H.deny(
                "[G7] `outputs/` 산출물은 빌더가 만든다. 직접 쓰지 않는다.\n"
                "`python -m scripts.build_all --run runs/<잡>` 을 쓴다.")

        # G4 — 승인 기록은 모델이 만들 수 없다
        if re.match(r"^runs/[^/]+/approval\.json$", path):
            H.deny(
                "[G4] `approval.json` 은 담당자 승인 발화가 있을 때 훅이 기록한다. "
                "모델이 만들 수 없다.\n"
                "판단표를 채팅에 제시하고 담당자의 승인을 받아라. 승인 발화가 오면 자동으로 기록된다.")

        # G3 — 판단표는 5요소 확정 뒤에
        if re.match(r"^runs/[^/]+/judgment\.md$", path):
            run = H.run_of(path)
            sit = H.read_json(os.path.join(run, "situation.json"), {}) or {}
            missing = [k for k in FIVE if not str(sit.get(k) or "").strip()]
            if missing:
                H.deny(
                    "[G3] 제안 상황 5요소가 확정되기 전에는 판단표를 쓸 수 없다.\n"
                    "  미확정: %s\n"
                    "  먼저 `%s/situation.json` 을 완성한다 (spec/pipeline.md §4). "
                    "담당자가 '모른다'고 한 항목은 `[확인 필요: 항목명]` 으로 채우고 "
                    "`unknowns` 에 적는다. 단, `counterpart_type` 은 반드시 확정해야 한다."
                    % (", ".join(missing), run))

        # G5 — 승인 전 콘텐츠 작성 금지
        if re.match(r"^runs/[^/]+/content/.+\.json$", path):
            st = ST.load()
            if not ST.at_least("S3_APPROVED", st):
                H.deny(
                    "[G5] 담당자 승인 전에는 콘텐츠 JSON 을 쓸 수 없다. 현재 상태: %s\n"
                    "  판단표 제시 → 담당자 승인 → 콘텐츠 작성 → 빌드 순서를 건너뛰지 않는다 "
                    "(spec/spec.md 제약 P1)." % st.get("stage"))

        # G6 — 산출 경로에 금칙 어휘 유입 차단
        if text and path.startswith(SCAN_PREFIXES):
            hits = _banned(text, path)
            if hits:
                H.deny(
                    "[G6] 금칙 표현이 들어 있다 — 산출물에 실릴 수 없다.\n%s\n"
                    "투자유치 어휘(TAM/SAM/SOM·밸류에이션·시장규모·매출 목표 등)와 "
                    "추정·가정 표현은 B2B 산출물에서 금지다 (spec/spec.md 제약 C2·F2)."
                    % "\n".join("  - %s" % h for h in hits[:8]))

    H.ok()


def _banned(text, path):
    """판단표(judgment.md)는 '무엇을 왜 제외했는지' 설명하는 문서라 어휘 언급을 허용한다."""
    if path.endswith("judgment.md"):
        return []
    hits = []
    # 콘텐츠 JSON 은 notes 에 제외 사유를 적으므로 본문 값만 본다
    if path.endswith(".json"):
        scan = _content_values(text)
    else:
        scan = text
    for term in L.BANNED_TERMS:
        if len(term) <= 3 and term.isupper():
            if re.search(r"\b%s\b" % re.escape(term), scan):
                hits.append("투자유치 어휘: %s" % term)
        elif term.lower() in scan.lower():
            hits.append("투자유치 어휘: %s" % term)
    for pat in L.BANNED_ESTIMATE_PATTERNS:
        if pat in scan:
            hits.append("추정·가정 표현: %s" % pat)
    return hits


def _content_values(text):
    """콘텐츠 JSON 문자열에서 fields 값만 성기게 뽑는다 (notes 제외).

    JSON 이 아직 완성 전일 수도 있으므로 파싱 실패를 허용하고, 실패하면
    `"notes"` 줄만 걷어 낸 원문을 검사한다."""
    import json
    try:
        deck = json.loads(text)
    except ValueError:
        return "\n".join(ln for ln in text.splitlines() if '"notes"' not in ln)
    out = []
    for slide in (deck.get("slides") or []):
        for v in (slide.get("fields") or {}).values():
            if isinstance(v, str):
                out.append(v)
            elif isinstance(v, list):
                for it in v:
                    if isinstance(it, (list, tuple)):
                        out.extend(str(c) for c in it)
                    else:
                        out.append(str(it))
    return "\n".join(out)


main()
