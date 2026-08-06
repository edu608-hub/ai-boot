# -*- coding: utf-8 -*-
"""UserPromptSubmit — 승인 게이트(G4)의 유일한 입구.

`approval.json` 은 **모델이 만들 수 없다.** 담당자의 발화에서 승인 의사가
확인될 때만 이 훅이 기록한다. 그래서 "승인받았다고 치고 진행"이 불가능하다.

승인으로 인정하는 조건
  1. 발화에 승인 의사 표현이 있다 (승인 / 진행해 / 만들어 주세요 / OK 등)
  2. 부정형이 아니다 (미승인 / 승인 안 / 승인 전 / 아직 / 보류)
  3. 상태가 S2_JUDGED 이상이고 `judgment.md` 가 실제로 존재한다
"""

import hashlib
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as H  # noqa: E402

from scripts.tansan import paths, state as ST  # noqa: E402

APPROVE_RE = re.compile(
    r"(승인|approve|진행\s*(해|하)|진행해\s*주|만들어\s*주|생성\s*해\s*주|"
    r"이대로\s*(가|해|진행)|괜찮(습니다|아요|네요)\s*진행|확정\s*합니다)", re.I)
NEGATE_RE = re.compile(
    r"(미승인|승인\s*(안|불가|보류|전에|전까지)|아직|보류|잠깐|중단|취소|"
    r"수정\s*(해|하고|부터)|다시\s*(해|작성))", re.I)
RESET_RE = re.compile(r"(처음부터|초기화|새\s*(제안|상대|건)|다른\s*상대로)")
TRIGGER_RE = re.compile(r"(제안서\s*챗봇|제안자료\s*재구성|탄산오름\s*제안)")


@H.guard
def main():
    data = H.read_input()
    prompt = (data.get("prompt") or "").strip()
    if not prompt:
        H.ok()

    st = ST.load()
    stage = st.get("stage", "S0_INIT")
    run = st.get("run")

    # ---- 초기화 요청 ------------------------------------------------------
    if RESET_RE.search(prompt) and TRIGGER_RE.search(prompt):
        ST.reset()
        H.context("UserPromptSubmit",
                  "파이프라인 상태를 S0_INIT 으로 초기화했다. "
                  "새 잡 디렉터리 `runs/{상대명}_{YYYYMMDD}/` 부터 다시 시작한다.")

    # ---- 승인 감지 --------------------------------------------------------
    if not APPROVE_RE.search(prompt) or NEGATE_RE.search(prompt):
        H.ok()

    if ST.STAGE_INDEX.get(stage, 0) >= ST.STAGE_INDEX["S3_APPROVED"]:
        H.ok()   # 이미 승인됨 — 중복 기록하지 않는다

    if ST.STAGE_INDEX.get(stage, 0) < ST.STAGE_INDEX["S2_JUDGED"] or not run:
        H.context("UserPromptSubmit",
                  "**승인으로 처리하지 않았다.** 현재 상태는 `%s` 이고 재구성 판단표가 "
                  "아직 제시되지 않았다. 판단표(4열·유지/변환/제외/추가필요)를 채팅에 먼저 "
                  "출력하고 `runs/<잡>/judgment.md` 로 저장한 뒤 다시 승인을 요청한다."
                  % stage)

    judgment_path = os.path.join(run, "judgment.md")
    judgment = H.read_text(judgment_path)
    if judgment is None:
        H.context("UserPromptSubmit",
                  "**승인으로 처리하지 않았다.** `%s` 파일이 없다. "
                  "판단표를 저장한 뒤 다시 승인을 요청한다." % judgment_path)

    record = {
        "approved": True,
        "approved_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "utterance": prompt[:500],
        "judgment_sha1": hashlib.sha1(judgment.encode("utf-8")).hexdigest(),
        "edits": [],
    }
    target = os.path.join(H.PROJECT_ROOT, run, "approval.json")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with io.open(target, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    ST.set_stage("S3_APPROVED", run=run, note="담당자 승인 발화 감지")

    H.context("UserPromptSubmit",
              "담당자 승인을 기록했다 (`%s/approval.json`). 상태 **S3_APPROVED**.\n"
              "이제 `%s/content/` 에 회사소개서·제품소개서·B2B제안서 JSON 3종을 작성한다.\n"
              "형식은 `spec/content-schema.md`, 슬라이드 구성은 `spec/deck-plans.md` 를 따른다.\n"
              "판단표를 수정하면 승인이 무효가 되므로 다시 승인을 받아야 한다."
              % (run, run))


main()
