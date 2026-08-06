# -*- coding: utf-8 -*-
"""[사용 중단 — 이력 보존용] 탄산오름 3종 생성 1세대 엔진.

이 파일을 실행하지 마라. 대체본은 `scripts/tansan/pptx_engine.py` 다.

남아 있는 문제 (그래서 대체되었다)
  - `[Content_Types].xml` 을 갱신하지 않아 복제한 slideN.xml 에 Override 가 없다
  - notesSlide 를 복제하지 않아 여러 슬라이드가 같은 노트를 가리킨다
  - python-pptx 를 임포트하므로 설치 없이는 동작하지 않는다
  - 채우기를 python-pptx 로 하면 `slides[i].part` 매핑이 어긋난다 (HANDOFF §7.2.1)

새 엔진은 외부 의존성 없이 OPC 패키지를 처음부터 재조립하고,
`scripts/smoke_test.py` 로 6개 조립 계획 전부를 회귀 검증한다.
"""
raise SystemExit(
    "scripts/engine.py 는 사용 중단됐다. "
    "`python -m scripts.build_all --run runs/<잡>` 을 쓴다."
)
import datetime, io, re, zipfile
from xml.etree import ElementTree as ET
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx import Presentation
from pptx.oxml.ns import qn

TODAY = datetime.date(2026, 8, 6)
DATE_STR = TODAY.strftime("%Y.%m.%d")
DATE_FILE = TODAY.strftime("%Y%m%d")
INK = RGBColor(0x2B,0x2B,0x2B); MUTED = RGBColor(0x6E,0x6E,0x6E)
TEAL_DEEP = RGBColor(0x2E,0x8F,0x98); TEAL_DARK = RGBColor(0x1F,0x6E,0x75)
WHITE = RGBColor(0xFF,0xFF,0xFF)

TEMPLATE = "탄산오름_표준템플릿.pptx"
_NS_P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
_NS_R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
_NS_REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
P = '{%s}' % _NS_P
R = '{%s}' % _NS_R
REL = '{%s}' % _NS_REL
REL_TYPE_SLIDE = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide'
_SLIDE_RE = re.compile(r'^slides/slide(\d+)\.xml$')

def _parse_xml(data_bytes):
    try:
        return ET.fromstring(data_bytes)
    except Exception:
        return ET.fromstring(data_bytes.replace(b'ns0:', b'').replace(b'ns1:', b''))

def build_zip(seq, out_path, slide_data=None):
    """템플릿 zip을 읽어 seq 순서의 슬라이드만 남긴 새 pptx를 만든다.
    slide_data: dict of slideN.xml -> 새 바이트 (채우기용). None이면 원본 유지."""
    zin = zipfile.ZipFile(TEMPLATE, 'r')
    names = zin.namelist()
    data = {n: zin.read(n) for n in names}
    zin.close()

    pres_xml = data['ppt/presentation.xml']
    rels_xml = data['ppt/_rels/presentation.xml.rels']

    rels_tree = _parse_xml(rels_xml)
    id_to_target = {}
    id_to_type = {}
    max_rid = 0
    for rel in rels_tree:
        rid = rel.get('Id'); tgt = rel.get('Target'); typ = rel.get('Type')
        id_to_target[rid] = tgt; id_to_type[rid] = typ
        m = re.match(r'rId(\d+)', rid or '')
        if m: max_rid = max(max_rid, int(m.group(1)))

    tmpl_to_target = {}; tmpl_to_rid = {}
    for rid, tgt in id_to_target.items():
        m = _SLIDE_RE.match(tgt or '')
        if m:
            idx = int(m.group(1)) - 1
            tmpl_to_target[idx] = tgt; tmpl_to_rid[idx] = rid

    # 새 slide 파트 번호 (템플릿에 없는 것)
    existing_slide_nums = set()
    for tgt in tmpl_to_target.values():
        m = _SLIDE_RE.match(tgt)
        if m: existing_slide_nums.add(int(m.group(1)))
    next_slide_num = max(existing_slide_nums) + 1 if existing_slide_nums else 12

    rels_add = []   # (rId, Type, Target, new_slide_num_or_None)
    seq_rid = []
    last_used_rid = {}
    next_rid = max_rid + 1
    for seq_idx in seq:
        if seq_idx not in tmpl_to_target:
            raise RuntimeError(f"템플릿에 없는 슬라이드: {seq_idx}")
        tgt = tmpl_to_target[seq_idx]
        if seq_idx not in last_used_rid:
            rid = tmpl_to_rid[seq_idx]
            last_used_rid[seq_idx] = rid
            seq_rid.append(rid)
        else:
            # 복제: 새 rId + 새 slide 파트
            new_slide_num = next_slide_num; next_slide_num += 1
            new_rid = f'rId{next_rid}'; next_rid += 1
            new_tgt = f'slides/slide{new_slide_num}.xml'
            # 원본 slideN.xml 내용을 새 slideM.xml로 복사
            src_num = int(tgt.split('/')[-1].replace('slide','').replace('.xml',''))
            src_name = f'ppt/slides/slide{src_num}.xml'
            new_name = f'ppt/slides/slide{new_slide_num}.xml'
            data[new_name] = data[src_name]
            # 새 slide의 _rels도 복사 (이미지 참조 등 유지)
            src_rels_name = f'ppt/slides/_rels/slide{src_num}.xml.rels'
            new_rels_name = f'ppt/slides/_rels/slide{new_slide_num}.xml.rels'
            if src_rels_name in data:
                data[new_rels_name] = data[src_rels_name]
            # rels에 새 관계 추가
            rels_add.append((new_rid, REL_TYPE_SLIDE, new_tgt))
            last_used_rid[seq_idx] = new_rid
            seq_rid.append(new_rid)

    # slide_data에서 새 slide 파일 내용이 있으면 오버라이드
    if slide_data:
        for name, content in slide_data.items():
            data[name] = content

    # sldIdLst 구축
    sldId_lst = ET.Element(f'{P}sldIdLst')
    next_id = 200
    for rid in seq_rid:
        sldId = ET.SubElement(sldId_lst, f'{P}sldId')
        sldId.set('id', str(next_id)); next_id += 1
        sldId.set(f'{R}id', rid)

    pres_tree = _parse_xml(pres_xml)
    old_lst = None
    for ch in pres_tree:
        if ch.tag == f'{P}sldIdLst':
            old_lst = ch; break
    if old_lst is None:
        raise RuntimeError("sldIdLst 없음")
    pres_tree.remove(old_lst)
    pres_tree.append(sldId_lst)
    new_pres_xml = b"<?xml version='1.0' encoding='UTF-8'?>\r\n" + ET.tostring(pres_tree, encoding='UTF-8')

    rels_tree2 = _parse_xml(rels_xml)
    for (rid, typ, tgt) in rels_add:
        rel = ET.SubElement(rels_tree2, f'{REL}Relationship')
        rel.set('Id', rid); rel.set('Type', typ); rel.set('Target', tgt)
    new_rels_xml = b"<?xml version='1.0' encoding='UTF-8'?>\r\n" + ET.tostring(rels_tree2, encoding='UTF-8')

    data['ppt/presentation.xml'] = new_pres_xml
    data['ppt/_rels/presentation.xml.rels'] = new_rels_xml

    zout = zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED)
    for n in names:
        zout.writestr(n, data[n])
    # 새로 추가된 slide 파일들도 포함
    extra_names = [n for n in data if n not in set(names)]
    for n in extra_names:
        zout.writestr(n, data[n])
    zout.close()
    return out_path

def _slide_part_of(prs, idx):
    """prs.slides[idx]의 실제 파트(part) 객체."""
    return prs.slides[idx].part

print("engine ready")
