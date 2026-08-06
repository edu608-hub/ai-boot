# -*- coding: utf-8 -*-
"""PreToolUse(Bash|PowerShell) — 게이트 G2·G5·G7 의 셸 우회 차단.

Write 훅을 우회해 셸로 파일을 만드는 경로를 막는다.
읽기·검증 명령은 막지 않는다 (막으면 검증이 불가능해진다).
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as H  # noqa: E402

from scripts.tansan import state as ST  # noqa: E402

BUILD_RE = re.compile(r"scripts[./\\]build_all")
PPTX_WRITE_RE = re.compile(
    r"(>\s*\S*\.pptx"                       # 리다이렉트
    r"|\b(cp|mv|copy|move|Copy-Item|Move-Item)\b[^\n|;]*\.pptx"
    r"|\b(zipfile\.ZipFile|shutil\.(copy|move))\b[^\n]*\.pptx"
    r"|\bPresentation\b[^\n]*\.save\()", re.I)
SOURCE_MUTATE_RE = re.compile(
    r"\b(rm|del|erase|mv|move|Remove-Item|Move-Item|truncate|sed\s+-i)\b[^\n|;]*"
    r"(source/|source\\\\)", re.I)
OUTPUT_MUTATE_RE = re.compile(
    r"\b(rm|del|erase|Remove-Item)\b[^\n|;]*(outputs/|outputs\\\\)", re.I)
STATE_MUTATE_RE = re.compile(r"(>|>>)\s*\S*\.claude[/\\]state[/\\]", re.I)


@H.guard
def main():
    data = H.read_input()
    cmd = ((data.get("tool_input") or {}).get("command") or "")
    if not cmd.strip():
        H.ok()

    if SOURCE_MUTATE_RE.search(cmd):
        H.deny("[G2] `source/` 는 변경 금지 원천이다. 삭제·이동·치환 명령을 실행할 수 없다.")

    if STATE_MUTATE_RE.search(cmd):
        H.deny("[G0] 파이프라인 상태 파일은 훅과 스크립트만 쓴다.")

    if OUTPUT_MUTATE_RE.search(cmd):
        H.deny("[G7] `outputs/` 를 직접 지울 수 없다. 다시 만들려면 "
               "`python -m scripts.build_all --run runs/<잡>` 을 실행한다 (원자적으로 덮어쓴다).")

    if BUILD_RE.search(cmd):
        st = ST.load()
        if not ST.at_least("S3_APPROVED", st):
            H.deny(
                "[G5] 담당자 승인 전에는 빌드할 수 없다. 현재 상태: %s\n"
                "  판단표를 채팅에 제시하고 승인을 받은 뒤 실행한다 (spec/spec.md 제약 P1)."
                % st.get("stage"))
        run = st.get("run")
        if run and not os.path.isfile(os.path.join(H.PROJECT_ROOT, run, "approval.json")):
            H.deny("[G5] `%s/approval.json` 이 없다. 승인 기록 없이 빌드할 수 없다." % run)
        H.ok()

    if PPTX_WRITE_RE.search(cmd):
        H.deny(
            "[G7] 셸로 `.pptx` 를 만들거나 덮어쓸 수 없다.\n"
            "슬라이드는 `python -m scripts.build_all --run runs/<잡>` 으로만 만든다.\n"
            "이 경로만이 자리표시자 이름·글자수·OPC 무결성을 보장한다 "
            "(python-pptx 의 save 는 슬라이드 순서를 깨뜨린다 — HANDOFF.md §7).")

    H.ok()


main()
