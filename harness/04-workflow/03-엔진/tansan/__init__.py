# -*- coding: utf-8 -*-
"""탄산오름 제안자료 생성 파이프라인 — 무의존(표준 라이브러리만) 구현.

모듈 구성
---------
- layouts.py      : 레이아웃·자리표시자·글자수·조립계획 레지스트리(단일 원천)
- pptx_engine.py  : OPC(zip) 재조립 기반 .pptx 빌더
- validate.py     : 콘텐츠 JSON 사전 검증 (규격·글자수·금칙어·사실규칙)
- verify.py       : 산출 .pptx 사후 검증 (패키지 무결성·순서·잔여 자리표시자)
- paths.py        : 프로젝트 경로·잡(run) 디렉터리 규약
"""

__all__ = ["layouts", "pptx_engine", "validate", "verify", "paths"]
