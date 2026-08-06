# -*- coding: utf-8 -*-
"""파이프라인 상태 — `.claude/state/pipeline.json`.

훅과 스크립트가 공유하는 유일한 상태다. 모델은 이 파일을 직접 쓰지 않는다
(훅이 `PreToolUse` 로 막는다). 상태 전이는 오직 이 모듈의 함수로만 일어난다.
"""

from __future__ import annotations

import json
import os
import tempfile
import time

from . import paths

STAGES = (
    "S0_INIT",
    "S1_SITUATION",
    "S2_JUDGED",
    "S3_APPROVED",
    "S4_CONTENT",
    "S5_BUILT",
    "S6_CERTIFIED",
)
STAGE_INDEX = {s: i for i, s in enumerate(STAGES)}


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def default_state():
    return {
        "stage": "S0_INIT",
        "run": None,                # runs/<잡> 상대 경로
        "history": [{"stage": "S0_INIT", "at": _now()}],
        "question_batches": [],     # [{"at":..., "count": n}]
        "notes": [],
    }


def load():
    path = paths.STATE_FILE
    if not os.path.isfile(path):
        return default_state()
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (ValueError, OSError):
        return default_state()
    if not isinstance(data, dict) or "stage" not in data:
        return default_state()
    data.setdefault("history", [])
    data.setdefault("question_batches", [])
    data.setdefault("notes", [])
    return data


def save(state):
    os.makedirs(paths.STATE_DIR, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=paths.STATE_DIR, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(state, fh, ensure_ascii=False, indent=2)
        if os.path.exists(paths.STATE_FILE):
            os.remove(paths.STATE_FILE)
        os.rename(tmp, paths.STATE_FILE)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def stage_index(state=None):
    state = state or load()
    return STAGE_INDEX.get(state.get("stage", "S0_INIT"), 0)


def at_least(stage_name, state=None):
    return stage_index(state) >= STAGE_INDEX[stage_name]


def set_stage(stage_name, run=None, note=None):
    if stage_name not in STAGE_INDEX:
        raise ValueError("알 수 없는 상태: %s" % stage_name)
    state = load()
    state["stage"] = stage_name
    if run:
        state["run"] = run
    entry = {"stage": stage_name, "at": _now()}
    if note:
        entry["note"] = note
    state["history"].append(entry)
    save(state)
    return state


def reset(run=None):
    state = default_state()
    state["run"] = run
    save(state)
    return state


def record_questions(count):
    state = load()
    state["question_batches"].append({"at": _now(), "count": int(count)})
    save(state)
    return state


def elapsed_seconds(from_stage="S0_INIT", to_stage="S5_BUILT", state=None):
    """상태 전이 이력에서 두 시점 사이의 경과 초를 구한다. 없으면 None."""
    state = state or load()
    hist = state.get("history") or []

    def find(stage, last=False):
        picks = [h for h in hist if h.get("stage") == stage]
        if not picks:
            return None
        return picks[-1 if last else 0].get("at")

    a, b = find(from_stage), find(to_stage, last=True)
    if not a or not b:
        return None
    fmt = "%Y-%m-%dT%H:%M:%S"
    try:
        return time.mktime(time.strptime(b, fmt)) - time.mktime(time.strptime(a, fmt))
    except ValueError:
        return None
