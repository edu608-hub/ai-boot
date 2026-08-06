# -*- coding: utf-8 -*-
"""회귀 테스트 — 모든 조립 계획(국문 3종 + 영문 3종)을 실제로 빌드해 본다.

    python -m scripts.smoke_test

콘텐츠는 자리표시자 제한을 만족하는 **더미 문자열**이다. 사실 검증(validate_deck)은
여기서 하지 않는다. 이 테스트가 보는 것은 **엔진과 패키지 구조**다.

  - 6개 조립 계획 전부가 빌드되는가
  - 같은 레이아웃을 여러 번 써도 파트가 제대로 복제되는가
  - drop(IMG_SIDE) 이 동반 도형까지 지우는가
  - 표 행 수를 늘리고 줄여도 깨지지 않는가
  - verify_pptx 무결성 검사를 전부 통과하는가
  - 같은 입력으로 두 번 빌드하면 바이트가 동일한가 (재현성)

산출물은 임시 폴더에 만들고 지운다. `outputs/` 를 건드리지 않는다.
종료 코드: 0 통과 / 1 실패
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scripts.tansan import layouts as L      # noqa: E402
from scripts.tansan import paths             # noqa: E402
from scripts.tansan.pptx_engine import build_pptx  # noqa: E402
from scripts.tansan.verify import verify_pptx      # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def _fill(layout_name, seed, rows=6, drop_side=False):
    lay = L.layout_of(layout_name)
    fields = {}
    drop = []
    for name, fdef in lay["fields"].items():
        if drop_side and name in lay.get("droppable", ()):
            drop.append(name)
            continue
        if fdef.kind == L.TABLE:
            n = lay.get("table_cols", 4)
            limits = lay.get("table_cell_limits", L.TABLE_CELL_LIMITS_KO)
            table = [[("H%d" % c)[:limits.get(c, 12)] for c in range(n)]]
            for r in range(1, rows):
                table.append([("r%dc%d" % (r, c))[:limits.get(c, 12)] for c in range(n)])
            fields[name] = table
        elif fdef.kind in (L.LINES, L.IMGPH):
            count = fdef.max_items or 1
            fields[name] = [("%s-%d-%d" % (name, seed, k))[:fdef.max_chars or 20]
                            for k in range(1, count + 1)]
        else:
            fields[name] = ("%s-%d" % (name, seed))[:fdef.max_chars or 20]
    return fields, drop


def build_plan(doc_type, lang, out_path):
    plan = L.plan_for(doc_type, lang)
    slides = []
    for i, step in enumerate(plan, start=1):
        layout_name = step["layout"]
        lay = L.layout_of(layout_name)
        drop_side = bool(lay.get("droppable")) and (i % 2 == 0)
        rows = 2 + (i % 7)          # 표 행 수를 슬라이드마다 바꿔 본다
        fields, drop = _fill(layout_name, i, rows=rows, drop_side=drop_side)
        slides.append({
            "section_id": step["section_id"],
            "layout": layout_name,
            "title": step["title"],
            "fields": fields,
            "drop": drop,
            "notes": "회귀 테스트 노트 %s\n두 번째 줄" % step["section_id"],
        })
    diag = build_pptx(paths.TEMPLATE, slides, out_path)
    return slides, diag


def main():
    failures = []
    tmpdir = tempfile.mkdtemp(prefix="tansan_smoke_")
    try:
        for (doc_type, lang) in sorted(L.DECK_PLANS, key=lambda k: (k[1], k[0])):
            tag = "%s_%s" % (doc_type, lang)
            path = os.path.join(tmpdir, tag + ".pptx")
            try:
                slides, diag = build_plan(doc_type, lang, path)
            except Exception as exc:                   # noqa: BLE001
                failures.append("%s 빌드 실패: %s" % (tag, exc))
                continue

            issues = verify_pptx(path, expect_slides=len(slides),
                                 doc_type=doc_type,
                                 deck={"slides": slides, "lang": lang})
            for it in issues:
                failures.append("%s | %s" % (tag, it))

            # 재현성 — 같은 입력으로 두 번 빌드하면 바이트가 같아야 한다
            again = os.path.join(tmpdir, tag + ".again.pptx")
            build_pptx(paths.TEMPLATE, slides, again)
            h1 = hashlib.sha256(open(path, "rb").read()).hexdigest()
            h2 = hashlib.sha256(open(again, "rb").read()).hexdigest()
            if h1 != h2:
                failures.append("%s 재현성 실패: 두 번 빌드한 결과가 다르다" % tag)

            print("  %-22s %2d장  파트 %d  %s"
                  % (tag, diag["slide_count"], diag["parts"],
                     "OK" if not issues and h1 == h2 else "FAIL"))
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    if failures:
        print("\n회귀 테스트 실패 — %d건" % len(failures))
        for f in failures[:40]:
            print("  - " + f)
        return 1
    print("\n회귀 테스트 통과 — 조립 계획 %d종 전부 빌드·검증·재현 확인" % len(L.DECK_PLANS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
