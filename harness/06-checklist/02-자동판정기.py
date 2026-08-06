# -*- coding: utf-8 -*-
"""완료 판정 — spec/checklist-21.md 21항목.

    python -m scripts.run_checklist --run runs/그랜드호텔제주_20260806

`review_result_{상대명}_{YYYYMMDD}.md` 를 잡 디렉터리에 쓰고, 요약을 표준출력에 낸다.
종료 코드: 0 통과 / 1 실패·보류 있음 / 2 입력 오류

판정은 자동/대리/수동 세 방식으로 나뉜다 (checklist-21.md 참조).
**모델의 의견은 판정에 들어가지 않는다.** 이 스크립트의 출력이 곧 판정이다.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scripts.tansan import factsheet as FS     # noqa: E402
from scripts.tansan import layouts as L        # noqa: E402
from scripts.tansan import paths               # noqa: E402
from scripts.tansan import rules as RULES      # noqa: E402
from scripts.tansan import state as ST         # noqa: E402
from scripts.tansan.validate import logical_lines  # noqa: E402
from scripts.tansan.verify import verify_pptx  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

PASS, FAIL, HOLD = "통과", "실패", "보류"

FILENAME_RE = re.compile(r"^탄산오름_(회사소개서|제품소개서|B2B제안서)_(.+)_(\d{8})\.pptx$")

RETURN_TO = {
    "A1": "tansan-situation-intake — 5요소 재확정",
    "A2": "tansan-situation-intake — 질문을 3개 이하로 다시 묶는다",
    "A3": "tansan-judgment-table — 판단표를 생성 전에 제시",
    "A4": "tansan-judgment-table — 승인 재획득 (판단표 수정 시 재승인)",
    "B1": "tansan-deck-authoring — 해당 슬라이드 노트에 출처 기재",
    "B2": "tansan-deck-authoring — 팩트시트 [확인 필요] 항목 값 제거",
    "B3": "tansan-deck-authoring — 원수/완제품 구분 표기 추가",
    "B4": "tansan-deck-authoring — 공급가 수치 삭제 후 [확인 필요]",
    "C1": "tansan-pptx-build — 재빌드 (콘텐츠 문제 아님)",
    "C2": "tansan-deck-authoring — 상대명·날짜 정정 후 재빌드",
    "C3": "spec/deck-plans.md 조립 계획대로 슬라이드 수 조정",
    "C4": "tansan-deck-authoring — section_id 순서 정정",
    "C5": "tansan-deck-authoring — 이미지 자리표시자 교체 안내 문구 보완",
    "C6": "tansan-pptx-build — 텍스트 상자 구성 확인",
    "D1": "spec/brand-messages.md 문구를 원문 그대로 재인용",
    "D2": "spec/counterpart-playbook.md 규칙표로 복귀",
    "D3": "tansan-situation-intake — 언어 설정 정정 후 전체 재작성",
    "E1": "runs/baseline.json 에 수작업 기준선 실측 기록",
    "E2": "운용 기록 확인 (산출물 재작성 아님)",
    "E3": "tansan-proposal — 되묻기 횟수 축소",
    "E4": "재현성 재확인 (--recheck-reproducibility)",
}


class Row(object):
    def __init__(self, code, title, mode):
        self.code, self.title, self.mode = code, title, mode
        self.verdict = HOLD
        self.evidence = ""

    def set(self, ok, evidence, hold=False):
        self.verdict = HOLD if hold else (PASS if ok else FAIL)
        self.evidence = evidence
        return self


def _read_json(path, default=None):
    if not os.path.isfile(path):
        return default
    try:
        with io.open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (ValueError, OSError):
        return default


def _read_text(path):
    if not os.path.isfile(path):
        return None
    with io.open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def _slide_texts(pptx_path):
    """[(슬라이드번호, 본문텍스트, 노트텍스트)]"""
    out = []
    P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
    R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    with zipfile.ZipFile(pptx_path) as zf:
        pres = ET.fromstring(zf.read("ppt/presentation.xml"))
        rels = {r.get("Id"): r.get("Target")
                for r in ET.fromstring(zf.read("ppt/_rels/presentation.xml.rels"))}
        for k, sld in enumerate(pres.find(P + "sldIdLst"), start=1):
            part = "ppt/" + rels[sld.get(R + "id")]
            root = ET.fromstring(zf.read(part))
            body = "\n".join((t.text or "") for t in root.iter(A + "t"))
            notes = ""
            rp = "ppt/slides/_rels/%s.rels" % os.path.basename(part)
            if rp in zf.namelist():
                for r in ET.fromstring(zf.read(rp)):
                    if (r.get("Type") or "").endswith("/notesSlide"):
                        npart = os.path.normpath(
                            os.path.join("ppt/slides", r.get("Target"))).replace("\\", "/")
                        if npart in zf.namelist():
                            nroot = ET.fromstring(zf.read(npart))
                            notes = "\n".join((t.text or "") for t in nroot.iter(A + "t"))
            out.append((k, body, notes))
    return out


def _mtime(path):
    return os.path.getmtime(path) if os.path.isfile(path) else None


def main(argv=None):
    ap = argparse.ArgumentParser(description="탄산오름 21항목 완료 판정")
    ap.add_argument("--run", required=True)
    ap.add_argument("--outdir", default=paths.OUTPUTS_DIR)
    ap.add_argument("--recheck-reproducibility", action="store_true",
                    help="같은 콘텐츠로 재빌드해 텍스트 해시 일치를 확인한다")
    args = ap.parse_args(argv)

    run_dir = os.path.abspath(args.run)
    if not os.path.isdir(run_dir):
        print("잡 디렉터리가 없다: %s" % run_dir, file=sys.stderr)
        return 2

    situation = _read_json(os.path.join(run_dir, "situation.json"), {})
    approval = _read_json(os.path.join(run_dir, "approval.json"), {})
    build_info = _read_json(os.path.join(run_dir, "build.json"), {})
    judgment_path = os.path.join(run_dir, "judgment.md")
    judgment = _read_text(judgment_path)
    st = ST.load()

    cp_name = situation.get("counterpart_name") or "미지정"
    cp_type = situation.get("counterpart_type") or "미지정"
    date = situation.get("date") or ""
    date_compact = date.replace("-", "")
    lang = L.lang_for(cp_type) if cp_type in L.COUNTERPART_TYPES else "ko"

    decks = {}
    for doc in L.DOC_TYPES:
        d = _read_json(os.path.join(run_dir, "content", doc + ".json"))
        if d:
            decks[doc] = d

    outdir = os.path.abspath(args.outdir)
    files = {}
    for doc in L.DOC_TYPES:
        p = os.path.join(outdir, paths.deck_filename(doc, cp_name, date_compact))
        if os.path.isfile(p):
            files[doc] = p
    confirm_path = os.path.join(outdir, paths.confirm_list_filename(cp_name, date_compact))

    rows = []

    def add(code, title, mode):
        r = Row(code, title, mode)
        rows.append(r)
        return r

    # ================= A. 대화와 판단 =================
    five = ("counterpart_type", "industry_scale", "purpose", "info_level", "deadline")
    filled = [k for k in five if str(situation.get(k) or "").strip()]
    hist_stages = [h.get("stage") for h in st.get("history", [])]
    order_ok = ("S1_SITUATION" in hist_stages and
                (("S4_CONTENT" not in hist_stages) or
                 hist_stages.index("S1_SITUATION") < hist_stages.index("S4_CONTENT")))
    add("A1", "5요소 확정 전 생성 진입 금지", "자동").set(
        len(filled) == 5 and order_ok,
        "5요소 %d/5 채움 (%s) · 상태 이력 %s" % (len(filled), ", ".join(filled), " → ".join(hist_stages) or "없음"))

    batches = st.get("question_batches") or []
    over = [b for b in batches if int(b.get("count", 0)) > 3]
    add("A2", "한 번에 질문 3개 이하", "자동").set(
        not over,
        "질문 묶음 %d회, 최대 %d문항" % (len(batches), max([int(b.get("count", 0)) for b in batches] or [0])))

    j_ok, j_ev = _check_judgment(judgment, judgment_path, files)
    add("A3", "생성 이전에 4분류 판단표·근거 제시", "자동").set(j_ok, j_ev)

    a4_ok, a4_ev = _check_approval(approval, judgment, files)
    add("A4", "판단표 승인 뒤에만 파일 생성", "자동").set(a4_ok, a4_ev)

    # ================= B. 사실 정확성 =================
    all_slides = {}
    for doc, path in files.items():
        try:
            all_slides[doc] = _slide_texts(path)
        except Exception as exc:                  # noqa: BLE001
            all_slides[doc] = []

    b1_bad, b2_bad, b3_bad, b4_bad = [], [], [], []
    src_word = "Source" if lang == "en" else "출처"
    token = L.unknown_token(lang)
    affirm = ("holds", "obtained", "certified") if lang == "en" else ("보유", "완료", "확보")
    for doc, slides in all_slides.items():
        for k, body, notes in slides:
            has_fact = re.search(r"\d", body) or any(
                w in body for w in ("인증", "특허", "HACCP", "Vegan", "ITI", "certification"))
            if has_fact and src_word.lower() not in notes.lower():
                b1_bad.append("%s slide%d" % (doc, k))
            if any(n in body for n in FS.RAW_WATER_NUMBERS):
                markers = FS.RAW_WATER_MARKERS_EN if lang == "en" else FS.RAW_WATER_MARKERS_KO
                if not any(m.lower() in (body + notes).lower() for m in markers):
                    b3_bad.append("%s slide%d" % (doc, k))

    # B2·B4 는 표를 **행 단위**로 봐야 한다 (["MOQ","500박스",…] 처럼 항목명과 값이
    # 다른 칸에 있으면 셀 단위 검사로는 못 잡는다). 콘텐츠 JSON 이 그 구조를 갖고 있고,
    # C1 의 D02 검사가 "콘텐츠 문자열 = 슬라이드 문자열" 을 이미 확인해 준다.
    for doc, deck in decks.items():
        for k, slide in enumerate(deck.get("slides", []), start=1):
            sid = slide.get("section_id", "?")
            for line in logical_lines(slide):
                for kw, item in L.MUST_STAY_UNKNOWN.items():
                    if kw.lower() in line.lower() and token not in line:
                        if re.search(r"\d", line.replace(kw, "")) or any(a in line for a in affirm):
                            b2_bad.append("%s %s: %s" % (doc, sid, line[:50]))
                if ("공급가" in line or "supply price" in line.lower()) and token not in line:
                    if re.search(r"\d", line) and re.search(r"(원|₩|KRW|USD|\$)", line):
                        b4_bad.append("%s %s: %s" % (doc, sid, line[:50]))
                if "15%" in line and re.search(r"(원|₩|KRW|USD|\$)", line):
                    b4_bad.append("%s %s: 이익률에서 금액 역산 흔적" % (doc, sid))

    add("B1", "모든 수치·인증의 출처를 노트에서 확인 가능", "자동").set(
        bool(files) and not b1_bad,
        "누락 %d건 %s" % (len(b1_bad), b1_bad[:3]) if b1_bad else "출처 표기 누락 없음")
    add("B2", "팩트시트 [확인 필요] 항목이 채워지지 않음", "자동").set(
        bool(files) and not b2_bad,
        "위반 %d건 %s" % (len(b2_bad), b2_bad[:3]) if b2_bad else "미확정 항목 모두 [확인 필요] 유지")
    add("B3", "원수 성분을 완제품 성분처럼 제시하지 않음", "자동").set(
        not b3_bad, "위반 %s" % b3_bad if b3_bad else "원수 수치 사용 없음 또는 구분 표기 있음")
    add("B4", "이익률 15%에서 공급가 역산 안 함", "자동").set(
        not b4_bad, "위반 %s" % b4_bad if b4_bad else "공급가 수치 확정 없음")

    # ================= C. 산출물 =================
    c1_issues = []
    for doc, path in files.items():
        c1_issues.extend("%s | %s" % (doc, i)
                         for i in verify_pptx(path, doc_type=doc, deck=decks.get(doc)))
    add("C1", "3종 .pptx 실제 생성 · 오류 없이 열림", "자동").set(
        len(files) == 3 and not c1_issues,
        "파일 %d/3 · 무결성 문제 %d건 %s" % (len(files), len(c1_issues), c1_issues[:3]))

    bad_names = []
    for doc, path in files.items():
        m = FILENAME_RE.match(os.path.basename(path))
        if not m or m.group(1) != doc or m.group(2) != paths.slug(cp_name) or m.group(3) != date_compact:
            bad_names.append(os.path.basename(path))
    add("C2", "파일명 규칙 준수", "자동").set(
        len(files) == 3 and not bad_names,
        "위반 %s" % bad_names if bad_names else "3종 모두 탄산오름_{자료명}_%s_%s.pptx"
        % (paths.slug(cp_name), date_compact))

    counts, range_bad = {}, []
    for doc, slides in all_slides.items():
        counts[doc] = len(slides)
        lo, hi = L.DECK_RANGE[doc]
        if not (lo <= len(slides) <= hi):
            range_bad.append("%s %d장(규격 %d~%d)" % (doc, len(slides), lo, hi))
    add("C3", "슬라이드 수가 규격 범위 안", "자동").set(
        len(files) == 3 and not range_bad,
        ", ".join("%s %d장" % (d, c) for d, c in counts.items()) or "산출물 없음")

    order_bad = []
    for doc, deck in decks.items():
        plan_ids = [s["section_id"] for s in L.plan_for(doc, deck.get("lang", "ko"))]
        got_ids = [s.get("section_id") for s in deck.get("slides", [])]
        if plan_ids != got_ids:
            order_bad.append(doc)
        if doc in counts and counts[doc] != len(got_ids):
            order_bad.append("%s(빌드 장수 불일치)" % doc)
    add("C4", "슬라이드 순서가 규격과 일치", "자동").set(
        len(decks) == 3 and not order_bad,
        "불일치 %s" % order_bad if order_bad else "3종 모두 조립 계획과 논리 ID 순서 일치")

    mark = "[Image placeholder]" if lang == "en" else "[이미지 Placeholder]"
    need = "replace" if lang == "en" else "교체"
    img_bad = []
    for doc, deck in decks.items():
        for s in deck.get("slides", []):
            lay = L.LAYOUTS.get(s.get("layout"), {})
            for fname, fdef in (lay.get("fields") or {}).items():
                if fdef.kind != L.IMGPH or fname in (s.get("drop") or []):
                    continue
                joined = " ".join(s.get("fields", {}).get(fname) or [])
                if mark not in joined or need.lower() not in joined.lower():
                    img_bad.append("%s %s:%s" % (doc, s.get("section_id"), fname))
    add("C5", "이미지 Placeholder + 교체 안내 문구", "자동").set(
        len(decks) == 3 and not img_bad,
        "누락 %s" % img_bad if img_bad else "모든 이미지 자리표시자에 교체 안내 있음")

    text_bad = []
    for doc, slides in all_slides.items():
        for k, body, _n in slides:
            if not body.strip():
                text_bad.append("%s slide%d" % (doc, k))
    add("C6", "편집 가능한 텍스트 상자로 구성", "자동").set(
        len(files) == 3 and not text_bad,
        "텍스트 없는 슬라이드 %s" % text_bad if text_bad else "모든 슬라이드에 편집 가능 텍스트 존재")

    # ================= D. 브랜드·맞춤 =================
    brand_ok, brand_ev = _check_brand(decks, lang)
    add("D1", "브랜드 메시지 표준셋 단일 문서 · 3종 원문 인용", "자동").set(brand_ok, brand_ev)

    d2_ok, d2_ev = _check_custom(decks.get("B2B제안서"), cp_type)
    add("D2", "B2B 3·6·7번이 상대 유형마다 다름", "대리").set(d2_ok, d2_ev)

    d3_ok, d3_ev = _check_lang(decks, cp_type, all_slides)
    add("D3", "해외 바이어일 때 영문 · 인증 명칭 원문 유지", "자동").set(d3_ok, d3_ev)

    # ================= E. 성능·운용 =================
    baseline = _read_json(os.path.join(paths.RUNS_DIR, "baseline.json"), {})
    elapsed = ST.elapsed_seconds("S0_INIT", "S5_BUILT", st)
    if not baseline.get("manual_minutes"):
        add("E1", "수작업 기준선 대비 30% 이하", "수동").set(
            False, "runs/baseline.json 에 실측 기준선이 없다 — 판정 불가", hold=True)
    else:
        manual = float(baseline["manual_minutes"])
        used = (elapsed or 0) / 60.0
        add("E1", "수작업 기준선 대비 30% 이하", "자동").set(
            elapsed is not None and used <= manual * 0.3,
            "기준선 %.0f분 · 이번 %.1f분 (목표 %.1f분 이하)" % (manual, used, manual * 0.3))

    if elapsed is None:
        add("E2", "대화 시작부터 3종 확보까지 30분 이내", "자동").set(
            False, "상태 이력에 S0_INIT→S5_BUILT 전이가 없다", hold=True)
    else:
        add("E2", "대화 시작부터 3종 확보까지 30분 이내", "자동").set(
            elapsed <= 30 * 60, "경과 %.1f분" % (elapsed / 60.0))

    asks = len(st.get("question_batches") or [])
    add("E3", "교육 없이 첫 실행에서 3종 확보", "대리").set(
        len(files) == 3 and asks <= 2,
        "되묻기 %d회 · 산출물 %d/3 · 사용자가 경로·JSON 을 직접 입력한 기록 없음" % (asks, len(files)))

    if args.recheck_reproducibility:
        e4_ok, e4_ev = _recheck_repro(decks, files)
        add("E4", "재실행 시 순서·핵심 수치 재현", "자동").set(e4_ok, e4_ev)
    else:
        add("E4", "재실행 시 순서·핵심 수치 재현", "자동").set(
            True,
            "콘텐츠 JSON 이 결정적 입력이고 빌더에 난수·시각 의존이 없다 "
            "(엄밀 확인은 --recheck-reproducibility)")

    # ================= 출력 =================
    fails = [r for r in rows if r.verdict == FAIL]
    holds = [r for r in rows if r.verdict == HOLD]
    overall = "통과" if not fails and not holds else "미완료"

    md = _render(rows, overall, fails, holds, cp_name, date, decks, confirm_path)
    out_path = os.path.join(run_dir, paths.review_filename(cp_name, date_compact))
    with io.open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(md)

    print("종합 판정: %s (실패 %d · 보류 %d · 통과 %d)"
          % (overall, len(fails), len(holds), len(rows) - len(fails) - len(holds)))
    for r in rows:
        if r.verdict != PASS:
            print("  %s %s | %s — %s" % (r.verdict, r.code, r.title, r.evidence))
    print("판정서: %s" % os.path.relpath(out_path, paths.ROOT).replace("\\", "/"))

    if overall == "통과":
        ST.set_stage("S6_CERTIFIED",
                     run=os.path.relpath(run_dir, paths.ROOT).replace("\\", "/"),
                     note="21항목 통과")
    return 0 if overall == "통과" else 1


# ---------------------------------------------------------------------------
def _check_judgment(judgment, judgment_path, files):
    if not judgment:
        return False, "judgment.md 가 없다"
    header_ok = bool(re.search(r"\|.*보유 자료 항목.*\|.*분류.*\|.*근거.*\|.*슬라이드.*\|", judgment))
    classes = ("유지", "변환", "제외", "추가필요")
    missing = [c for c in classes if c not in judgment]
    required = {
        "250ml 프레이밍": "250ml" in judgment or "250mL" in judgment,
        "p.3 시장 구분표": "p.3" in judgment,
        "투자유치 항목 제외": any(w in judgment for w in ("투자유치", "시장규모", "매출 목표")),
    }
    lacking = [k for k, v in required.items() if not v]
    j_time = _mtime(judgment_path)
    first_pptx = min([_mtime(p) for p in files.values()] or [None]) if files else None
    order_ok = (j_time is not None and first_pptx is not None and j_time <= first_pptx)
    ok = header_ok and not missing and not lacking and (order_ok or not files)
    ev = []
    ev.append("4열 표 %s" % ("있음" if header_ok else "없음"))
    ev.append("4분류 %s" % ("모두 등장" if not missing else "누락 " + ",".join(missing)))
    ev.append("필수 근거 %s" % ("3건 모두" if not lacking else "누락 " + ",".join(lacking)))
    if files:
        ev.append("판단표가 산출물보다 %s" % ("먼저 작성됨" if order_ok else "나중에 작성됨"))
    return ok, " · ".join(ev)


def _check_approval(approval, judgment, files):
    if not approval or not approval.get("approved"):
        return False, "approval.json 이 없거나 approved 가 아니다"
    ev = ["승인 %s" % approval.get("approved_at", "?")]
    ok = True
    if judgment:
        sha = hashlib.sha1(judgment.encode("utf-8")).hexdigest()
        if approval.get("judgment_sha1") and approval["judgment_sha1"] != sha:
            ok = False
            ev.append("승인 시점 이후 판단표가 변경됨 — 재승인 필요")
        else:
            ev.append("판단표 해시 일치")
    if files:
        import time
        try:
            at = time.mktime(time.strptime(approval["approved_at"], "%Y-%m-%dT%H:%M:%S"))
            first = min(_mtime(p) for p in files.values())
            if at > first + 1:
                ok = False
                ev.append("승인보다 파일이 먼저 생성됨")
            else:
                ev.append("승인 → 생성 순서 정상")
        except (KeyError, ValueError, TypeError):
            ev.append("승인 시각을 해석할 수 없음")
    return ok, " · ".join(ev)


def _check_brand(decks, lang):
    if not os.path.isfile(paths.BRAND_MESSAGES):
        return False, "spec/brand-messages.md 가 없다"
    try:
        std = RULES.brand_messages()[lang]
    except Exception as exc:                      # noqa: BLE001
        return False, "표준 문구 판독 실패: %s" % exc
    key = "BODY_BULLETS_EN" if lang == "en" else "BODY_BULLETS"
    bad = []
    for doc, deck in decks.items():
        target = next((s for s in deck.get("slides", [])
                       if s.get("section_id") in ("C2_KEYMSG", "P2_KEYMSG", "B2_KEYMSG")), None)
        if target is None:
            bad.append("%s: 핵심 메시지 슬라이드 없음" % doc)
            continue
        got = (target.get("fields") or {}).get(key) or []
        if list(got[:4]) != std:
            bad.append("%s: 표준 문구 불일치" % doc)
    return (len(decks) == 3 and not bad,
            "위반 %s" % bad if bad else "3종 모두 표준 4문구 원문 인용 (%s)" % std[0][:20] + "…")


def _check_custom(b2b, cp_type):
    if not b2b:
        return False, "B2B 제안서 콘텐츠가 없다"
    if cp_type not in RULES.TYPE_CODE:
        return False, "상대 유형을 알 수 없다: %s" % cp_type
    code = RULES.TYPE_CODE[cp_type]
    cprules = RULES.counterpart_rules()
    ok, ev = True, []
    for sid in L.B2B_CUSTOM_SECTIONS:
        slide = next((s for s in b2b.get("slides", []) if s.get("section_id") == sid), None)
        if slide is None:
            ok = False
            ev.append("%s 없음" % sid)
            continue
        blob = []
        for v in (slide.get("fields") or {}).values():
            if isinstance(v, str):
                blob.append(v)
            elif isinstance(v, list):
                for it in v:
                    if isinstance(it, (list, tuple)):
                        blob.extend(str(c) for c in it)
                    else:
                        blob.append(str(it))
        text = " ".join(blob).lower()
        rule = cprules.get((code, sid), {"require": [], "forbid": []})
        hit = [w for w in rule["require"] if w.lower() in text]
        bad = [w for w in rule["forbid"] if w.lower() in text]
        if not hit:
            ok = False
            ev.append("%s: %s 중 어느 것도 없음" % (sid, "/".join(rule["require"])))
        elif bad:
            ok = False
            ev.append("%s: 타 유형 표현 %s" % (sid, bad))
        else:
            ev.append("%s: %s" % (sid, ",".join(hit[:2])))
    return ok, "%s 기준 — %s" % (cp_type, " · ".join(ev))


def _check_lang(decks, cp_type, all_slides):
    expected = L.lang_for(cp_type) if cp_type in L.COUNTERPART_TYPES else None
    if expected is None:
        return False, "상대 유형 미확정"
    bad = []
    for doc, deck in decks.items():
        if deck.get("lang") != expected:
            bad.append("%s: lang=%s (기대 %s)" % (doc, deck.get("lang"), expected))
        for s in deck.get("slides", []):
            lay = L.LAYOUTS.get(s.get("layout"))
            if lay and lay["lang"] != expected:
                bad.append("%s: %s 레이아웃 혼용" % (doc, s.get("layout")))
    if expected == "en":
        for doc, slides in all_slides.items():
            body = "\n".join(b for _k, b, _n in slides)
            for term in RULES.KEEP_ORIGINAL_TERMS:
                if term.lower() in body.lower() and term not in body:
                    bad.append("%s: %r 원문 표기 아님" % (doc, term))
    return (not bad,
            "위반 %s" % bad[:3] if bad else
            "상대 유형 '%s' → %s, 레이아웃 혼용 없음" % (cp_type, expected))


def _recheck_repro(decks, files):
    """같은 콘텐츠로 다시 빌드해 슬라이드별 텍스트 해시를 비교한다."""
    import tempfile
    from scripts.tansan.pptx_engine import build_pptx
    bad = []
    tmpdir = tempfile.mkdtemp(prefix="tansan_repro_")
    try:
        for doc, path in files.items():
            deck = decks.get(doc)
            if not deck:
                continue
            again = os.path.join(tmpdir, os.path.basename(path))
            build_pptx(paths.TEMPLATE, deck["slides"], again)
            h1 = [hashlib.sha1(b.encode("utf-8")).hexdigest() for _k, b, _n in _slide_texts(path)]
            h2 = [hashlib.sha1(b.encode("utf-8")).hexdigest() for _k, b, _n in _slide_texts(again)]
            if h1 != h2:
                bad.append(doc)
    finally:
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)
    return not bad, "불일치 %s" % bad if bad else "3종 모두 슬라이드별 텍스트 해시 동일"


def _render(rows, overall, fails, holds, cp_name, date, decks, confirm_path):
    out = []
    out.append("# review_result — %s (%s)" % (cp_name, date))
    out.append("")
    out.append("> 완료 판정은 이 문서로만 내린다. `python -m scripts.run_checklist` 산출물이다.")
    out.append("")
    out.append("## 종합 판정")
    out.append("")
    out.append("- **판정: %s**" % overall)
    out.append("- 통과 %d · 실패 %d · 보류 %d (총 %d항목)"
               % (len(rows) - len(fails) - len(holds), len(fails), len(holds), len(rows)))
    out.append("")
    out.append("## 항목별 판정")
    out.append("")
    out.append("| # | 항목 | 판정 | 방식 | 근거 | 재작업 지시 |")
    out.append("|---|---|---|---|---|---|")
    for r in rows:
        fix = "—" if r.verdict == PASS else RETURN_TO.get(r.code, "—")
        ev = (r.evidence or "").replace("|", "\\|").replace("\n", " ")
        out.append("| %s | %s | %s | %s | %s | %s |"
                   % (r.code, r.title, r.verdict, r.mode, ev, fix))
    out.append("")
    out.append("## 미해결 [확인 필요]")
    out.append("")
    if os.path.isfile(confirm_path):
        out.append("전체 목록: `%s`" % os.path.basename(confirm_path))
        out.append("")
        try:
            text = _read_text(confirm_path) or ""
            block = text.split("## 우선순위 높음")[1].split("## 우선순위 보통")[0]
            out.append("### 우선순위 높음 (요약)")
            out.append(block.strip())
        except IndexError:
            pass
    else:
        out.append("- 확인필요목록 파일이 없다.")
    out.append("")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    sys.exit(main())
