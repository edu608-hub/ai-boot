# -*- coding: utf-8 -*-
"""훅 공통 유틸 — 입출력 규약과 프로젝트 경로 해결.

훅은 Claude Code 가 실행하는 별도 프로세스다. 규약:
- stdin 으로 JSON 이 들어온다 (tool_name / tool_input / cwd / hook_event_name ...)
- **차단**하려면 stderr 에 이유를 쓰고 exit 2 로 끝낸다. 그 텍스트가 모델에게 전달된다.
- **정보만 주려면** stdout 에 JSON 을 쓰고 exit 0 (additionalContext).
- 훅이 죽으면 도구 호출이 막히면 안 되므로, 예상 못 한 예외는 조용히 통과시킨다
  (`guard()` 데코레이터). 게이트는 '확실할 때만' 막는다.
"""

from __future__ import annotations

import functools
import io
import json
import os
import sys

HOOK_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(HOOK_DIR, "..", ".."))

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def read_input():
    try:
        raw = sys.stdin.read()
    except Exception:                              # noqa: BLE001
        return {}
    if not raw.strip():
        return {}
    try:
        return json.loads(raw)
    except ValueError:
        return {}


def deny(reason):
    """도구 호출을 막고 이유를 모델에게 전달한다."""
    sys.stderr.write(reason.rstrip() + "\n")
    sys.exit(2)


def feedback(message):
    """PostToolUse: 결과를 모델에게 되돌려 준다 (교정 유도)."""
    sys.stderr.write(message.rstrip() + "\n")
    sys.exit(2)


def context(event, text):
    """모델 컨텍스트에 정보를 주입하고 통과시킨다."""
    payload = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}
    sys.stdout.write(json.dumps(payload, ensure_ascii=False))
    sys.exit(0)


def ok():
    sys.exit(0)


def guard(fn):
    """훅 내부 오류로 작업이 막히지 않게 한다. 게이트는 확실할 때만 막는다."""
    @functools.wraps(fn)
    def wrapper():
        try:
            return fn()
        except SystemExit:
            raise
        except Exception as exc:                   # noqa: BLE001
            sys.stderr.write("[훅 경고] %s: %s\n" % (fn.__module__, exc))
            sys.exit(0)
    return wrapper


# ---------------------------------------------------------------------------
def rel(path):
    """프로젝트 루트 기준 상대 경로 (슬래시 통일). 루트 밖이면 절대 경로."""
    if not path:
        return ""
    try:
        p = os.path.abspath(path)
    except Exception:                              # noqa: BLE001
        return str(path)
    try:
        r = os.path.relpath(p, PROJECT_ROOT)
    except ValueError:
        return p.replace("\\", "/")
    if r.startswith(".."):
        return p.replace("\\", "/")
    return r.replace("\\", "/")


def tool_paths(data):
    """도구 입력에서 대상 파일 경로를 뽑는다 (Write/Edit/NotebookEdit)."""
    ti = data.get("tool_input") or {}
    out = []
    for key in ("file_path", "notebook_path", "path"):
        if ti.get(key):
            out.append(rel(ti[key]))
    return out


def tool_text(data):
    """도구 입력에서 파일에 쓰일 텍스트를 뽑는다."""
    ti = data.get("tool_input") or {}
    chunks = []
    for key in ("content", "new_string", "new_source"):
        v = ti.get(key)
        if isinstance(v, str):
            chunks.append(v)
    edits = ti.get("edits")
    if isinstance(edits, list):
        for e in edits:
            if isinstance(e, dict) and isinstance(e.get("new_string"), str):
                chunks.append(e["new_string"])
    return "\n".join(chunks)


def read_text(path):
    full = path if os.path.isabs(path) else os.path.join(PROJECT_ROOT, path)
    if not os.path.isfile(full):
        return None
    with io.open(full, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def read_json(path, default=None):
    text = read_text(path)
    if text is None:
        return default
    try:
        return json.loads(text)
    except ValueError:
        return default


def active_run():
    """현재 잡 디렉터리 (상대 경로) — 상태 파일 기준."""
    from scripts.tansan import state as ST
    return (ST.load() or {}).get("run")


def run_of(path):
    """`runs/<잡>/...` 경로에서 잡 디렉터리를 뽑는다."""
    parts = rel(path).split("/")
    if len(parts) >= 2 and parts[0] == "runs":
        return "runs/" + parts[1]
    return None
