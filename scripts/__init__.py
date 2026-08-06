# -*- coding: utf-8 -*-
"""탄산오름 제안자료 파이프라인 실행 스크립트.

CLI 진입점
----------
    python -m scripts.selfcheck                    # 템플릿 ↔ 레지스트리 정합 점검
    python -m scripts.validate_content --run <잡>   # 콘텐츠 JSON 사전 검증
    python -m scripts.build_all --run <잡>          # 검증 → 빌드 → 무결성 확인 → 산출
    python -m scripts.run_checklist --run <잡>      # 21항목 완료 판정
"""
