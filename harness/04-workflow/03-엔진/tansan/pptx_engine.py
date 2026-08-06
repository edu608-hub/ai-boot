# -*- coding: utf-8 -*-
"""탄산오름 표준 템플릿 기반 .pptx 빌더 — 외부 의존성 0.

왜 python-pptx 를 쓰지 않는가
-----------------------------
`Presentation.save()` 는 슬라이드 관계(rels)를 재구성하면서 rId→slideN.xml 매핑을
바꾼다. 그 결과 (1) 슬라이드 표시 순서가 붕괴하고 (2) 같은 원본 슬라이드를 두 번
쓰면 파트가 중복되며 (3) 저장 파일이 손상된다. (HANDOFF.md 7.1/7.2.1 참조)

그래서 이 모듈은 OPC(zip) 패키지를 **처음부터 다시 조립**한다.
- 템플릿의 11개 슬라이드를 "레이아웃 부품"으로 보고, 필요한 부품을 필요한 횟수만큼
  복제해 slide1..slideN 으로 **연속 번호**를 새로 매긴다.
- 각 슬라이드마다 notesSlide 도 함께 복제해 1:1로 다시 연결한다.
- `[Content_Types].xml` 과 `docProps/app.xml` 을 실제 파트 구성에 맞춰 재생성한다.
  (템플릿 원본에는 존재하지 않는 slideMaster2~11 Override 가 남아 있어 그대로 두면
   일부 뷰어에서 복구 경고가 난다. 재생성으로 제거된다.)
- 도형은 **이름(`p:cNvPr/@name`)으로 찾는다.** 자리표시자 텍스트 매칭에 의존하지 않는다.

공개 API
--------
    build_pptx(template_path, slides, out_path) -> dict(진단 정보)

`slides` 는 아래 형태의 dict 리스트다.

    {
      "layout": "BULLETS",
      "fields": {"TITLE": "...", "BODY_BULLETS": ["a", "b"]},
      "drop":   ["IMG_SIDE"],          # 선택
      "notes":  "근거·출처 ..."          # 선택
    }
"""

from __future__ import annotations

import copy
import os
import re
import zipfile
from xml.etree import ElementTree as ET

from . import layouts as L

# ---------------------------------------------------------------------------
# 네임스페이스
# ---------------------------------------------------------------------------
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"

P = "{%s}" % NS_P
A = "{%s}" % NS_A
R = "{%s}" % NS_R
REL = "{%s}" % NS_REL

for _pfx, _uri in (("p", NS_P), ("a", NS_A), ("r", NS_R), ("p14", NS_P14)):
    ET.register_namespace(_pfx, _uri)

RT_SLIDE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"
RT_NOTES_SLIDE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide"
RT_NOTES_MASTER = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesMaster"
RT_SLIDE_MASTER = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster"
RT_SLIDE_LAYOUT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout"
RT_IMAGE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
RT_THEME = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme"
RT_PRESPROPS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/presProps"
RT_VIEWPROPS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/viewProps"
RT_TABLESTYLES = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/tableStyles"

CT_SLIDE = "application/vnd.openxmlformats-officedocument.presentationml.slide+xml"
CT_NOTES_SLIDE = "application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"

XML_DECL = b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'

# zip 엔트리 타임스탬프 고정값 (zip 형식의 최소 유효 시각).
# 같은 콘텐츠 JSON 이면 언제 빌드해도 바이트가 동일해야 한다.
FIXED_ZIP_TIME = (1980, 1, 1, 0, 0, 0)


class BuildError(RuntimeError):
    pass


# ---------------------------------------------------------------------------
# XML 헬퍼
# ---------------------------------------------------------------------------
def _xml(data: bytes) -> ET.Element:
    return ET.fromstring(data)


def _ser(el: ET.Element) -> bytes:
    return XML_DECL + ET.tostring(el, encoding="UTF-8", xml_declaration=False)


def _sp_tree(slide_root: ET.Element) -> ET.Element:
    tree = slide_root.find("%scSld/%sspTree" % (P, P))
    if tree is None:
        raise BuildError("spTree 없음")
    return tree


def _shape_name(el: ET.Element):
    nv = el.find(".//%scNvPr" % P)
    return nv.get("name") if nv is not None else None


def _iter_shapes(sp_tree: ET.Element):
    """spTree 직계 자식 중 이름 있는 도형을 (parent, element, name) 으로 순회."""
    stack = [sp_tree]
    while stack:
        parent = stack.pop()
        for child in list(parent):
            tag = child.tag
            if tag in (P + "sp", P + "pic", P + "graphicFrame", P + "cxnSp", P + "grpSp"):
                yield parent, child, _shape_name(child)
                if tag == P + "grpSp":
                    stack.append(child)


def _find_shape(sp_tree: ET.Element, name: str):
    for parent, el, nm in _iter_shapes(sp_tree):
        if nm == name:
            return parent, el
    return None, None


def _plain_runs(paragraph: ET.Element):
    return paragraph.findall(A + "r")


def _set_paragraph_text(paragraph: ET.Element, text: str):
    """단락의 첫 run 만 남기고 텍스트를 갈아끼운다. 서식(rPr)은 그대로 유지."""
    runs = _plain_runs(paragraph)
    # 줄바꿈/필드는 제거 — 한 줄 = 한 단락 원칙
    for junk_tag in (A + "br", A + "fld"):
        for junk in paragraph.findall(junk_tag):
            paragraph.remove(junk)
    if not runs:
        # run 이 없으면 endParaRPr 을 서식 원본 삼아 run 을 하나 만든다
        run = ET.SubElement(paragraph, A + "r")
        end = paragraph.find(A + "endParaRPr")
        rpr = ET.SubElement(run, A + "rPr")
        if end is not None:
            for k, v in end.attrib.items():
                rpr.set(k, v)
            for ch in list(end):
                rpr.append(copy.deepcopy(ch))
        t = ET.SubElement(run, A + "t")
        t.text = text
        # endParaRPr 은 항상 run 뒤에 와야 한다
        if end is not None:
            paragraph.remove(end)
            paragraph.append(end)
        return
    first = runs[0]
    for extra in runs[1:]:
        paragraph.remove(extra)
    t = first.find(A + "t")
    if t is None:
        t = ET.SubElement(first, A + "t")
    t.text = text


def _set_text_lines(shape: ET.Element, lines):
    """도형의 txBody 를 lines(list[str]) 로 교체. 단락 서식은 원본 단락에서 물려받는다."""
    body = shape.find(P + "txBody")
    if body is None:
        raise BuildError("txBody 없는 도형에 텍스트를 넣으려 했다: %s" % _shape_name(shape))
    protos = body.findall(A + "p")
    if not protos:
        raise BuildError("단락 원본 없음: %s" % _shape_name(shape))
    for para in protos:
        body.remove(para)
    if not lines:
        lines = [""]
    for i, line in enumerate(lines):
        proto = protos[i] if i < len(protos) else protos[-1]
        para = copy.deepcopy(proto)
        _set_paragraph_text(para, line)
        body.append(para)


def _set_cell_text(tc: ET.Element, text: str):
    body = tc.find(A + "txBody")
    if body is None:
        raise BuildError("표 셀에 txBody 없음")
    paras = body.findall(A + "p")
    if not paras:
        raise BuildError("표 셀에 단락 없음")
    for extra in paras[1:]:
        body.remove(extra)
    _set_paragraph_text(paras[0], text)


def _set_table(graphic_frame: ET.Element, rows, n_cols: int):
    tbl = graphic_frame.find(".//%stbl" % A)
    if tbl is None:
        raise BuildError("graphicFrame 안에 표가 없다")
    trs = tbl.findall(A + "tr")
    if len(trs) < 2:
        raise BuildError("표 원본 행이 2행 미만이라 복제 기준이 없다")
    header_proto, body_proto = trs[0], trs[1]
    for tr in trs:
        tbl.remove(tr)
    for ri, row in enumerate(rows):
        proto = header_proto if ri == 0 else body_proto
        new_tr = copy.deepcopy(proto)
        tcs = new_tr.findall(A + "tc")
        for ci in range(n_cols):
            if ci >= len(tcs):
                break
            val = row[ci] if ci < len(row) else ""
            _set_cell_text(tcs[ci], "" if val is None else str(val))
        tbl.append(new_tr)
    # 표 높이를 행 수에 맞춰 조정
    ext = graphic_frame.find("%sxfrm/%sext" % (P, A))
    if ext is not None:
        ext.set("cy", str(len(rows) * L.TABLE_ROW_HEIGHT_EMU))


def _drop_shape(sp_tree: ET.Element, name: str) -> bool:
    parent, el = _find_shape(sp_tree, name)
    if el is None:
        return False
    parent.remove(el)
    return True


def _widen_shape(sp_tree: ET.Element, name: str, cx: int) -> bool:
    _parent, el = _find_shape(sp_tree, name)
    if el is None:
        return False
    ext = el.find("%sspPr/%sxfrm/%sext" % (P, A, A))
    if ext is None:
        return False
    ext.set("cx", str(cx))
    return True


def _set_notes(notes_root: ET.Element, text: str):
    """notesSlide 의 body 자리표시자에 노트 텍스트를 넣는다."""
    tree = notes_root.find("%scSld/%sspTree" % (P, P))
    if tree is None:
        return False
    for sp in tree.findall(P + "sp"):
        ph = sp.find("%snvSpPr/%snvPr/%sph" % (P, P, P))
        if ph is not None and ph.get("type") == "body":
            lines = [ln for ln in str(text).split("\n")] or [""]
            _set_text_lines(sp, lines)
            return True
    return False


# ---------------------------------------------------------------------------
# 관계(rels) 헬퍼
# ---------------------------------------------------------------------------
def _parse_rels(data: bytes):
    root = _xml(data)
    out = []
    for rel in root:
        out.append(dict(Id=rel.get("Id"), Type=rel.get("Type"),
                        Target=rel.get("Target"), Mode=rel.get("TargetMode")))
    return out


def _build_rels(items) -> bytes:
    """관계 파일은 접두어 없는 기본 네임스페이스가 관례라 문자열로 직접 만든다.
    (ElementTree 로 만들면 ns0: 접두어가 붙어 도구마다 해석이 갈린다.)"""
    body = []
    for it in items:
        mode = ' TargetMode="%s"' % _esc(it["Mode"]) if it.get("Mode") else ""
        body.append('<Relationship Id="%s" Type="%s" Target="%s"%s/>'
                    % (_esc(it["Id"]), _esc(it["Type"]), _esc(it["Target"]), mode))
    xml = ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
           + "".join(body) + "</Relationships>")
    return XML_DECL + xml.encode("utf-8")


# ---------------------------------------------------------------------------
# 메인 빌더
# ---------------------------------------------------------------------------
def build_pptx(template_path: str, slides, out_path: str) -> dict:
    if not os.path.isfile(template_path):
        raise BuildError("표준 템플릿을 찾을 수 없다: %s" % template_path)
    if not slides:
        raise BuildError("슬라이드가 0장이다")

    with zipfile.ZipFile(template_path, "r") as zin:
        src = {n: zin.read(n) for n in zin.namelist() if not n.endswith("/")}

    required = ["ppt/presentation.xml", "ppt/_rels/presentation.xml.rels",
                "ppt/slideMasters/slideMaster1.xml", "ppt/slideLayouts/slideLayout1.xml",
                "ppt/notesMasters/notesMaster1.xml", "ppt/theme/theme1.xml"]
    for name in required:
        if name not in src:
            raise BuildError("템플릿에 필수 파트가 없다: %s" % name)

    out = {}          # part name -> bytes
    media_used = set()
    diag = {"slides": []}

    # ---- 1. 슬라이드 / 노트 파트 생성 -------------------------------------
    for idx, spec in enumerate(slides, start=1):
        layout_name = spec.get("layout")
        lay = L.layout_of(layout_name)
        tpl_no = lay["tpl_index"] + 1
        s_name = "ppt/slides/slide%d.xml" % tpl_no
        s_rels_name = "ppt/slides/_rels/slide%d.xml.rels" % tpl_no
        if s_name not in src:
            raise BuildError("템플릿 슬라이드 없음: %s" % s_name)

        root = _xml(src[s_name])
        tree = _sp_tree(root)

        # 1-a. drop 처리 (선택 이미지 제거 + 동반 도형 제거 + 본문 확장)
        dropped = []
        for name in spec.get("drop", []) or []:
            if name not in lay.get("droppable", ()):
                raise BuildError("슬라이드 %d: %s 는 삭제 가능한 자리표시자가 아니다" % (idx, name))
            if name in L.FIXED_SHAPES:
                raise BuildError("슬라이드 %d: 고정 요소는 삭제할 수 없다 (%s)" % (idx, name))
            _drop_shape(tree, name)
            dropped.append(name)
            for comp in lay.get("drop_companions", {}).get(name, ()):
                _drop_shape(tree, comp)
                dropped.append(comp)
            widen = lay.get("widen_on_drop", {}).get(name)
            if widen:
                _widen_shape(tree, widen[0], widen[1])

        # 1-b. 필드 채우기
        fields = spec.get("fields", {}) or {}
        for fname, value in fields.items():
            if fname in dropped:
                raise BuildError("슬라이드 %d: 삭제한 자리표시자에 값을 넣었다 (%s)" % (idx, fname))
            if fname in L.FIXED_SHAPES:
                raise BuildError("슬라이드 %d: 고정 요소는 수정할 수 없다 (%s)" % (idx, fname))
            fdef = lay["fields"].get(fname)
            if fdef is None:
                raise BuildError("슬라이드 %d(%s): 맵에 없는 자리표시자 (%s)"
                                 % (idx, layout_name, fname))
            _parent, shape = _find_shape(tree, fname)
            if shape is None:
                raise BuildError("슬라이드 %d(%s): 템플릿에서 도형을 찾지 못함 (%s)"
                                 % (idx, layout_name, fname))
            if fdef.kind == L.TABLE:
                rows = value or []
                if not rows:
                    raise BuildError("슬라이드 %d: 표가 비어 있다 (%s)" % (idx, fname))
                _set_table(shape, rows, lay.get("table_cols", 4))
            elif fdef.kind in (L.LINES, L.IMGPH):
                lines = value if isinstance(value, (list, tuple)) else [str(value)]
                _set_text_lines(shape, [str(x) for x in lines])
            else:
                _set_text_lines(shape, [str(value)])

        # 1-c. 미사용 자리표시자 검사 — 채우지도 지우지도 않은 채 남으면 안 된다
        leftovers = []
        for fname, fdef in lay["fields"].items():
            if fname in fields or fname in dropped:
                continue
            _parent, shape = _find_shape(tree, fname)
            if shape is not None:
                leftovers.append(fname)
        if leftovers:
            raise BuildError(
                "슬라이드 %d(%s): 채우지도 지우지도 않은 자리표시자가 남았다 → %s"
                % (idx, layout_name, ", ".join(sorted(leftovers))))

        out["ppt/slides/slide%d.xml" % idx] = _ser(root)

        # 1-d. 슬라이드 rels (이미지·레이아웃 유지, 노트만 재지정)
        rels = _parse_rels(src[s_rels_name]) if s_rels_name in src else []
        new_rels = []
        rid = 0
        has_notes = False
        for r in rels:
            rid += 1
            item = dict(Id="rId%d" % rid, Type=r["Type"], Target=r["Target"], Mode=r["Mode"])
            if r["Type"] == RT_NOTES_SLIDE:
                item["Target"] = "../notesSlides/notesSlide%d.xml" % idx
                has_notes = True
            if r["Type"] == RT_IMAGE:
                media_used.add(os.path.normpath(os.path.join("ppt/slides", r["Target"])).replace("\\", "/"))
            new_rels.append(item)
        if not has_notes:
            rid += 1
            new_rels.append(dict(Id="rId%d" % rid, Type=RT_NOTES_SLIDE,
                                 Target="../notesSlides/notesSlide%d.xml" % idx, Mode=None))
        # 슬라이드 XML 안의 r:embed/r:id 값은 원본 순서를 그대로 물려받으므로
        # 위에서 rId 를 1부터 다시 매길 때 순서가 보존되어야 한다.
        if [r["Id"] for r in rels] != [r["Id"] for r in new_rels[:len(rels)]]:
            # 원본 rId 가 rId1..rIdN 연속이 아니면 슬라이드 XML의 참조를 함께 고친다
            mapping = {old["Id"]: new["Id"] for old, new in zip(rels, new_rels)}
            body = out["ppt/slides/slide%d.xml" % idx].decode("utf-8")
            for old_id, new_id in sorted(mapping.items(), key=lambda kv: -len(kv[0])):
                body = re.sub(r'(r:(?:id|embed|link)=")%s(")' % re.escape(old_id),
                              lambda m, n=new_id: m.group(1) + n + m.group(2), body)
            out["ppt/slides/slide%d.xml" % idx] = body.encode("utf-8")
        out["ppt/slides/_rels/slide%d.xml.rels" % idx] = _build_rels(new_rels)

        # 1-e. 노트 슬라이드
        n_src = "ppt/notesSlides/notesSlide%d.xml" % tpl_no
        if n_src not in src:
            raise BuildError("템플릿 노트 슬라이드 없음: %s" % n_src)
        n_root = _xml(src[n_src])
        _set_notes(n_root, spec.get("notes", "") or "")
        out["ppt/notesSlides/notesSlide%d.xml" % idx] = _ser(n_root)
        out["ppt/notesSlides/_rels/notesSlide%d.xml.rels" % idx] = _build_rels([
            dict(Id="rId1", Type=RT_NOTES_MASTER, Target="../notesMasters/notesMaster1.xml", Mode=None),
            dict(Id="rId2", Type=RT_SLIDE, Target="../slides/slide%d.xml" % idx, Mode=None),
        ])

        diag["slides"].append(dict(index=idx, layout=layout_name,
                                   section_id=spec.get("section_id"),
                                   dropped=dropped, fields=sorted(fields)))

    n = len(slides)

    # ---- 2. 공통 파트 복사 -------------------------------------------------
    carry = [
        "ppt/slideMasters/slideMaster1.xml",
        "ppt/slideMasters/_rels/slideMaster1.xml.rels",
        "ppt/slideLayouts/slideLayout1.xml",
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels",
        "ppt/notesMasters/notesMaster1.xml",
        "ppt/notesMasters/_rels/notesMaster1.xml.rels",
        "ppt/theme/theme1.xml",
        "ppt/presProps.xml",
        "ppt/viewProps.xml",
        "ppt/tableStyles.xml",
        "docProps/core.xml",
    ]
    for name in carry:
        if name in src:
            out[name] = src[name]
    for name in sorted(media_used):
        if name not in src:
            raise BuildError("참조된 이미지 파트가 템플릿에 없다: %s" % name)
        out[name] = src[name]

    # ---- 3. presentation.xml + rels ---------------------------------------
    pres_rels = [dict(Id="rId1", Type=RT_SLIDE_MASTER,
                      Target="slideMasters/slideMaster1.xml", Mode=None)]
    slide_rids = []
    for i in range(1, n + 1):
        rid = "rId%d" % (i + 1)
        slide_rids.append(rid)
        pres_rels.append(dict(Id=rid, Type=RT_SLIDE,
                              Target="slides/slide%d.xml" % i, Mode=None))
    nm_rid = "rId%d" % (n + 2)
    pres_rels += [
        dict(Id=nm_rid, Type=RT_NOTES_MASTER, Target="notesMasters/notesMaster1.xml", Mode=None),
        dict(Id="rId%d" % (n + 3), Type=RT_PRESPROPS, Target="presProps.xml", Mode=None),
        dict(Id="rId%d" % (n + 4), Type=RT_VIEWPROPS, Target="viewProps.xml", Mode=None),
        dict(Id="rId%d" % (n + 5), Type=RT_THEME, Target="theme/theme1.xml", Mode=None),
        dict(Id="rId%d" % (n + 6), Type=RT_TABLESTYLES, Target="tableStyles.xml", Mode=None),
    ]
    out["ppt/_rels/presentation.xml.rels"] = _build_rels(pres_rels)

    pres = _xml(src["ppt/presentation.xml"])
    # sldMasterIdLst 는 rId1 고정
    for sm in pres.findall("%ssldMasterIdLst/%ssldMasterId" % (P, P)):
        sm.set(R + "id", "rId1")
    # sldIdLst 재작성
    old = pres.find(P + "sldIdLst")
    if old is not None:
        pres.remove(old)
    new_lst = ET.Element(P + "sldIdLst")
    for i, rid in enumerate(slide_rids):
        el = ET.SubElement(new_lst, P + "sldId")
        el.set("id", str(256 + i))
        el.set(R + "id", rid)
    # sldIdLst 는 sldMasterIdLst 바로 뒤에 와야 한다 (스키마 순서)
    children = list(pres)
    insert_at = 0
    for i, ch in enumerate(children):
        if ch.tag == P + "sldMasterIdLst":
            insert_at = i + 1
            break
    pres.insert(insert_at, new_lst)
    for nm in pres.findall("%snotesMasterIdLst/%snotesMasterId" % (P, P)):
        nm.set(R + "id", nm_rid)
    out["ppt/presentation.xml"] = _ser(pres)

    # ---- 4. [Content_Types].xml (실제로 존재하는 파트만) --------------------
    ext_ct = {"png": "image/png", "jpeg": "image/jpeg", "jpg": "image/jpeg",
              "gif": "image/gif", "svg": "image/svg+xml", "emf": "image/x-emf",
              "wmf": "image/x-wmf", "bmp": "image/bmp", "tiff": "image/tiff"}
    exts = sorted({os.path.splitext(k)[1].lstrip(".").lower() for k in out})
    ct = ['<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>']
    for e in exts:
        if e in ext_ct:
            ct.append('<Default Extension="%s" ContentType="%s"/>' % (e, ext_ct[e]))

    def ovr(part, ctype):
        ct.append('<Override PartName="%s" ContentType="%s"/>' % (part, ctype))

    ovr("/ppt/presentation.xml",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml")
    ovr("/ppt/slideMasters/slideMaster1.xml",
        "application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml")
    ovr("/ppt/slideLayouts/slideLayout1.xml",
        "application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml")
    ovr("/ppt/notesMasters/notesMaster1.xml",
        "application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml")
    for i in range(1, n + 1):
        ovr("/ppt/slides/slide%d.xml" % i, CT_SLIDE)
    for i in range(1, n + 1):
        ovr("/ppt/notesSlides/notesSlide%d.xml" % i, CT_NOTES_SLIDE)
    ovr("/ppt/presProps.xml",
        "application/vnd.openxmlformats-officedocument.presentationml.presProps+xml")
    ovr("/ppt/viewProps.xml",
        "application/vnd.openxmlformats-officedocument.presentationml.viewProps+xml")
    ovr("/ppt/theme/theme1.xml", "application/vnd.openxmlformats-officedocument.theme+xml")
    ovr("/ppt/tableStyles.xml",
        "application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml")
    ovr("/docProps/core.xml", "application/vnd.openxmlformats-package.core-properties+xml")
    ovr("/docProps/app.xml", "application/vnd.openxmlformats-officedocument.extended-properties+xml")
    out["[Content_Types].xml"] = XML_DECL + (
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        + "".join(ct) + "</Types>").encode("utf-8")

    # ---- 5. 루트 rels + app.xml -------------------------------------------
    out["_rels/.rels"] = _build_rels([
        dict(Id="rId1",
             Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties",
             Target="docProps/app.xml", Mode=None),
        dict(Id="rId2",
             Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties",
             Target="docProps/core.xml", Mode=None),
        dict(Id="rId3",
             Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument",
             Target="ppt/presentation.xml", Mode=None),
    ])
    out["docProps/app.xml"] = _app_xml(slides)

    # ---- 6. zip 쓰기 -------------------------------------------------------
    order = ["[Content_Types].xml", "_rels/.rels", "docProps/app.xml", "docProps/core.xml",
             "ppt/presentation.xml", "ppt/_rels/presentation.xml.rels"]
    rest = [k for k in out if k not in order]
    tmp_path = out_path + ".tmp"
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for name in order + sorted(rest):
            if name not in out:
                continue
            # 타임스탬프를 고정한다. 그러지 않으면 같은 입력이어도 빌드 시각에 따라
            # zip 바이트가 달라져 재현성(성공기준 E4)이 깨진다.
            info = zipfile.ZipInfo(name, date_time=FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zout.writestr(info, out[name])
    if os.path.exists(out_path):
        os.remove(out_path)
    os.rename(tmp_path, out_path)

    diag["path"] = out_path
    diag["slide_count"] = n
    diag["parts"] = len(out)
    return diag


def _app_xml(slides) -> bytes:
    n = len(slides)
    titles = []
    for i, s in enumerate(slides, start=1):
        t = s.get("title") or s.get("section_id") or ("Slide %d" % i)
        titles.append(_esc(str(t)))
    parts = ["Noto Sans KR", "Calibri", "Office Theme"] + titles
    vt = "".join("<vt:lpstr>%s</vt:lpstr>" % p for p in parts)
    doc = (
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"'
        ' xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        "<TotalTime>0</TotalTime><Words>0</Words>"
        "<Application>Tansan Oreum Deck Builder</Application>"
        "<PresentationFormat>On-screen Show (16:9)</PresentationFormat>"
        "<Paragraphs>0</Paragraphs><Slides>%d</Slides><Notes>%d</Notes>"
        "<HiddenSlides>0</HiddenSlides><MMClips>0</MMClips><ScaleCrop>false</ScaleCrop>"
        "<HeadingPairs><vt:vector size=\"6\" baseType=\"variant\">"
        "<vt:variant><vt:lpstr>Fonts Used</vt:lpstr></vt:variant><vt:variant><vt:i4>2</vt:i4></vt:variant>"
        "<vt:variant><vt:lpstr>Theme</vt:lpstr></vt:variant><vt:variant><vt:i4>1</vt:i4></vt:variant>"
        "<vt:variant><vt:lpstr>Slide Titles</vt:lpstr></vt:variant><vt:variant><vt:i4>%d</vt:i4></vt:variant>"
        "</vt:vector></HeadingPairs>"
        "<TitlesOfParts><vt:vector size=\"%d\" baseType=\"lpstr\">%s</vt:vector></TitlesOfParts>"
        "<Company>Tansan Oreum</Company><LinksUpToDate>false</LinksUpToDate>"
        "<SharedDoc>false</SharedDoc><HyperlinksChanged>false</HyperlinksChanged>"
        "<AppVersion>16.0000</AppVersion></Properties>"
    ) % (n, n, n, len(parts), vt)
    return XML_DECL + doc.encode("utf-8")


def _esc(s: str) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))
