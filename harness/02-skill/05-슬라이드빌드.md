---
name: tansan-pptx-build
description: 검증된 콘텐츠 JSON 3종을 탄산오름 표준 템플릿 기반 .pptx 3종과 확인필요목록으로 빌드한다. python-pptx 를 쓰지 않고 OPC(zip)를 재조립하며, 무결성 검증을 통과해야만 outputs/ 로 옮긴다. tansan-proposal 5단계에서 쓴다.
---

# 5단계 — 빌드와 무결성 검증

```bash
python -m scripts.build_all --run runs/<잡>
```

이 한 줄이 전부다. 다른 방법으로 `.pptx` 를 만들면 훅이 막는다(게이트 G7).

---

## 빌더가 하는 일 (하나라도 실패하면 아무 파일도 쓰지 않는다)

1. 상태가 `S3_APPROVED` 이상인지, `approval.json` 이 있는지 확인
2. `situation.json` ↔ `content/*.json` 의 상대명·유형·날짜 일치 확인
3. 3종 전부 `validate_deck` 통과 (부분 통과 없음)
4. **임시 폴더**에 빌드 → `verify_pptx` 통과
5. `outputs/` 로 원자적 이동
6. `확인필요목록_*.md` 생성, `build.json` 기록, 상태 `S5_BUILT`

---

## 왜 python-pptx 를 쓰지 않는가

`Presentation.save()` 는 슬라이드 관계(rels)를 재구성하면서 rId→slideN.xml 매핑을 바꾼다.
그 결과 슬라이드 표시 순서가 붕괴하고, 같은 레이아웃을 두 번 쓰면 파트가 중복되며,
저장 파일이 손상된다 (`HANDOFF.md` §7.1·§7.2.1 의 실패 기록).

그래서 `scripts/tansan/pptx_engine.py` 는 OPC 패키지를 **처음부터 다시 조립**한다.

- 템플릿 11장을 "레이아웃 부품"으로 보고, 필요한 만큼 복제해 `slide1..slideN` 으로 새 번호를 매긴다
- 슬라이드마다 `notesSlide` 도 함께 복제해 1:1로 다시 연결한다
- 도형은 **이름(`p:cNvPr/@name`)으로 찾는다.** 더미 텍스트 매칭에 기대지 않는다
- `[Content_Types].xml` 과 `docProps/app.xml` 을 실제 파트 구성에 맞춰 재생성한다
- 외부 의존성 0 — 표준 라이브러리만 쓴다 (python-pptx 설치 불필요)

---

## 무결성 검증이 보는 것 (`verify_pptx`)

렌더러가 없는 환경에서도 "PowerPoint 에서 열리는가"를 판정할 수 있도록 OPC 규칙을 직접 본다.

| 코드 | 검사 |
|---|---|
| `Z0*` | zip 무결성 · 중복 파트 이름 |
| `X01` | 모든 XML 파트 파싱 |
| `C0*` | Content_Types ↔ 실제 파트 정합 (없는 파트 Override / 누락 Override) |
| `R01` | 모든 rels 타깃 존재 |
| `S01` | 슬라이드의 `r:id`/`r:embed` 가 그 슬라이드 rels 로 해석됨 |
| `P05` | `sldIdLst` 순서가 `slide1..N` 과 일치 (순서 붕괴 탐지) |
| `P06` | 목록에 없는 고아 슬라이드 |
| `N01` | notesSlide 역참조가 자기 슬라이드를 가리킴 |
| `S02` | 편집 가능한 텍스트 존재 (이미지로 굳지 않음) |
| `S03` | 템플릿 더미 문구 잔존 |
| `S04` | 투자유치 어휘 잔존 |
| `D02` | 콘텐츠 JSON 의 문자열이 실제 슬라이드에 들어갔는지 대조 |

---

## 실패했을 때

| 메시지 | 뜻 | 대응 |
|---|---|---|
| `콘텐츠 검증 N건 실패` | JSON 문제 | `tansan-deck-authoring` 으로 돌아가 해당 필드를 고친다 |
| `situation ↔ content 정합 실패` | 상대명·날짜 불일치 | 콘텐츠 JSON 의 `counterpart`·`date` 를 `situation.json` 에 맞춘다 |
| `[G5] 승인 전에는 빌드할 수 없다` | 승인 없음 | 판단표 제시 → 담당자 승인 |
| `S03 템플릿 더미 문구가 남아 있다` | 자리표시자 누락 | 해당 자리표시자를 채우거나 `drop` |
| `D02 콘텐츠에 있는 문자열이 슬라이드에 없다` | 오조립 | 자리표시자 이름 오타 — `spec/deck-plans.md` §5 확인 |

빌드는 실패해도 `outputs/` 를 건드리지 않는다. 이전 산출물은 그대로 남는다.

---

## 산출물

```
outputs/탄산오름_회사소개서_{상대명}_{YYYYMMDD}.pptx
outputs/탄산오름_제품소개서_{상대명}_{YYYYMMDD}.pptx
outputs/탄산오름_B2B제안서_{상대명}_{YYYYMMDD}.pptx
outputs/확인필요목록_{상대명}_{YYYYMMDD}.md
runs/<잡>/build.json
```

확인필요목록은 슬라이드에 실제로 남은 `[확인 필요]` 를 항목명과 위치까지 집계하고,
팩트시트 §9 우선순위(높음/보통/낮음)로 나눈다. 슬라이드에 등장하지 않았지만
팩트시트가 비워 둔 항목도 따로 모아 준다 — 상대가 물으면 즉시 필요해지기 때문이다.

---

## 다음

빌드가 끝나면 **반드시** 6단계로 간다. `Stop` 훅이 체크리스트 없이 턴을 끝내지 못하게 한다.

```bash
python -m scripts.run_checklist --run runs/<잡>
```
