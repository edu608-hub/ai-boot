# -*- coding: utf-8 -*-
"""SessionStart — 게이트 G1.

원천 3종이 있는지 확인하고, 파이프라인 현재 상태를 컨텍스트로 주입한다.
원천이 없으면 "진행하지 말라"는 사실을 세션 첫머리에 못 박는다.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as H  # noqa: E402

from scripts.tansan import paths, state as ST  # noqa: E402

STAGE_NEXT = {
    "S0_INIT": "제안 상황 5요소를 확정한다 (질문은 한 번에 3개 이하).",
    "S1_SITUATION": "재구성 판단표(4열·4분류)를 작성해 채팅에 제시하고 승인을 요청한다.",
    "S2_JUDGED": "담당자 승인을 기다린다. 승인 전에는 콘텐츠 작성·빌드가 차단된다.",
    "S3_APPROVED": "runs/<잡>/content/ 에 3종 콘텐츠 JSON 을 작성한다.",
    "S4_CONTENT": "python -m scripts.build_all --run runs/<잡> 으로 빌드한다.",
    "S5_BUILT": "python -m scripts.run_checklist --run runs/<잡> 으로 21항목 판정을 낸다.",
    "S6_CERTIFIED": "판정서와 산출물 4종을 담당자에게 전달한다.",
}


@H.guard
def main():
    H.read_input()
    missing = paths.missing_sources()
    st = ST.load()
    stage = st.get("stage", "S0_INIT")
    run = st.get("run") or "(미지정)"

    lines = ["## 탄산오름 제안자료 파이프라인 — 세션 상태", ""]

    if missing:
        lines.append("**원천 자료가 없다. 진행할 수 없다.**")
        for m in missing:
            lines.append("- 없음: `%s`" % H.rel(m))
        lines.append("")
        lines.append("담당자에게 위 파일을 `source/` 에 올려 달라고 요청하고 대기한다. "
                     "없는 상태로 추정해서 만들지 않는다.")
        H.context("SessionStart", "\n".join(lines))

    lines.append("- 원천 3종 확인됨 (팩트시트 · 자리표시자 맵 · 표준 템플릿)")
    lines.append("- 현재 상태: **%s** · 잡: `%s`" % (stage, run))
    lines.append("- 다음 할 일: %s" % STAGE_NEXT.get(stage, "—"))
    lines.append("")
    lines.append("규칙 요약 (훅이 기계적으로 강제한다)")
    lines.append("- `source/**` 수정 금지 · `.pptx` 직접 쓰기 금지 · 승인 전 콘텐츠·빌드 금지")
    lines.append("- 사실은 `source/탄산오름_제품팩트시트.md` 에서만. 없으면 `[확인 필요: 항목명]`")
    lines.append("- 투자유치 어휘(TAM/SAM/SOM·밸류에이션·시장규모·매출 목표 등) 금지")
    lines.append("")
    lines.append("전체 절차는 `.claude/skills/tansan-proposal/SKILL.md` 를 따른다.")

    H.context("SessionStart", "\n".join(lines))


main()
