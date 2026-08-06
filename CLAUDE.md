# CLAUDE.md — 탄산오름 제안자료 재구성 하네스

이 리포는 **탄산오름 B2B 제안자료 3종(.pptx)을 생성하는 하네스**다.
제안자료와 관련된 요청이면 항상 `tansan-proposal` 스킬로 시작한다.

## 이 리포에서 일하는 방식

1. **판단은 모델이, 조립은 코드가.** `.pptx` 를 직접 만들지 않는다.
   콘텐츠 JSON 을 쓰고 `python -m scripts.build_all --run runs/<잡>` 으로 빌드한다.
2. **원천은 하나씩만.**
   - 사실값 → `source/탄산오름_제품팩트시트.md` (여기 없으면 `[확인 필요: 항목명]`)
   - 레이아웃·자리표시자·글자수 → `source/탄산오름_표준템플릿.pptx` (+ `spec/deck-plans.md`)
   - 브랜드 문구 → `spec/brand-messages.md` (원문 그대로 인용)
   - 규격·성공기준 → `spec/spec.md`
3. **순서를 건너뛰지 않는다.** 5요소 확정 → 판단표 제시 → **담당자 승인** → 콘텐츠 → 빌드 → 판정.
   `approval.json` 은 담당자 발화가 있을 때 훅이 만든다. 모델이 만들 수 없다.
4. **완료 판정은 `python -m scripts.run_checklist --run runs/<잡>` 결과로만 내린다.**

## 절대 하지 않는 것

- `source/**` 수정 · `.pptx` 직접 쓰기 · `outputs/**` 직접 쓰기
- 팩트시트에 없는 수치·인증·스펙·거래조건 생성 (추정치·업계 평균·"가정" 라벨 포함)
- 투자유치 어휘 (TAM/SAM/SOM · 투자금 사용계획 · 지분구조 · 밸류에이션 · Exit ·
  시장규모 · 성장률 · 매출 목표)
- B2B 이익률 15%에서 공급가 역산
- 원수 성분(Mg 1216 / Ca 321 / Na 12990)을 완제품 성분처럼 제시
- 이미지·제품컷 생성 · 견적/계약 조건 확정 · 외부 시장조사

훅이 이 중 기계 판정 가능한 것을 전부 막는다. 차단되면 **우회하지 말고** 지시된 단계로 돌아간다.

## 명령어

```bash
python -m scripts.selfcheck                              # 템플릿↔규격↔코드 정합
python -m scripts.smoke_test                             # 엔진 회귀 (조립 계획 6종)
python -m scripts.validate_content --run runs/<잡> --require-all
python -m scripts.build_all --run runs/<잡>
python -m scripts.run_checklist --run runs/<잡>
```

외부 패키지를 설치하지 않는다. 모든 스크립트는 표준 라이브러리만 쓴다.
`scripts/engine.py` · `gen_all.py` · `ci_helper.py` 는 1세대이며 실행이 차단되어 있다.

## 코드 규약

- `scripts/tansan/layouts.py` 가 레이아웃·자리표시자·조립계획의 단일 원천이다.
  템플릿을 바꿨으면 여기도 바꾸고 `selfcheck` 로 확인한다.
- 검증 규칙은 `spec/*.md` 의 기계 판독 블록에서 읽어 온다. 규칙을 코드에 하드코딩하지 않는다.
- 빌드 결과는 결정적이어야 한다. zip 타임스탬프까지 고정되어 있으니 깨뜨리지 않는다.

## 문서 지도

| 알고 싶은 것 | 파일 |
|---|---|
| 전체 구조·빠른 시작 | `README.md` |
| 규격 확정본 | `spec/spec.md` |
| 상태 기계·게이트 | `spec/pipeline.md` |
| 슬라이드 조립 계획·글자수 | `spec/deck-plans.md` |
| 콘텐츠 JSON 스키마 | `spec/content-schema.md` |
| 상대 유형별 규칙 | `spec/counterpart-playbook.md` |
| 완료 판정 21항목 | `spec/checklist-21.md` |
| 과거 실패 기록 (왜 python-pptx 를 안 쓰는가) | `HANDOFF.md` §7 |
