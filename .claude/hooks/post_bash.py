# -*- coding: utf-8 -*-
"""PostToolUse(Bash|PowerShell) — 게이트 G9. 빌드 직후 산출물 재확인.

`build_all` 이 스스로 검증하지만, 셸이 성공을 반환했는데 파일이 없는 경우
(권한·경로 문제)를 잡는다. 그리고 다음 단계를 명시적으로 지시한다.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as H  # noqa: E402

from scripts.tansan import layouts as L, paths, state as ST  # noqa: E402
from scripts.tansan.verify import verify_pptx  # noqa: E402

BUILD_RE = re.compile(r"scripts[./\\]build_all")
CHECK_RE = re.compile(r"scripts[./\\]run_checklist")


@H.guard
def main():
    data = H.read_input()
    cmd = ((data.get("tool_input") or {}).get("command") or "")
    if not cmd.strip():
        H.ok()

    if CHECK_RE.search(cmd):
        H.ok()          # run_checklist 는 스스로 판정서를 낸다

    if not BUILD_RE.search(cmd):
        H.ok()

    st = ST.load()
    run = st.get("run")
    if not run:
        H.ok()
    build_info = H.read_json(os.path.join(run, "build.json"), None)
    if not build_info:
        H.feedback("[G9] 빌드 기록(`%s/build.json`)이 없다. 빌드가 실제로 끝나지 않았다. "
                   "출력된 오류를 먼저 해결한다." % run)

    missing, issues = [], []
    for doc, relpath in (build_info.get("outputs") or {}).items():
        full = os.path.join(H.PROJECT_ROOT, relpath)
        if not os.path.isfile(full):
            missing.append(relpath)
            continue
        deck = H.read_json(os.path.join(run, "content", doc + ".json"), None)
        issues.extend("%s | %s" % (doc, i)
                      for i in verify_pptx(full, doc_type=doc, deck=deck))
    confirm = build_info.get("confirm_list")
    if confirm and not os.path.isfile(os.path.join(H.PROJECT_ROOT, confirm)):
        missing.append(confirm)

    if missing or issues:
        H.feedback("[G9] 빌드 후 확인 실패\n%s%s"
                   % ("".join("  - 파일 없음: %s\n" % m for m in missing),
                      "".join("  - %s\n" % i for i in issues[:10])))

    H.context(
        "PostToolUse",
        "[G9 통과] 산출물 4종 확인 — %s\n"
        "  다음(마지막 단계): `python -m scripts.run_checklist --run %s`\n"
        "  완료 판정은 이 체크리스트 결과로만 내린다. 그 전에 '완료'라고 말하지 않는다."
        % (", ".join(os.path.basename(p) for p in (build_info.get("outputs") or {}).values()),
           run))


main()
