# -*- coding: utf-8 -*-
"""경로 규약 — 모든 스크립트·훅이 같은 규칙으로 파일을 찾는다."""

from __future__ import annotations

import os
import re

# scripts/tansan/paths.py → 프로젝트 루트
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

SOURCE_DIR = os.path.join(ROOT, "source")
SPEC_DIR = os.path.join(ROOT, "spec")
RUNS_DIR = os.path.join(ROOT, "runs")
OUTPUTS_DIR = os.path.join(ROOT, "outputs")
STATE_DIR = os.path.join(ROOT, ".claude", "state")

TEMPLATE = os.path.join(SOURCE_DIR, "탄산오름_표준템플릿.pptx")
FACTSHEET = os.path.join(SOURCE_DIR, "탄산오름_제품팩트시트.md")
PLACEHOLDER_MAP = os.path.join(SOURCE_DIR, "탄산오름_자리표시자_맵.md")
BRAND_MESSAGES = os.path.join(SPEC_DIR, "brand-messages.md")

REQUIRED_SOURCES = (TEMPLATE, FACTSHEET, PLACEHOLDER_MAP)

STATE_FILE = os.path.join(STATE_DIR, "pipeline.json")

DOC_FILE_KEY = {
    "회사소개서": "회사소개서",
    "제품소개서": "제품소개서",
    "B2B제안서": "B2B제안서",
}

_SAFE = re.compile(r"[\\/:*?\"<>|\s]+")


def slug(name: str) -> str:
    """파일명·디렉터리명에 쓸 수 있게 상대명을 정규화한다 (공백·구분자 제거)."""
    return _SAFE.sub("", str(name)).strip() or "미지정"


def run_dir(counterpart_name: str, date_compact: str) -> str:
    return os.path.join(RUNS_DIR, "%s_%s" % (slug(counterpart_name), date_compact))


def deck_filename(doc_type: str, counterpart_name: str, date_compact: str) -> str:
    return "탄산오름_%s_%s_%s.pptx" % (doc_type, slug(counterpart_name), date_compact)


def confirm_list_filename(counterpart_name: str, date_compact: str) -> str:
    return "확인필요목록_%s_%s.md" % (slug(counterpart_name), date_compact)


def review_filename(counterpart_name: str, date_compact: str) -> str:
    return "review_result_%s_%s.md" % (slug(counterpart_name), date_compact)


def missing_sources():
    return [p for p in REQUIRED_SOURCES if not os.path.isfile(p)]
