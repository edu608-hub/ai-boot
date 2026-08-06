# -*- coding: utf-8 -*-
"""콘텐츠 JSON 검증 CLI.

    python -m scripts.validate_content <파일.json> [...]
    python -m scripts.validate_content --run runs/그랜드호텔제주_20260806

종료 코드: 0 통과 / 1 검증 실패 / 2 사용법·입출력 오류
"""

from __future__ import annotations

import argparse
import glob
import io
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scripts.tansan import layouts as L          # noqa: E402
from scripts.tansan import rules as RULES        # noqa: E402
from scripts.tansan import factsheet as FS       # noqa: E402
from scripts.tansan.validate import validate_deck  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def load_json(path):
    with io.open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def collect(args):
    files = []
    if args.run:
        content_dir = os.path.join(args.run, "content")
        for doc in L.DOC_TYPES:
            p = os.path.join(content_dir, doc + ".json")
            if os.path.isfile(p):
                files.append(p)
        if not files:
            files = sorted(glob.glob(os.path.join(content_dir, "*.json")))
    files.extend(args.files or [])
    return files


def main(argv=None):
    ap = argparse.ArgumentParser(description="탄산오름 콘텐츠 JSON 검증")
    ap.add_argument("files", nargs="*", help="검증할 JSON 파일")
    ap.add_argument("--run", help="잡 디렉터리 (content/*.json 전체 검증)")
    ap.add_argument("--require-all", action="store_true",
                    help="3종이 모두 있어야 통과로 본다")
    ap.add_argument("--json", action="store_true", help="결과를 JSON 으로 출력")
    args = ap.parse_args(argv)

    files = collect(args)
    if not files:
        print("검증할 파일이 없다. --run 또는 파일 경로를 준다.", file=sys.stderr)
        return 2

    try:
        brand = RULES.brand_messages()
        cprules = RULES.counterpart_rules()
        partners = FS.partners()
    except Exception as exc:                      # noqa: BLE001
        print("규격 문서를 읽지 못했다: %s" % exc, file=sys.stderr)
        return 2

    all_errors = []
    seen_types = set()
    for path in files:
        try:
            deck = load_json(path)
        except (ValueError, OSError) as exc:
            all_errors.append("[J01] %s — JSON 을 읽을 수 없다: %s" % (path, exc))
            continue
        seen_types.add(deck.get("doc_type"))
        errs = validate_deck(deck, source=os.path.basename(path),
                             brand=brand, cprules=cprules, partners=partners)
        all_errors.extend(str(e) for e in errs)

    if args.require_all:
        missing = [d for d in L.DOC_TYPES if d not in seen_types]
        if missing:
            all_errors.append("[J02] 3종 중 누락: %s" % ", ".join(missing))

    if args.json:
        print(json.dumps({"ok": not all_errors, "errors": all_errors,
                          "files": files}, ensure_ascii=False, indent=2))
    else:
        for line in all_errors:
            print(line)
        if not all_errors:
            print("OK — %d개 파일 통과" % len(files))
        else:
            print("\n검증 실패: %d건" % len(all_errors))
    return 1 if all_errors else 0


if __name__ == "__main__":
    sys.exit(main())
