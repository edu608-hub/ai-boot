# 탄산오름 상대 맞춤 제안자료 재구성 챗봇

탄산오름(프리미엄 미네랄 탄산수) 영업 담당자가 **대화만으로 제안 상황을 말하면**,
보유 자료(팩트시트)와 표준 템플릿을 근거로 상대에게 맞춘
**회사소개서 · 제품소개서 · B2B 제안서 3종 .pptx 를 실제로 생성**하는 하네스다.

병목은 슬라이드를 만드는 일이 아니라 **"이 상대에게 무엇이 필요한가"라는 판단**이다.
그래서 이 리포는 판단을 표준 절차로 만들고, 조립은 코드에 맡긴다.

---

## 설계 원칙 네 가지

1. **판단은 모델이, 조립은 코드가.** 모델은 `.pptx` 를 만들지 않는다. JSON 3개를 쓰고,
   결정적 빌더가 슬라이드로 옮긴다. 같은 입력이면 항상 같은 파일이 나온다.
2. **기계로 판정 가능한 금지는 전부 훅으로 내린다.** 문서에만 적힌 금지는 지켜지지 않는다.
3. **원천은 하나씩만.** 사실 = 팩트시트, 레이아웃 = 표준 템플릿,
   문구 = 브랜드 메시지 표준셋, 규격 = spec. 같은 사실이 두 곳에 적히면 하나를 지운다.
4. **실패는 조용히 통과시키지 않는다.** 검증 실패 시 파일을 쓰지 않고 멈춘다.

---

## 빠른 시작

```bash
# 0) 하네스 자기 점검 (템플릿 ↔ 규격 ↔ 코드 정합)
python -m scripts.selfcheck

# 0-1) 엔진 회귀 테스트 (국문 3종 + 영문 3종 조립 계획 전부 빌드·검증·재현)
python -m scripts.smoke_test
```

그다음은 Claude Code 안에서 이렇게 말하면 된다.

> 제안서 챗봇 실행해줘. 그랜드호텔 제주에 신규 입점 제안하려고 해.

파이썬·경로·JSON 을 담당자가 직접 다룰 일은 없다. 외부 패키지도 필요 없다
(표준 라이브러리만 쓴다).

---

## 진행 순서 (상태 기계)

```
S0 INIT → S1 SITUATION → S2 JUDGED → S3 APPROVED → S4 CONTENT → S5 BUILT → S6 CERTIFIED
            5요소 확정      판단표 제시     담당자 승인      콘텐츠 검증     빌드+무결성    21항목 판정
```

| 단계 | 스킬 | 산출 |
|---|---|---|
| 1 | `tansan-situation-intake` | `runs/<잡>/situation.json` |
| 2 | `tansan-judgment-table` | `runs/<잡>/judgment.md` + 채팅 표 |
| 3 | (담당자 승인) | `approval.json` — **훅만 기록한다** |
| 4 | `tansan-deck-authoring` | `runs/<잡>/content/*.json` 3종 |
| 5 | `tansan-pptx-build` | `outputs/` .pptx 3종 + 확인필요목록 |
| 6 | `tansan-checklist` | `review_result_*.md` |

각 단계를 건너뛰려는 시도는 훅이 막는다. 자세한 것은 `spec/pipeline.md`.

---

## 폴더 구조

```
ai-boot/
├── .claude/
│   ├── settings.json          # 훅 등록 · 권한
│   ├── hooks/                 # 게이트 6종 (아래 표)
│   ├── skills/                # 스킬 6종 (단계별)
│   └── agents/                # 검사 에이전트 3종 (읽기 전용)
├── spec/                      # 규격 — 단일 원천
│   ├── spec.md                #   확정본 v14 (목표·범위·제약·출력형식·성공기준)
│   ├── pipeline.md            #   상태 기계 · 게이트 · 파일 계약
│   ├── deck-plans.md          #   조립 계획 6종 · 자리표시자 글자수
│   ├── content-schema.md      #   콘텐츠 JSON 스키마와 규칙 R1~R12
│   ├── brand-messages.md      #   브랜드 메시지 표준셋 (기계 판독)
│   ├── counterpart-playbook.md#   상대 유형 4종 강제 차별화 (기계 판독)
│   ├── checklist-21.md        #   완료 판정 21항목과 판정 방법
│   └── spec-13.md, spec-bak.md#   이력 보존
├── source/                    # 원천 3종 — 변경 금지 (훅이 쓰기를 막는다)
├── scripts/
│   ├── tansan/                # 라이브러리 (외부 의존성 0)
│   │   ├── layouts.py         #   레이아웃·자리표시자·조립계획 레지스트리
│   │   ├── pptx_engine.py     #   OPC 재조립 빌더
│   │   ├── validate.py        #   콘텐츠 사전 검증
│   │   ├── verify.py          #   산출물 사후 검증
│   │   ├── factsheet.py       #   팩트시트 판독
│   │   ├── rules.py           #   spec 문서에서 규칙 판독
│   │   ├── unknowns.py        #   [확인 필요] 수집
│   │   ├── state.py           #   파이프라인 상태
│   │   └── paths.py           #   경로 규약
│   ├── selfcheck.py           # 정합 점검
│   ├── smoke_test.py          # 엔진 회귀 테스트
│   ├── validate_content.py    # 콘텐츠 검증 CLI
│   ├── build_all.py           # 빌드 CLI
│   ├── run_checklist.py       # 완료 판정 CLI
│   └── engine.py, gen_all.py, ci_helper.py   # [사용 중단] 1세대 — 실행 시 중단됨
├── runs/                      # 잡별 작업 기록
├── outputs/                   # 산출물 4종
├── skill/                     # 1세대 스킬 9종 (역할 정의 원문 — 이력 보존)
└── HANDOFF.md                 # 기술 결정과 실패 기록
```

---

## 훅 게이트 (모델 의지와 무관하게 강제된다)

| # | 게이트 | 시점 |
|---|---|---|
| G1 | 원천 3종 없으면 시작하지 않는다 | SessionStart |
| G2 | `source/**` 수정·삭제 금지 | PreToolUse |
| G3 | 5요소 확정 전 판단표 작성 금지 | PreToolUse |
| G4 | `approval.json` 은 담당자 발화로만 생성 | PreToolUse / UserPromptSubmit |
| G5 | 승인 전 콘텐츠 작성·빌드 금지 | PreToolUse |
| G6 | 투자유치 어휘·추정 표현 유입 차단 | PreToolUse |
| G7 | `.pptx` 직접 쓰기·셸 우회 금지 | PreToolUse |
| G8 | 저장 직후 자동 검증 | PostToolUse |
| G9 | 빌드 직후 무결성 재확인 | PostToolUse |
| G10 | 체크리스트 없이 턴 종료 금지 | Stop |

---

## 절대 규칙 요약

- 사실은 `source/탄산오름_제품팩트시트.md` 에서만. 없으면 `[확인 필요: 항목명]`
- 레이아웃·자리표시자·글자수는 표준 템플릿이 단일 원천. 새 텍스트 상자 금지
- 판단표 제시 → 담당자 승인 → 파일 생성. 순서를 건너뛰지 않는다
- 투자유치 어휘(TAM/SAM/SOM·밸류에이션·시장규모·성장률·매출 목표·Exit) 금지
- B2B 이익률 15%에서 공급가 역산 금지
- 원수 성분(Mg 1216 / Ca 321 / Na 12990)을 완제품 성분처럼 쓰지 않는다
- 250ml 유리병 프레이밍은 상대 유형별로 뒤집는다 (호텔·바 = 강점 / 유통사 = 회전율로 전환 / 해외 = 중립)
- 소재자료 p.3 시장 구분표는 변환 또는 제외
- 이미지·제품컷 생성 금지 — Placeholder + 교체 안내만
- 완료 판정은 `run_checklist` 결과로만

---

## 왜 python-pptx 를 안 쓰는가

`Presentation.save()` 가 슬라이드 관계를 재구성하면서 rId→slideN.xml 매핑을 바꾼다.
그 결과 슬라이드 순서가 붕괴하고 파일이 손상된다. 1세대 스크립트가 실제로 그렇게 깨졌다
(`HANDOFF.md` §7). 지금 엔진은 OPC(zip) 패키지를 처음부터 재조립하며, 도형을
**이름(`p:cNvPr/@name`)으로** 찾는다. 외부 패키지 설치가 필요 없다.

---

## 라이선스

내부 업무용 자산. 외부 배포 전 담당자와 확인.
