# -*- coding: utf-8 -*-
"""제출 패키지 재생성 — 하네스 6요소 구조로 재배치한다.

    python -m scripts.build_submission

왜 스크립트인가
---------------
제출 패키지를 손으로 복사하면 원본이 바뀔 때마다 조용히 어긋난다.
이 스크립트가 **실행본(리포 루트)을 원천으로 삼아** 매번 다시 만든다.
그래서 `harness/` 안의 파일은 손으로 고치지 않는다 — 고쳐야 하면 원본을 고치고 다시 돌린다.

무엇을 만들고 무엇을 두는가
--------------------------
- 만든다(덮어쓴다): 아래 MAPPING 에 적힌 파일들 + 각 폴더의 `_대응표.md`
- 두다(건드리지 않는다): 개요 문서(`00-*.md`)와 최상위 `README.md` — 사람이 쓴 글이다

종료 코드: 0 성공 / 1 원본 누락
"""

from __future__ import annotations

import io
import os
import shutil
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scripts.tansan import paths  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PKG = os.path.join(paths.ROOT, "harness")

# (원본 경로, 패키지 내 경로, 한 줄 설명)
MAPPING = [
    # ---------------- 01 Spec ----------------
    ("spec/spec.md", "01-spec/01-핵심규격.md",
     "목표·범위·제약·출력형식·성공기준 확정본"),
    ("spec/deck-plans.md", "01-spec/02-슬라이드조립계획.md",
     "자료 종류 × 언어별 조립 계획 6종, 자리표시자 글자수"),
    ("spec/content-schema.md", "01-spec/03-콘텐츠JSON스키마.md",
     "모델이 산출하는 유일한 형식과 규칙 R1~R12"),
    ("spec/brand-messages.md", "01-spec/04-브랜드메시지표준셋.md",
     "3종이 그대로 인용하는 표준 문구 (기계 판독)"),
    ("spec/counterpart-playbook.md", "01-spec/05-상대유형플레이북.md",
     "상대 유형 4종 강제 차별화 규칙 (기계 판독)"),
    ("source/탄산오름_제품팩트시트.md", "01-spec/99-원천자료/탄산오름_제품팩트시트.md",
     "사실값의 유일한 원천 — 변경 금지"),
    ("source/탄산오름_자리표시자_맵.md", "01-spec/99-원천자료/탄산오름_자리표시자_맵.md",
     "레이아웃·자리표시자·글자수 원천 — 변경 금지"),
    ("source/탄산오름_표준템플릿.pptx", "01-spec/99-원천자료/탄산오름_표준템플릿.pptx",
     "실제 슬라이드 부품 11종 — 변경 금지"),

    # ---------------- 02 Skill ----------------
    (".claude/skills/tansan-proposal/SKILL.md", "02-skill/01-오케스트레이터.md",
     "진입점. 6단계 진행과 절대 규칙"),
    (".claude/skills/tansan-situation-intake/SKILL.md", "02-skill/02-상황진단.md",
     "1단계 — 제안 상황 5요소 확정"),
    (".claude/skills/tansan-judgment-table/SKILL.md", "02-skill/03-재구성판단표.md",
     "2단계 — 유지·변환·제외·추가필요 4분류와 승인"),
    (".claude/skills/tansan-deck-authoring/SKILL.md", "02-skill/04-콘텐츠작성.md",
     "4단계 — 콘텐츠 JSON 3종 작성"),
    (".claude/skills/tansan-pptx-build/SKILL.md", "02-skill/05-슬라이드빌드.md",
     "5단계 — 빌드와 무결성 검증"),
    (".claude/skills/tansan-checklist/SKILL.md", "02-skill/06-완료판정.md",
     "6단계 — 21항목 완료 판정"),

    # ---------------- 03 Subagent ----------------
    (".claude/agents/tansan-fact-auditor.md", "03-subagent/01-사실감사.md",
     "팩트시트 1:1 대조 감사 (읽기 전용)"),
    (".claude/agents/tansan-situation-judge.md", "03-subagent/02-판단표교차검증.md",
     "재구성 판단표 독립 초안 (읽기 전용)"),
    (".claude/agents/tansan-deck-qa.md", "03-subagent/03-산출물QA.md",
     "산출물 적대적 검수 (읽기 전용)"),

    # ---------------- 04 Workflow ----------------
    ("spec/pipeline.md", "04-workflow/01-파이프라인정의.md",
     "상태 기계 S0~S6 · 게이트 G1~G10 · 파일 계약"),
    ("scripts/selfcheck.py", "04-workflow/02-실행명령/01-정합점검.py",
     "템플릿 ↔ 규격 ↔ 코드 정합 검사"),
    ("scripts/validate_content.py", "04-workflow/02-실행명령/02-콘텐츠검증.py",
     "콘텐츠 JSON 사전 검증 CLI"),
    ("scripts/build_all.py", "04-workflow/02-실행명령/03-빌드.py",
     "검증 → 빌드 → 무결성 → 원자적 이동"),
    ("scripts/smoke_test.py", "04-workflow/02-실행명령/04-엔진회귀테스트.py",
     "조립 계획 6종 전부 빌드·검증·재현 확인"),
    ("scripts/build_submission.py", "04-workflow/02-실행명령/05-제출패키지생성.py",
     "이 제출 패키지를 다시 만드는 스크립트"),
    ("scripts/tansan/layouts.py", "04-workflow/03-엔진/tansan/layouts.py",
     "레이아웃·자리표시자·조립계획 레지스트리 (단일 원천)"),
    ("scripts/tansan/pptx_engine.py", "04-workflow/03-엔진/tansan/pptx_engine.py",
     "OPC(zip) 재조립 빌더 — 외부 의존성 0"),
    ("scripts/tansan/validate.py", "04-workflow/03-엔진/tansan/validate.py",
     "콘텐츠 사전 검증기"),
    ("scripts/tansan/verify.py", "04-workflow/03-엔진/tansan/verify.py",
     "산출물 사후 무결성 검증기"),
    ("scripts/tansan/factsheet.py", "04-workflow/03-엔진/tansan/factsheet.py",
     "팩트시트 판독"),
    ("scripts/tansan/rules.py", "04-workflow/03-엔진/tansan/rules.py",
     "spec 문서에서 규칙 판독"),
    ("scripts/tansan/unknowns.py", "04-workflow/03-엔진/tansan/unknowns.py",
     "[확인 필요] 항목명 수집"),
    ("scripts/tansan/state.py", "04-workflow/03-엔진/tansan/state.py",
     "파이프라인 상태 전이"),
    ("scripts/tansan/paths.py", "04-workflow/03-엔진/tansan/paths.py",
     "경로·파일명 규약"),
    ("scripts/tansan/__init__.py", "04-workflow/03-엔진/tansan/__init__.py",
     "패키지 정의"),

    # ---------------- 05 Hook ----------------
    (".claude/settings.json", "05-hook/01-등록설정.json",
     "훅 등록과 권한 — 실제 적용되는 설정"),
    (".claude/hooks/session_start.py", "05-hook/02-훅스크립트/01-세션시작.py",
     "G1 — 원천 3종 확인, 상태 주입"),
    (".claude/hooks/user_prompt.py", "05-hook/02-훅스크립트/02-사용자발화.py",
     "G4 — 승인 감지. approval.json 의 유일한 생성자"),
    (".claude/hooks/guard_write.py", "05-hook/02-훅스크립트/03-쓰기차단.py",
     "G2·G3·G5·G6·G7 — 원천 보호·순서 강제·금칙어"),
    (".claude/hooks/guard_bash.py", "05-hook/02-훅스크립트/04-셸차단.py",
     "G2·G5·G7 — 셸 우회 차단"),
    (".claude/hooks/post_write.py", "05-hook/02-훅스크립트/05-쓰기후검증.py",
     "G8 — 저장 직후 자동 검증과 상태 전이"),
    (".claude/hooks/post_bash.py", "05-hook/02-훅스크립트/06-빌드후검증.py",
     "G9 — 빌드 직후 산출물 재확인"),
    (".claude/hooks/stop_gate.py", "05-hook/02-훅스크립트/07-종료게이트.py",
     "G10 — 판정 없이 턴 종료 금지, 질문 수 기록"),
    (".claude/hooks/hooklib.py", "05-hook/02-훅스크립트/08-공통유틸.py",
     "훅 입출력 규약 (차단 exit 2 / 컨텍스트 주입 exit 0)"),

    # ---------------- 06 Checklist ----------------
    ("spec/checklist-21.md", "06-checklist/01-성공기준21항목.md",
     "21항목과 항목별 판정 방법(자동/대리/수동)"),
    ("scripts/run_checklist.py", "06-checklist/02-자동판정기.py",
     "판정 실행기 — 완료 판정은 이 결과로만"),
    ("runs/그랜드호텔제주_20260806/review_result_그랜드호텔제주_20260806.md",
     "06-checklist/03-판정결과예시.md",
     "실제 판정서 (20 통과 · 1 보류)"),

    # ---------------- 07 실행 예시 ----------------
    ("runs/그랜드호텔제주_20260806/situation.json", "07-실행예시/01-상황진단.json",
     "S1 — 5요소 확정표"),
    ("runs/그랜드호텔제주_20260806/judgment.md", "07-실행예시/02-재구성판단표.md",
     "S2 — 4분류 판단표 (승인 대상)"),
    ("runs/그랜드호텔제주_20260806/approval.json", "07-실행예시/03-승인기록.json",
     "S3 — 훅이 기록한 담당자 승인"),
    ("runs/그랜드호텔제주_20260806/content/회사소개서.json",
     "07-실행예시/04-콘텐츠/회사소개서.json", "S4 — 12장"),
    ("runs/그랜드호텔제주_20260806/content/제품소개서.json",
     "07-실행예시/04-콘텐츠/제품소개서.json", "S4 — 12장"),
    ("runs/그랜드호텔제주_20260806/content/B2B제안서.json",
     "07-실행예시/04-콘텐츠/B2B제안서.json", "S4 — 13장"),
    ("runs/그랜드호텔제주_20260806/build.json", "07-실행예시/05-빌드기록.json",
     "S5 — 빌드 진단"),
    ("outputs/탄산오름_회사소개서_그랜드호텔제주_20260806.pptx",
     "07-실행예시/06-산출물/탄산오름_회사소개서_그랜드호텔제주_20260806.pptx", "산출물 1"),
    ("outputs/탄산오름_제품소개서_그랜드호텔제주_20260806.pptx",
     "07-실행예시/06-산출물/탄산오름_제품소개서_그랜드호텔제주_20260806.pptx", "산출물 2"),
    ("outputs/탄산오름_B2B제안서_그랜드호텔제주_20260806.pptx",
     "07-실행예시/06-산출물/탄산오름_B2B제안서_그랜드호텔제주_20260806.pptx", "산출물 3"),
    ("outputs/확인필요목록_그랜드호텔제주_20260806.md",
     "07-실행예시/06-산출물/확인필요목록_그랜드호텔제주_20260806.md", "산출물 4"),
]

# 사람이 쓴 글 — 스크립트가 절대 건드리지 않는다
HAND_WRITTEN = (
    "README.md",
    "00-문제정의/문제정의.md",
    "01-spec/00-개요.md",
    "02-skill/00-개요.md",
    "03-subagent/00-개요.md",
    "04-workflow/00-개요.md",
    "05-hook/00-개요.md",
    "06-checklist/00-개요.md",
    "07-실행예시/00-개요.md",
)

FOLDER_TITLE = {
    "01-spec": "Spec — 무엇을 만들고 무엇을 지키는가",
    "02-skill": "Skill — 단계별 판단 지침",
    "03-subagent": "Subagent — 읽기 전용 검사 에이전트",
    "04-workflow": "Workflow — 상태 기계와 실행 코드",
    "05-hook": "Hook — 규칙을 실제로 강제하는 층",
    "06-checklist": "Checklist — 완료 판정",
    "07-실행예시": "실행 예시 — 그랜드호텔 제주 1건 전체 기록",
}


def main():
    missing = [src for src, _dst, _d in MAPPING
               if not os.path.exists(os.path.join(paths.ROOT, src))]
    if missing:
        print("원본이 없다 — 제출 패키지를 만들 수 없다:", file=sys.stderr)
        for m in missing:
            print("  - " + m, file=sys.stderr)
        return 1

    copied = 0
    by_folder = {}
    for src, dst, desc in MAPPING:
        s = os.path.join(paths.ROOT, src)
        d = os.path.join(PKG, dst)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(s, d)
        copied += 1
        top = dst.split("/")[0]
        by_folder.setdefault(top, []).append((dst, src, desc))

    for top, rows in sorted(by_folder.items()):
        lines = [
            "# %s" % FOLDER_TITLE.get(top, top),
            "",
            "> 이 폴더의 파일은 `python -m scripts.build_submission` 이 실행본에서 복사한 것이다.",
            "> **여기서 고치지 않는다.** 원본을 고치고 다시 생성한다.",
            "",
            "| 제출 패키지 경로 | 실행본 원본 | 무엇 |",
            "|---|---|---|",
        ]
        for dst, src, desc in sorted(rows):
            rel = dst[len(top) + 1:]
            lines.append("| `%s` | `%s` | %s |" % (rel, src, desc))
        lines.append("")
        with io.open(os.path.join(PKG, top, "_대응표.md"), "w",
                     encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines))

    print("제출 패키지 생성 완료 — %s" % os.path.relpath(PKG, paths.ROOT))
    print("  복사 %d개 · 대응표 %d개" % (copied, len(by_folder)))
    absent = [h for h in HAND_WRITTEN if not os.path.isfile(os.path.join(PKG, h))]
    if absent:
        print("  (아직 없는 손글 문서: %s)" % ", ".join(absent))
    return 0


if __name__ == "__main__":
    sys.exit(main())
