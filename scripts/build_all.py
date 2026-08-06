# -*- coding: utf-8 -*-
"""잡(run) 하나를 3종 .pptx + 확인필요목록으로 빌드한다.

    python -m scripts.build_all --run runs/그랜드호텔제주_20260806

순서 (하나라도 실패하면 outputs/ 에 아무것도 쓰지 않는다)
  1. 상태 확인 — S3_APPROVED 이상
  2. situation.json ↔ content/*.json 정합
  3. validate_deck 3종 전부 통과
  4. 임시 폴더에 빌드 → verify_pptx 통과
  5. outputs/ 로 원자적 이동
  6. 확인필요목록 생성 + build.json 기록 + 상태 S5_BUILT

종료 코드: 0 성공 / 1 검증·빌드 실패 / 2 사용법·상태 오류
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scripts.tansan import factsheet as FS       # noqa: E402
from scripts.tansan import layouts as L          # noqa: E402
from scripts.tansan import paths                 # noqa: E402
from scripts.tansan import rules as RULES        # noqa: E402
from scripts.tansan import state as ST           # noqa: E402
from scripts.tansan import unknowns as UN        # noqa: E402
from scripts.tansan.pptx_engine import build_pptx, BuildError  # noqa: E402
from scripts.tansan.validate import validate_deck  # noqa: E402
from scripts.tansan.verify import verify_pptx    # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _read_json(path):
    with io.open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _fail(msg, code=1):
    print("빌드 중단 — %s" % msg, file=sys.stderr)
    return code


def main(argv=None):
    ap = argparse.ArgumentParser(description="탄산오름 3종 빌드")
    ap.add_argument("--run", required=True, help="잡 디렉터리 (runs/...)")
    ap.add_argument("--outdir", default=paths.OUTPUTS_DIR, help="산출 디렉터리")
    ap.add_argument("--skip-state-check", action="store_true",
                    help="상태 게이트를 건너뛴다 (개발·회귀 테스트 전용)")
    args = ap.parse_args(argv)

    run_dir = os.path.abspath(args.run)
    if not os.path.isdir(run_dir):
        return _fail("잡 디렉터리가 없다: %s" % run_dir, 2)

    # ---- 1. 상태 게이트 ---------------------------------------------------
    if not args.skip_state_check:
        st = ST.load()
        if not ST.at_least("S3_APPROVED", st):
            return _fail(
                "현재 상태 %s — 담당자 승인(S3_APPROVED) 전에는 빌드할 수 없다.\n"
                "  판단표를 제시하고 승인을 받은 뒤 다시 실행한다." % st.get("stage"), 2)
        approval = os.path.join(run_dir, "approval.json")
        if not os.path.isfile(approval):
            return _fail("approval.json 이 없다 — 승인 기록 없이 빌드할 수 없다", 2)

    # ---- 2. situation ↔ content 정합 --------------------------------------
    sit_path = os.path.join(run_dir, "situation.json")
    if not os.path.isfile(sit_path):
        return _fail("situation.json 이 없다", 2)
    situation = _read_json(sit_path)
    cp_name = situation.get("counterpart_name")
    cp_type = situation.get("counterpart_type")
    date = situation.get("date")
    if not cp_name or cp_type not in L.COUNTERPART_TYPES or not date:
        return _fail("situation.json 의 상대명·유형·날짜가 유효하지 않다", 2)
    date_compact = date.replace("-", "")

    content_dir = os.path.join(run_dir, "content")
    decks = {}
    for doc in L.DOC_TYPES:
        p = os.path.join(content_dir, doc + ".json")
        if not os.path.isfile(p):
            return _fail("콘텐츠 파일이 없다: %s" % p, 2)
        decks[doc] = _read_json(p)

    problems = []
    for doc, deck in decks.items():
        cp = deck.get("counterpart") or {}
        if cp.get("name") != cp_name:
            problems.append("%s: 상대명이 situation 과 다르다 (%r ≠ %r)"
                            % (doc, cp.get("name"), cp_name))
        if cp.get("type") != cp_type:
            problems.append("%s: 상대 유형이 situation 과 다르다" % doc)
        if deck.get("date") != date:
            problems.append("%s: 날짜가 situation 과 다르다" % doc)
        if deck.get("doc_type") != doc:
            problems.append("%s: doc_type 이 파일명과 다르다 (%r)" % (doc, deck.get("doc_type")))
    if problems:
        for p in problems:
            print("[정합] " + p, file=sys.stderr)
        return _fail("situation ↔ content 정합 실패", 1)

    # ---- 3. 콘텐츠 검증 ---------------------------------------------------
    brand = RULES.brand_messages()
    cprules = RULES.counterpart_rules()
    partners = FS.partners()
    errors = []
    for doc, deck in decks.items():
        errors.extend("%s | %s" % (doc, e)
                      for e in validate_deck(deck, source=doc + ".json", brand=brand,
                                             cprules=cprules, partners=partners))
    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return _fail("콘텐츠 검증 %d건 실패 — 파일을 쓰지 않았다" % len(errors), 1)

    # ---- 4. 임시 빌드 + 무결성 검증 ---------------------------------------
    tmpdir = tempfile.mkdtemp(prefix="tansan_build_")
    built = {}
    diags = {}
    try:
        for doc, deck in decks.items():
            fname = paths.deck_filename(doc, cp_name, date_compact)
            tmp_path = os.path.join(tmpdir, fname)
            try:
                diags[doc] = build_pptx(paths.TEMPLATE, deck["slides"], tmp_path)
            except BuildError as exc:
                return _fail("%s 빌드 실패: %s" % (doc, exc), 1)
            issues = verify_pptx(tmp_path, expect_slides=len(deck["slides"]),
                                 doc_type=doc, deck=deck)
            if issues:
                for it in issues:
                    print("%s | %s" % (doc, it), file=sys.stderr)
                return _fail("%s 무결성 검증 %d건 실패" % (doc, len(issues)), 1)
            built[doc] = tmp_path

        # ---- 5. 원자적 이동 ------------------------------------------------
        outdir = os.path.abspath(args.outdir)
        os.makedirs(outdir, exist_ok=True)
        final = {}
        for doc, tmp_path in built.items():
            dest = os.path.join(outdir, os.path.basename(tmp_path))
            shutil.move(tmp_path, dest)
            final[doc] = dest
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    # ---- 6. 확인필요목록 + 기록 -------------------------------------------
    confirm_path = os.path.join(os.path.abspath(args.outdir),
                                paths.confirm_list_filename(cp_name, date_compact))
    _write(confirm_path, build_confirm_list(decks, cp_name, date, situation))

    build_info = {
        "counterpart": {"name": cp_name, "type": cp_type},
        "date": date,
        "outputs": {k: os.path.relpath(v, paths.ROOT).replace("\\", "/")
                    for k, v in final.items()},
        "confirm_list": os.path.relpath(confirm_path, paths.ROOT).replace("\\", "/"),
        "slide_counts": {k: diags[k]["slide_count"] for k in diags},
    }
    _write(os.path.join(run_dir, "build.json"),
           json.dumps(build_info, ensure_ascii=False, indent=2) + "\n")

    if not args.skip_state_check:
        ST.set_stage("S5_BUILT", run=os.path.relpath(run_dir, paths.ROOT).replace("\\", "/"),
                     note="3종 빌드·무결성 검증 통과")

    print("빌드 완료")
    for doc in L.DOC_TYPES:
        print("  %-8s %2d장  %s" % (doc, diags[doc]["slide_count"],
                                    os.path.basename(final[doc])))
    print("  확인필요목록  %s" % os.path.basename(confirm_path))
    return 0


# ---------------------------------------------------------------------------
def build_confirm_list(decks, cp_name, date, situation):
    """산출물에 실제로 남은 [확인 필요] 를 우선순위별로 모은다."""
    prio = FS.priority_map()
    unknowns = FS.unknown_items()

    # 슬라이드에서 뽑은 항목명은 팩트시트 §9 표현과 완전히 같지 않다.
    # 표현이 갈리는 지점만 명시적으로 잇는다 (추측 매칭을 쓰지 않는다).
    ALIAS = {
        "향 종류": "높음", "향 구성": "높음", "향 라인업": "높음",
        "공급가": "높음", "초도 물량": "높음",
        "생산 설비 형태": "보통", "월 생산능력": "보통",
        "국내 물류": "보통", "정기 발주": "보통",
        "박스 규격": "보통", "박스 중량": "보통", "팔레트": "보통",
        "식품안전 기타 인증": "보통", "수질 시험성적서": "보통",
        "담당자 연락처": "보통",
    }

    def _norm(s):
        return re.sub(r"[\s·,()]", "", str(s))

    def level_of(item):
        if item in ALIAS:
            return ALIAS[item]
        key_item = _norm(item.split("(")[0])
        for key, lv in prio.items():
            # 팩트시트 §9 항목은 "Incoterms · 결제 조건" 처럼 여러 항목이 한 줄에 묶여 있다.
            # 조각 단위로 끊어서 대조한다.
            for frag in re.split(r"[·,/]| 및 ", key.split("(")[0]):
                frag_norm = _norm(frag)
                if len(frag_norm) >= 2 and (frag_norm in key_item or key_item in frag_norm):
                    return lv
        return "보통"

    def already_listed(item, keys):
        target = _norm(item.split("(")[0])
        for k in keys:
            nk = _norm(k)
            if nk and (nk in target or target in nk):
                return True
        return False

    # 산출물에서 실제 등장 위치 수집 (항목명은 unknowns.py 규칙으로 확정)
    hits = {}   # 항목 → [(자료명, 논리ID)]
    for _doc, deck in decks.items():
        named, _unnamed = UN.deck_unknowns(deck)
        for label, places in named.items():
            hits.setdefault(label, []).extend(places)

    lines = ["# 확인필요목록 — %s (%s)" % (cp_name, date), ""]
    lines.append("> 팩트시트에 없어 슬라이드에 `[확인 필요]` 로 남긴 항목이다.")
    lines.append("> 담당자가 값을 확인해 주면 같은 절차로 재실행해 채운다.")
    lines.append("> 우선순위는 `source/탄산오름_제품팩트시트.md` §9 를 따른다.")
    lines.append("")

    buckets = {"높음": [], "보통": [], "낮음": []}
    for label, places in sorted(hits.items()):
        lv = level_of(label)
        where = ", ".join("%s %s" % (d, s) for d, s in sorted(set(places)))
        buckets.setdefault(lv, []).append((label, where))

    titles = {"높음": "## 우선순위 높음 — 없으면 제안서가 작동하지 않음",
              "보통": "## 우선순위 보통 — 상대가 물으면 필요",
              "낮음": "## 우선순위 낮음 — 수출·후속 단계에서 필요"}
    for lv in ("높음", "보통", "낮음"):
        lines.append(titles[lv])
        lines.append("")
        items = buckets.get(lv) or []
        if not items:
            lines.append("- (해당 없음)")
        else:
            lines.append("| 항목 | 필요한 파일 · 슬라이드 |")
            lines.append("|---|---|")
            for label, where in items:
                lines.append("| %s | %s |" % (label, where))
        lines.append("")

    lines.append("## 슬라이드에는 없지만 팩트시트가 비워 둔 항목")
    lines.append("")
    lines.append("아래는 이번 자료에는 등장하지 않았지만 팩트시트가 `[확인 필요]` 로 둔 값이다.")
    lines.append("상대가 물으면 즉시 필요해진다.")
    lines.append("")
    for item in unknowns:
        if not already_listed(item, hits.keys()):
            lines.append("- %s (%s)" % (item, level_of(item)))
    lines.append("")

    extra = situation.get("unknowns") or []
    if extra:
        lines.append("## 대화에서 확인되지 않은 상황 정보")
        lines.append("")
        for item in extra:
            lines.append("- %s" % item)
        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
