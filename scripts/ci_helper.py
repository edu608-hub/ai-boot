# -*- coding: utf-8 -*-
"""[사용 중단 — 이력 보존용] python-pptx 기반 텍스트·표·노트 헬퍼.

zip 재조립으로 만든 파일에서는 `slides[i].part` 매핑이 어긋나 오작동한다
(HANDOFF §7.2.1·§7.4). 대체: `scripts/tansan/pptx_engine.py` 가 도형 이름으로
직접 XML 을 치환한다 — python-pptx 를 쓰지 않는다.
"""
raise SystemExit(
    "scripts/ci_helper.py 는 사용 중단됐다. scripts/tansan/pptx_engine.py 를 쓴다."
)

import copy, os, shutil  # noqa: E402  (아래는 이력 보존용 원문)
from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn

INK = RGBColor(0x2B,0x2B,0x2B); MUTED = RGBColor(0x6E,0x6E,0x6E)
TEAL_DEEP = RGBColor(0x2E,0x8F,0x98); TEAL_DARK = RGBColor(0x1F,0x6E,0x75)
WHITE = RGBColor(0xFF,0xFF,0xFF)

TEMPLATE = "탄산오름_표준템플릿.pptx"

def load():
    return Presentation(TEMPLATE)

def subset_by_removal(template_path, keep_indexes, out_path):
    """template_path를 열어 keep_indexes 슬라이드만 남긴 파일을 out_path에 저장.
    원본 슬라이드(도형·배경·그룹·이미지·노트)를 그대로 보존한다."""
    src = load()
    # 프레젠테이션 XML의 sldIdLst에서 keep_indexes 아닌 항목 제거
    pres = src.part._element  # p:presentation
    sldIdLst = None
    for ch in pres:
        if ch.tag == qn('p:sldIdLst'):
            sldIdLst = ch
            break
    if sldIdLst is None:
        raise RuntimeError("sldIdLst not found")
    sldIds = list(sldIdLst)
    keep_set = set(keep_indexes)
    for i, sldId in enumerate(sldIds):
        if i not in keep_set:
            sldIdLst.remove(sldId)
    src.save(out_path)
    return out_path

def open_partial(out_path):
    return Presentation(out_path)

def slide_count(prs):
    return len(prs.slides._sldIdLst)

def txt(slide, key):
    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text == key:
            return sh
    return None

def fill(slide, key, text, **kw):
    sh = txt(slide, key)
    if sh is None:
        return False
    tf = sh.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.text = text
    if 'size' in kw or 'color' in kw or 'bold' in kw or 'align' in kw or 'font_name' in kw:
        for r in p.runs:
            if 'size' in kw: r.font.size = Pt(kw['size'])
            if 'color' in kw: r.font.color.rgb = kw['color']
            if 'bold' in kw: r.font.bold = kw['bold']
            if 'align' in kw: p.alignment = kw['align']
            if 'font_name' in kw: r.font.name = kw['font_name']
    return True

def bullets(slide, key, lines, size=16, color=INK, prefix="•"):
    sh = txt(slide, key)
    if sh is None:
        return False
    tf = sh.text_frame
    tf.clear()
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = (prefix + " " + line) if prefix else line
        p.space_after = Pt(6)
        for r in p.runs:
            r.font.size = Pt(size); r.font.color.rgb = color; r.font.name = "Noto Sans KR"
    return True

def remove_shape(slide, key):
    sh = txt(slide, key)
    if sh is None:
        return False
    sp = sh._element
    sp.getparent().remove(sp)
    return True

def remove_by_text(slide, sub):
    for sh in list(slide.shapes):
        if sh.has_text_frame and sub in sh.text_frame.text:
            sp = sh._element; sp.getparent().remove(sp); return True
    return False

def note(slide, text):
    slide.notes_slide.notes_text_frame.text = text

def fill_table(slide, rows, header_fill=TEAL_DEEP, size=11):
    tbl_shape = None
    for sh in slide.shapes:
        if sh.has_table:
            tbl_shape = sh; break
    if tbl_shape is None:
        return False
    tbl = tbl_shape.table
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            if ci < len(tbl.columns) and ri < len(tbl.rows):
                cell = tbl.cell(ri, ci)
                cell.text = val
                for p in cell.text_frame.paragraphs:
                    for r in p.runs:
                        r.font.size = Pt(size); r.font.name = "Noto Sans KR"
                        if ri == 0:
                            r.font.bold = True; r.font.color.rgb = WHITE
                        else:
                            r.font.color.rgb = INK
                if ri == 0:
                    cell.fill.solid(); cell.fill.fore_color.rgb = header_fill
    return True

print("ci_helper ok")
