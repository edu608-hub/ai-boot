# 파이프라인 규격 — 상태 기계 · 게이트 · 산출 계약

> spec 제약 **[절차]** "판단표 제시 → 담당자 승인 → 파일 생성. 이 순서를 건너뛰지 않는다"를
> 문장이 아니라 **기계가 강제하는 상태 기계**로 옮긴 문서다.
> 상태 파일은 `.claude/state/pipeline.json`, 강제 주체는 `.claude/hooks/` 의 훅이다.

---

## 1. 상태 기계

```
        ┌──────────────────────────────────────────────────────────────────┐
        │                                                                  │
 S0 INIT ──▶ S1 SITUATION ──▶ S2 JUDGED ──▶ S3 APPROVED ──▶ S4 CONTENT ──▶ S5 BUILT ──▶ S6 CERTIFIED
   │            │                 │              │               │             │
   │        5요소 확정         판단표 제시     담당자 승인     콘텐츠 검증    빌드+무결성    체크리스트
   │                                                                              21항목 통과
   └── 원천 3종 부재 시 진입 불가
```

| 상태 | 진입 조건 (기계 판정) | 이 상태에서 허용되는 행위 |
|---|---|---|
| `S0_INIT` | `source/` 3종 존재 | 질문(3개 이하), 팩트시트 조회 |
| `S1_SITUATION` | `runs/<잡>/situation.json` 5필드 모두 채워짐 | 보유 자료 항목 목록화, 판단표 작성 |
| `S2_JUDGED` | `runs/<잡>/judgment.md` 존재 + 4열 표 + 4분류 모두 등장 | 승인 요청 |
| `S3_APPROVED` | `runs/<잡>/approval.json` 존재 (담당자 승인 발화로만 생성) | 콘텐츠 JSON 작성 |
| `S4_CONTENT` | `content/*.json` 3종이 `validate.py` 통과 | 빌드 |
| `S5_BUILT` | `.pptx` 3종 + 확인필요목록 생성 + `verify.py` 통과 | 체크리스트 판정 |
| `S6_CERTIFIED` | `run_checklist.py` 21항목 통과 | 담당자 전달 |

**되돌림 규칙** — 각 단계 미통과 시 이전 단계로 되돌린다. 되돌림은 상태 파일의
`stage` 값을 낮추는 것으로 기록되며, 그 이후 단계의 산출물은 무효로 간주한다.

---

## 2. 게이트 (훅이 실제로 막는 것)

| # | 게이트 | 훅 | 위반 시 |
|---|---|---|---|
| G1 | 원천 3종이 없으면 아무것도 시작하지 않는다 | `SessionStart` | 경고 컨텍스트 주입, 진행 중단 안내 |
| G2 | `source/**` 는 수정·삭제 금지 | `PreToolUse(Write\|Edit)` | **deny** |
| G3 | 5요소 확정 전 `judgment.md` 작성 금지 | `PreToolUse(Write)` | **deny** |
| G4 | 판단표 제시 전 승인 기록 금지 | `PreToolUse(Write)` | **deny** |
| G5 | 승인 전 콘텐츠 JSON·빌드 금지 | `PreToolUse(Write\|Bash)` | **deny** |
| G6 | 투자유치 어휘·추정 표현이 들어간 파일 쓰기 금지 | `PreToolUse(Write\|Edit)` | **deny** |
| G7 | `.pptx` 직접 쓰기 금지 (반드시 빌더 경유) | `PreToolUse(Write)` | **deny** |
| G8 | 콘텐츠 JSON 저장 직후 자동 검증 | `PostToolUse(Write)` | 실패 내용을 모델에 반환 |
| G9 | 빌드 직후 산출물 자동 무결성 검증 | `PostToolUse(Bash)` | 실패 내용을 모델에 반환 |
| G10 | 체크리스트 미판정 상태로 턴 종료 금지 | `Stop` | 경고 후 판정 유도 |

> 훅은 **모델의 선의에 의존하지 않는 유일한 층**이다.
> 스킬 문서에 "하지 마라"라고 적힌 것 중 기계로 판정 가능한 것은 전부 훅으로 내린다.

---

## 3. 잡(run) 디렉터리 규약

```
runs/{상대명slug}_{YYYYMMDD}/
├── situation.json        # 5요소 확정표 (S1)
├── judgment.md           # 재구성 판단표 4열 (S2)   ※ 채팅에도 같은 내용을 출력한다
├── approval.json         # 담당자 승인 기록 (S3)
├── content/
│   ├── 회사소개서.json     # (S4)
│   ├── 제품소개서.json
│   └── B2B제안서.json
├── build.json            # 빌드 진단 (S5)
└── review_result_*.md    # 체크리스트 판정 (S6)

outputs/
├── 탄산오름_회사소개서_{상대명}_{YYYYMMDD}.pptx
├── 탄산오름_제품소개서_{상대명}_{YYYYMMDD}.pptx
├── 탄산오름_B2B제안서_{상대명}_{YYYYMMDD}.pptx
└── 확인필요목록_{상대명}_{YYYYMMDD}.md
```

`상대명slug` = 상대명에서 공백과 `\ / : * ? " < > |` 를 제거한 것.
예: `그랜드호텔 제주` → `그랜드호텔제주`.

---

## 4. situation.json 계약

```json
{
  "counterpart_name": "그랜드호텔 제주",
  "counterpart_type": "호텔",
  "industry_scale": "5성급 · 객실 200실 · F&B 3개 업장",
  "purpose": "신규 입점 (객실 웰컴드링크 + 라운지 바)",
  "info_level": "실무 담당자 검토용 — 스펙·공급조건 중심",
  "deadline": "이번 시즌 내 입점 희망",
  "date": "2026-08-06",
  "unknowns": ["연간 예상 수량"]
}
```

- `counterpart_type` 은 `국내 유통사 / 호텔 / 레스토랑·바 / 해외 바이어` 중 하나. 그 외는 오류.
- 5요소 = `counterpart_type`, `industry_scale`, `purpose`, `info_level`, `deadline`.
  모두 비어 있지 않아야 `S1` 진입.
- 담당자가 "모른다"고 한 항목은 `unknowns` 에 적고, 해당 필드에는
  `[확인 필요: 항목명]` 을 넣는다. **재질문하지 않는다.**
  단, `counterpart_type` 은 `[확인 필요]` 를 허용하지 않는다 (언어·플레이북이 결정되지 않음).

---

## 5. judgment.md 계약 (S2)

- 표는 **열 4개 고정**: `보유 자료 항목 | 분류 | 판단 근거 | 반영 대상 파일·슬라이드`
- `분류` 값은 `유지` / `변환` / `제외` / `추가필요` 중 하나. **네 분류가 모두 최소 1회 등장**해야 한다.
- 아래 3건은 근거를 명시한 행이 반드시 있어야 한다.
  1. 250ml 유리병의 상대별 프레이밍
  2. 소재자료 p.3 시장 구분표 (변환 또는 제외)
  3. 투자유치 고유 항목 (제외)
- `반영 대상 파일·슬라이드` 는 논리 슬라이드 ID(`B3_FIT` 등)로 적는다.
- 같은 내용을 **채팅에도 출력**한다. 파일만 쓰고 넘어가면 승인 절차가 성립하지 않는다.

---

## 6. approval.json 계약 (S3)

```json
{
  "approved": true,
  "approved_at": "2026-08-06T14:05:11",
  "utterance": "판단표 승인합니다. 진행해주세요",
  "judgment_sha1": "…",
  "edits": ["p.3 시장 구분표는 제외로 변경"]
}
```

- **모델이 스스로 만들 수 없다.** `UserPromptSubmit` 훅이 담당자 발화에서 승인 의사를
  감지했을 때만 기록된다. (`승인` 포함 + `미승인`/`승인 안`/`승인 전` 등 부정형 아님)
- `judgment_sha1` 은 승인 시점의 `judgment.md` 해시다. 승인 후 판단표가 바뀌면
  `verify` 단계에서 불일치로 잡힌다 — 승인 세탁 방지.

---

## 7. 빌드 계약 (S4 → S5)

```
python -m scripts.build_all --run runs/그랜드호텔제주_20260806
```

빌드는 아래 순서로만 진행한다. 어느 하나라도 실패하면 **파일을 쓰지 않는다.**

1. 상태 확인 — `stage >= S3_APPROVED`
2. `situation.json` ↔ 각 `content/*.json` 의 상대명·유형·날짜 일치 확인
3. `validate.py` — 3종 전부 통과해야 한다 (부분 통과 없음)
4. 임시 파일로 빌드 → `verify.py` 통과 → `outputs/` 로 원자적 이동
5. `확인필요목록_*.md` 생성
6. `build.json` 기록, 상태 `S5_BUILT`

---

## 8. 시간 예산 (spec 제약 [시간] 30분)

| 구간 | 목표 |
|---|---|
| 진입 + 5요소 확정 | 8분 (질문 묶음 최대 2회 × 3문항) |
| 판단표 작성·제시 | 7분 |
| 담당자 검토·승인 | 5분 |
| 콘텐츠 작성 + 빌드 + 검증 | 8분 |
| 체크리스트 판정·전달 | 2분 |

측정: `pipeline.json` 의 각 상태 전이 시각을 자동 기록한다.
`run_checklist.py` 가 이 값으로 "30분 이내" 항목을 판정한다.
