# -*- coding: utf-8 -*-
"""하네스 자기 점검 — 문서·코드·템플릿이 서로 어긋나지 않았는지 본다.

    python -m scripts.selfcheck

검사 항목
  1. 원천 3종 존재
  2. 템플릿 슬라이드 11장 ↔ 레지스트리 tpl_index 대응
  3. 레지스트리에 적힌 자리표시자가 템플릿 도형 이름으로 실제 존재
  4. 템플릿에 있는데 레지스트리에도 FIXED 목록에도 없는 도형 (누락 탐지)
  5. 조립 계획의 레이아웃·논리 ID·장수가 규격 범위 안
  6. brand-messages.md 표준 문구가 글자수 제한 안에 들어감
  7. counterpart-playbook.md 규칙이 4유형 × 3슬라이드 = 12건 모두 존재
  8. spec 문서 존재

종료 코드: 0 정상 / 1 불일치
"""

from __future__ import annotations

import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scripts.tansan import layouts as L      # noqa: E402
from scripts.tansan import paths             # noqa: E402
from scripts.tansan import rules as RULES    # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

SPEC_DOCS = ("spec.md", "pipeline.md", "deck-plans.md", "content-schema.md",
             "brand-messages.md", "counterpart-playbook.md", "checklist-21.md")


def template_shapes():
    """템플릿 슬라이드별 도형 이름 집합 + 표 존재 여부."""
    with zipfile.ZipFile(paths.TEMPLATE) as zf:
        pres = ET.fromstring(zf.read("ppt/presentation.xml"))
        rels = {r.get("Id"): r.get("Target")
                for r in ET.fromstring(zf.read("ppt/_rels/presentation.xml.rels"))}
        order = []
        for sld in pres.find(P + "sldIdLst"):
            order.append(rels[sld.get(R + "id")])
        out = []
        for target in order:
            root = ET.fromstring(zf.read("ppt/" + target))
            names = set()
            tables = set()
            for el in root.iter():
                if el.tag in (P + "sp", P + "pic", P + "graphicFrame"):
                    nv = el.find(".//" + P + "cNvPr")
                    if nv is not None and nv.get("name"):
                        names.add(nv.get("name"))
                        if el.tag == P + "graphicFrame" and el.find(".//" + A + "tbl") is not None:
                            tables.add(nv.get("name"))
            out.append((names, tables))
        return out


def main():
    problems = []

    # 1. 원천
    missing = paths.missing_sources()
    for m in missing:
        problems.append("원천 자료 없음: %s" % m)
    if missing:
        _report(problems)
        return 1

    # 8. spec 문서
    for doc in SPEC_DOCS:
        p = os.path.join(paths.SPEC_DIR, doc)
        if not os.path.isfile(p):
            problems.append("규격 문서 없음: spec/%s" % doc)

    # 2~4. 템플릿 ↔ 레지스트리
    slides = template_shapes()
    if len(slides) != 11:
        problems.append("템플릿 슬라이드가 11장이 아니다: %d장" % len(slides))

    covered = {}
    for lay_name, lay in L.LAYOUTS.items():
        idx = lay["tpl_index"]
        if idx >= len(slides):
            problems.append("%s 의 tpl_index %d 가 템플릿 범위를 넘는다" % (lay_name, idx))
            continue
        names, tables = slides[idx]
        covered.setdefault(idx, set()).update(lay["fields"].keys())
        for fname, fdef in lay["fields"].items():
            if fname not in names:
                problems.append("%s: 템플릿 슬라이드 %d 에 도형 %r 가 없다"
                                % (lay_name, idx + 1, fname))
            if fdef.kind == L.TABLE and fname not in tables:
                problems.append("%s: %r 는 표여야 하는데 템플릿에서 표가 아니다"
                                % (lay_name, fname))
        for name in lay.get("droppable", ()):
            if name not in lay["fields"]:
                problems.append("%s: droppable %r 가 fields 에 없다" % (lay_name, name))
        for name, comps in (lay.get("drop_companions") or {}).items():
            for comp in comps:
                if comp not in names:
                    problems.append("%s: 동반 삭제 대상 %r 가 템플릿에 없다" % (lay_name, comp))

    for idx, (names, _tables) in enumerate(slides):
        known = covered.get(idx, set()) | L.FIXED_SHAPES
        unknown = sorted(n for n in names if n not in known)
        if unknown:
            problems.append("템플릿 슬라이드 %d 에 레지스트리에도 고정목록에도 없는 도형: %s"
                            % (idx + 1, ", ".join(unknown)))

    # 5. 조립 계획
    for (doc_type, lang), plan in L.DECK_PLANS.items():
        lo, hi = L.DECK_RANGE[doc_type]
        if not (lo <= len(plan) <= hi):
            problems.append("%s(%s) 조립 계획 %d장 — 규격 %d~%d 밖"
                            % (doc_type, lang, len(plan), lo, hi))
        seen = set()
        for s in plan:
            if s["section_id"] in seen:
                problems.append("%s(%s): 논리 ID 중복 %s" % (doc_type, lang, s["section_id"]))
            seen.add(s["section_id"])
            lay = L.LAYOUTS.get(s["layout"])
            if lay is None:
                problems.append("%s(%s): 없는 레이아웃 %s" % (doc_type, lang, s["layout"]))
            elif lay["lang"] != lang:
                problems.append("%s(%s): %s 는 %s 전용 레이아웃"
                                % (doc_type, lang, s["layout"], lay["lang"]))
            for alt in s["alt"]:
                if alt not in L.LAYOUTS:
                    problems.append("%s(%s): 없는 대체 레이아웃 %s" % (doc_type, lang, alt))
        if doc_type == "B2B제안서":
            for need in L.B2B_CUSTOM_SECTIONS:
                if need not in seen:
                    problems.append("%s(%s): 상대 맞춤 강제 슬라이드 %s 누락"
                                    % (doc_type, lang, need))

    # 6. 브랜드 문구 글자수
    try:
        brand = RULES.brand_messages()
        for lang, limit, key in (("ko", 30, "BODY_BULLETS"), ("en", 60, "BODY_BULLETS_EN")):
            for msg in brand[lang]:
                if len(msg) > limit:
                    problems.append("브랜드 문구가 %s 제한 %d자 초과 (%d자): %s"
                                    % (key, limit, len(msg), msg))
    except Exception as exc:                      # noqa: BLE001
        problems.append("brand-messages.md 판독 실패: %s" % exc)

    # 7. 상대 유형 규칙
    try:
        cprules = RULES.counterpart_rules()
        for code in RULES.CODE_TYPE:
            for sid in L.B2B_CUSTOM_SECTIONS:
                if (code, sid) not in cprules:
                    problems.append("counterpart-playbook: (%s, %s) 규칙 없음" % (code, sid))
    except Exception as exc:                      # noqa: BLE001
        problems.append("counterpart-playbook.md 판독 실패: %s" % exc)

    return _report(problems)


def _report(problems):
    if problems:
        print("자기 점검 실패 — %d건" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("자기 점검 통과 — 템플릿 11종 · 레이아웃 %d종 · 조립계획 %d종 정합"
          % (len(L.LAYOUTS), len(L.DECK_PLANS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
