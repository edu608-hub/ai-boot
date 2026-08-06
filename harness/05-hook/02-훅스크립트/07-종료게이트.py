# -*- coding: utf-8 -*-
"""Stop — 게이트 G10.

두 가지를 한다.
1. 이번 턴에 모델이 던진 질문 수를 기록한다 (체크리스트 A2 "질문 3개 이하" 판정 근거).
2. 빌드까지 끝났는데 체크리스트 판정이 없으면 턴을 끝내지 못하게 한다.
   "완료 판정은 checklist 판정으로만 내린다"는 규칙을 실제로 강제하는 지점이다.

무한 루프 방지: 입력의 `stop_hook_active` 가 참이면 다시 막지 않는다.
"""

import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as H  # noqa: E402

from scripts.tansan import paths, state as ST  # noqa: E402

QUESTION_RE = re.compile(r"[?？]")


@H.guard
def main():
    data = H.read_input()
    _record_questions(data.get("transcript_path"))

    if data.get("stop_hook_active"):
        H.ok()

    st = ST.load()
    stage = st.get("stage", "S0_INIT")
    run = st.get("run")
    if stage != "S5_BUILT" or not run:
        H.ok()

    build_info = H.read_json(os.path.join(run, "build.json"), {}) or {}
    date = (build_info.get("date") or "").replace("-", "")
    name = ((build_info.get("counterpart") or {}).get("name")) or ""
    review = os.path.join(run, paths.review_filename(name, date))
    if os.path.isfile(os.path.join(H.PROJECT_ROOT, review)):
        H.ok()

    H.deny(
        "[G10] 빌드는 끝났지만 완료 판정이 없다. 턴을 끝내기 전에 반드시 실행한다:\n"
        "  python -m scripts.run_checklist --run %s\n"
        "완료 판정은 21항목 체크리스트 결과로만 내린다 (spec/checklist-21.md). "
        "판정 없이 '완료'라고 보고하지 않는다." % run)


def _record_questions(transcript_path):
    """마지막 어시스턴트 발화의 물음표 개수를 질문 수 대리 지표로 기록한다."""
    if not transcript_path or not os.path.isfile(transcript_path):
        return
    last_text = None
    try:
        with io.open(transcript_path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                msg = rec.get("message") or {}
                if rec.get("type") != "assistant" and msg.get("role") != "assistant":
                    continue
                content = msg.get("content")
                if isinstance(content, str):
                    last_text = content
                elif isinstance(content, list):
                    parts = [c.get("text", "") for c in content
                             if isinstance(c, dict) and c.get("type") == "text"]
                    if parts:
                        last_text = "\n".join(parts)
    except OSError:
        return
    if not last_text:
        return
    count = len(QUESTION_RE.findall(last_text))
    if count:
        ST.record_questions(count)


main()
