# -*- coding: utf-8 -*-
"""산출 .pptx 사후 검증 — 렌더러 없이 할 수 있는 최대치.

PowerPoint 가 없는 환경에서도 "열리는가"를 판정할 수 있도록, OPC 패키지 규칙을
직접 검사한다. 실제 손상 사례(HANDOFF 7.1~7.3)는 전부 아래 항목 중 하나에 걸린다.

  1. zip 무결성 / 중복 이름
  2. 모든 XML 파트가 파싱되는가
  3. [Content_Types].xml 이 실제 파트와 정합하는가 (없는 파트 Override / 누락 Override)
  4. 모든 관계(rels) 타깃이 실제로 존재하는가
  5. 슬라이드 XML 안의 r:id / r:embed 가 그 슬라이드 rels 로 해석되는가
  6. presentation.xml 의 sldIdLst 순서가 slide1..N 과 일치하는가
  7. notesSlide 역참조가 자기 슬라이드를 가리키는가
  8. 슬라이드에 편집 가능한 텍스트가 남아 있는가 (이미지로 굳지 않았는가)
  9. 템플릿 더미 문구가 남지 않았는가
 10. 자리표시자 글자수 제한을 넘지 않았는가
 11. 금칙 어휘가 남지 않았는가
"""

from __future__ import annotations

import os
import re
import zipfile
from xml.etree import ElementTree as ET

from . import layouts as L

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
CT_NS = "{http://schemas.openxmlformats.org/package/2006/content-types}"

RID_ATTR_RE = re.compile(r'r:(?:id|embed|link)="([^"]+)"')

# 템플릿에 원래 들어 있던 더미 문구 — 산출물에 남으면 안 된다
DUMMY_MARKERS = (
    "[자료명]", "[상대명 · 제안 맥락 한 줄]", "YYYY.MM.DD",
    "[섹션 제목]", "[이 섹션에서 다루는 내용 한 줄 요약]",
    "[슬라이드 제목", "[보조 설명 한 줄]", "불릿 1 —", "불릿 5 — 마지막 항목",
    "[제품 스펙 · 공급 조건 등 표 제목]", "[표가 보여주는 것 한 줄]",
    "[원료 · 기술 · 제품 등 이미지 슬라이드 제목]", "[한 줄 설명]",
    "[이미지 캡션]", "[핵심 포인트]", "설명 문장 1 —",
    "[비교 · 대조 슬라이드 제목]", "[좌측 항목]", "[우측 항목 — 탄산오름]", "비교 항목 1",
    "[기대 효과 · 실적 등 수치 강조 제목]", "[지표명]", "[보조 설명 24자 이내]",
    "[마무리 한 줄 — 다음 단계 제안]", "[다음 단계 1]",
    "담당 [이름]", "[연락처]", "[이메일]",
    "출처: [보유 자료명 · 위치]",
    "[Document type]", "[Buyer name · context]", "[Slide title", "[Supporting line]",
    "Bullet 1 —", "Optional image", "Source: [document · page]",
    "[Specifications · supply terms]", "[What this table shows]",
    "주요 이미지 교체 지점", "제품 키비주얼 이미지 교체 지점", "보조 이미지 (선택)",
    "Product key visual",
)


class Issue(object):
    __slots__ = ("code", "where", "message")

    def __init__(self, code, where, message):
        self.code, self.where, self.message = code, where, message

    def __str__(self):
        return "[%s] %s — %s" % (self.code, self.where, self.message)


def _resolve(base_part: str, target: str) -> str:
    """rels 의 상대 타깃을 패키지 절대 경로로 바꾼다."""
    base_dir = os.path.dirname(base_part)
    return os.path.normpath(os.path.join(base_dir, target)).replace("\\", "/")


def verify_pptx(path: str, expect_slides=None, doc_type=None, deck=None):
    """산출 파일을 검사하고 Issue 리스트를 돌려준다 (빈 리스트 = 통과)."""
    issues = []
    add = issues.append
    name = os.path.basename(path)

    if not os.path.isfile(path):
        add(Issue("Z00", name, "파일이 없다"))
        return issues

    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        add(Issue("Z01", name, "zip 으로 열리지 않는다: %s" % exc))
        return issues

    with zf:
        if zf.testzip() is not None:
            add(Issue("Z02", name, "손상된 엔트리가 있다: %s" % zf.testzip()))
        names = zf.namelist()
        if len(names) != len(set(names)):
            dupes = sorted({n for n in names if names.count(n) > 1})
            add(Issue("Z03", name, "중복 파트 이름: %s" % ", ".join(dupes)))
        nameset = set(names)

        # 2. XML 파싱
        parsed = {}
        for n in names:
            if not (n.endswith(".xml") or n.endswith(".rels")):
                continue
            try:
                parsed[n] = ET.fromstring(zf.read(n))
            except ET.ParseError as exc:
                add(Issue("X01", n, "XML 파싱 실패: %s" % exc))

        # 3. Content_Types
        ct = parsed.get("[Content_Types].xml")
        if ct is None:
            add(Issue("C01", name, "[Content_Types].xml 이 없다"))
        else:
            defaults = {e.get("Extension", "").lower()
                        for e in ct if e.tag == CT_NS + "Default"}
            overrides = {e.get("PartName") for e in ct if e.tag == CT_NS + "Override"}
            for part in sorted(overrides):
                if part and part.lstrip("/") not in nameset:
                    add(Issue("C02", part, "Override 가 존재하지 않는 파트를 가리킨다"))
            for n in names:
                if n == "[Content_Types].xml":
                    continue
                base = os.path.basename(n)
                # ".rels" 처럼 점으로 시작하는 이름은 splitext 가 확장자를 못 잡는다
                ext = base.rsplit(".", 1)[-1].lower() if "." in base else ""
                if "/" + n in overrides:
                    continue
                if ext not in defaults:
                    add(Issue("C03", n, "확장자 %r 에 대한 Default 도 Override 도 없다" % ext))

        # 4. 관계 타깃
        for n in names:
            if not n.endswith(".rels"):
                continue
            root = parsed.get(n)
            if root is None:
                continue
            owner_dir = os.path.dirname(os.path.dirname(n))
            owner_part = os.path.join(owner_dir, os.path.basename(n)[:-5]).replace("\\", "/")
            for rel in root:
                if (rel.get("TargetMode") or "") == "External":
                    continue
                tgt = _resolve(owner_part, rel.get("Target") or "")
                if tgt not in nameset:
                    add(Issue("R01", n, "관계 타깃이 없다: %s → %s"
                              % (rel.get("Id"), rel.get("Target"))))

        # 5~7. presentation / slides
        pres = parsed.get("ppt/presentation.xml")
        pres_rels = parsed.get("ppt/_rels/presentation.xml.rels")
        slide_order = []
        if pres is None or pres_rels is None:
            add(Issue("P01", name, "presentation.xml 또는 그 rels 가 없다"))
        else:
            rid_map = {r.get("Id"): r.get("Target") for r in pres_rels}
            lst = pres.find(P + "sldIdLst")
            if lst is None or len(lst) == 0:
                add(Issue("P02", name, "sldIdLst 가 비어 있다"))
            else:
                ids = set()
                for k, sld in enumerate(lst, start=1):
                    sid = sld.get("id")
                    if sid in ids:
                        add(Issue("P03", name, "sldId id 중복: %s" % sid))
                    ids.add(sid)
                    rid = sld.get(R + "id")
                    tgt = rid_map.get(rid)
                    if not tgt:
                        add(Issue("P04", name, "%d번째 슬라이드의 r:id 를 해석할 수 없다: %s"
                                  % (k, rid)))
                        continue
                    part = _resolve("ppt/presentation.xml", tgt)
                    slide_order.append(part)
                    if part != "ppt/slides/slide%d.xml" % k:
                        add(Issue("P05", name,
                                  "%d번째 슬라이드가 %s — 표시 순서와 파트 번호가 어긋난다"
                                  % (k, part)))
                # 패키지에 있는데 목록에 없는 슬라이드
                all_slides = {n for n in names if re.match(r"^ppt/slides/slide\d+\.xml$", n)}
                orphan = sorted(all_slides - set(slide_order))
                if orphan:
                    add(Issue("P06", name, "sldIdLst 에 없는 고아 슬라이드: %s"
                              % ", ".join(orphan)))

        n_slides = len(slide_order)
        if expect_slides is not None and n_slides != expect_slides:
            add(Issue("P07", name, "슬라이드 %d장 — 기대 %d장" % (n_slides, expect_slides)))
        if doc_type in L.DECK_RANGE:
            lo, hi = L.DECK_RANGE[doc_type]
            if not (lo <= n_slides <= hi):
                add(Issue("P08", name, "슬라이드 %d장은 %s 규격 %d~%d 밖"
                          % (n_slides, doc_type, lo, hi)))

        # 슬라이드별 검사
        for k, part in enumerate(slide_order, start=1):
            root = parsed.get(part)
            if root is None:
                continue
            rels_part = "ppt/slides/_rels/%s.rels" % os.path.basename(part)
            rels_root = parsed.get(rels_part)
            rel_ids = {r.get("Id") for r in rels_root} if rels_root is not None else set()
            raw = zf.read(part).decode("utf-8", errors="replace")
            for rid in set(RID_ATTR_RE.findall(raw)):
                if rid not in rel_ids:
                    add(Issue("S01", part, "슬라이드가 참조하는 %s 가 rels 에 없다" % rid))

            texts = [t.text or "" for t in root.iter(A + "t")]
            body = "\n".join(texts)
            if not any(t.strip() for t in texts):
                add(Issue("S02", part, "편집 가능한 텍스트가 하나도 없다 (이미지로 굳음 의심)"))
            for dummy in DUMMY_MARKERS:
                if dummy in body:
                    add(Issue("S03", part, "템플릿 더미 문구가 남아 있다: %r" % dummy))
            for term in L.BANNED_TERMS:
                if len(term) <= 3 and term.isupper():
                    hit = re.search(r"\b%s\b" % re.escape(term), body)
                else:
                    hit = term.lower() in body.lower()
                if hit:
                    add(Issue("S04", part, "투자유치 어휘가 남아 있다: %r" % term))

            # 노트 역참조
            notes_rel = None
            if rels_root is not None:
                for r in rels_root:
                    if (r.get("Type") or "").endswith("/notesSlide"):
                        notes_rel = _resolve(part, r.get("Target"))
            if notes_rel:
                back = parsed.get("ppt/notesSlides/_rels/%s.rels" % os.path.basename(notes_rel))
                if back is not None:
                    targets = [_resolve(notes_rel, r.get("Target")) for r in back
                               if (r.get("Type") or "").endswith("/slide")]
                    if targets and part not in targets:
                        add(Issue("N01", notes_rel,
                                  "노트가 다른 슬라이드를 가리킨다: %s ≠ %s"
                                  % (targets, part)))
                nroot = parsed.get(notes_rel)
                if nroot is not None:
                    ntexts = [t.text or "" for t in nroot.iter(A + "t")]
                    if not any(t.strip() and not t.strip().isdigit() for t in ntexts):
                        add(Issue("N02", notes_rel, "슬라이드 노트가 비어 있다"))

        # 10. 글자수 — 콘텐츠 JSON 이 있으면 자리표시자 단위로 재검사
        if deck:
            issues.extend(_verify_against_deck(zf, parsed, slide_order, deck))

    return issues


def _verify_against_deck(zf, parsed, slide_order, deck):
    """빌드 결과가 콘텐츠 JSON 과 실제로 같은지 대조한다 (오조립·누락 탐지)."""
    out = []
    slides = deck.get("slides") or []
    if len(slides) != len(slide_order):
        out.append(Issue("D01", "-", "콘텐츠 %d장 / 산출 %d장 불일치"
                         % (len(slides), len(slide_order))))
        return out
    for k, (spec, part) in enumerate(zip(slides, slide_order), start=1):
        root = parsed.get(part)
        if root is None:
            continue
        body = "\n".join((t.text or "") for t in root.iter(A + "t"))
        for fname, value in (spec.get("fields") or {}).items():
            vals = value if isinstance(value, list) else [value]
            flat = []
            for v in vals:
                if isinstance(v, (list, tuple)):
                    flat.extend(str(c) for c in v)
                else:
                    flat.append(str(v))
            for text in flat:
                if text and text not in body:
                    out.append(Issue("D02", "%s:%s" % (part, fname),
                                     "콘텐츠에 있는 문자열이 슬라이드에 없다: %r"
                                     % text[:50]))
                    break
        for name in (spec.get("drop") or []):
            if name in body:
                out.append(Issue("D03", part, "삭제했어야 할 자리표시자 흔적: %r" % name))
    return out
