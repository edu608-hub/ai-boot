# 조립 계획 — 자료 종류 × 언어별 슬라이드 규격

> `scripts/tansan/layouts.py: DECK_PLANS` 와 **1:1 대응**한다. 둘이 어긋나면 코드가 우선이며
> `python -m scripts.selfcheck` 가 매 실행 시 불일치를 잡는다.
>
> 기존 자산의 조립 순서(자리표시자 맵 §4)는 **분량 규격을 만족하지 않았다.**
> 예: B2B 제안서 조립 순서가 9장인데 규격은 12~18장. 아래 계획은 이 모순을 해소한 확정본이다.

---

## 0. 논리 슬라이드 ID를 쓰는 이유

spec은 슬라이드를 **번호**로 지정한다("B2B 제안서 3·6·7번은 상대 맞춤 강제").
그런데 분량 규격을 맞추려면 간지·근거 슬라이드가 추가되어 물리 번호가 밀린다.
그래서 번호 대신 **논리 ID**를 고정하고, 체크리스트도 논리 ID로 판정한다.

| spec 논리 번호 | 논리 ID | 물리 위치(국문 B2B) |
|---|---|---|
| 3번 상대 맞춤 도입 근거 | `B3_FIT` | 4번째 |
| 6번 상대 맞춤 활용 시나리오 | `B6_SCENARIO` | 9번째 |
| 7번 공급 조건 프레임 | `B7_SUPPLY` | 10번째 |

---

## 1. 회사소개서 · 국문 (12장 / 규격 10~14)

| # | 논리 ID | 레이아웃 | 내용 | 근거 원천 |
|---|---|---|---|---|
| 1 | `C1_COVER` | COVER | 표지 | — |
| 2 | `C2_KEYMSG` | BULLETS | 핵심 메시지 요약 | brand-messages.md (4문구 그대로) |
| 3 | `C2S_SEC1` | SECTION | 간지 01 — 회사와 원료 | — |
| 4 | `C3_COMPANY` | BULLETS | 회사 개요 | 팩트시트 §1 |
| 5 | `C4_LAVA` | IMAGE | 원료: 제주 용암해수 | 팩트시트 §2 |
| 6 | `C5_TECH` | IMAGE | 자체 탄산화 기술 | 팩트시트 §3 |
| 7 | `C6_FLAVOR` | IMAGE | 천연 향료 | 팩트시트 §1 주석, §3 |
| 8 | `C6S_SEC2` | SECTION | 간지 02 — 생산·품질·제품 | — |
| 9 | `C7_PRODUCTION` | BULLETS | 생산 역량 | 팩트시트 §3 |
| 10 | `C8_CERT` | TABLE | 인증·품질관리 | 팩트시트 §4, §5 |
| 11 | `C9_LINEUP` | TABLE | 제품 라인업 요약 | 팩트시트 §1 |
| 12 | `C10_NEXT` | CLOSING | 거래 문의·넥스트 스텝 | — |

## 2. 제품소개서 · 국문 (12장 / 규격 10~14)

| # | 논리 ID | 레이아웃 | 내용 | 근거 원천 |
|---|---|---|---|---|
| 1 | `P1_COVER` | COVER | 표지 | — |
| 2 | `P2_KEYMSG` | BULLETS | 핵심 메시지 요약 | brand-messages.md |
| 3 | `P2S_SEC1` | SECTION | 간지 01 — 제품 | — |
| 4 | `P3_LINEUP` | BULLETS | 라인업 개요 | 팩트시트 §1 |
| 5 | `P4_SPEC` | TABLE | 제품별 스펙표 (용량·성분·열량·유통기한·보관조건) | 팩트시트 §1 |
| 6 | `P5_FLAVOR` | IMAGE | 향 라인업 | 팩트시트 §1 주석 |
| 7 | `P6_PACKAGE` | IMAGE | 패키지 사양 | 팩트시트 §1, §3 |
| 8 | `P6S_SEC2` | SECTION | 간지 02 — 공급·취급 | — |
| 9 | `P7_PALLET` | TABLE | 케이스/팔레트 단위 | 팩트시트 §1 |
| 10 | `P8_CERT` | TABLE | 인증 현황 | 팩트시트 §4 |
| 11 | `P9_HANDLING` | BULLETS | 취급·진열 안내 | 팩트시트 §1, §8 |
| 12 | `P10_CONTACT` | CLOSING | 문의 | — |

> 스펙표 필수 항목 5개(용량·성분·열량·유통기한·보관조건)는 `P4_SPEC` 에 **전부** 등장해야 한다.
> 이 중 열량·유통기한·보관조건은 팩트시트에서 `[확인 필요]` 이므로 그대로 남긴다.

## 3. B2B 제안서 · 국문 (13장 / 규격 12~18)

| # | 논리 ID | 레이아웃 | 내용 | 맞춤 |
|---|---|---|---|---|
| 1 | `B1_COVER` | COVER | 표지 (상대 유형·맥락 명시) | 표기 |
| 2 | `B2_KEYMSG` | BULLETS | 핵심 메시지 요약 | 순서만 |
| 3 | `B2S_SEC1` | SECTION | 간지 01 — 왜 지금 탄산오름인가 | — |
| 4 | **`B3_FIT`** | BULLETS | 상대 맞춤 도입 근거 | **강제** |
| 5 | `B4_DIFF` | COMPARE | 브랜드 차별성 3요소 | 순서만 |
| 6 | `B4S_EVIDENCE` | IMAGE | 차별성 근거 | — |
| 7 | `B5_PRODUCTS` | TABLE | 제안 제품 구성 | 선택 |
| 8 | `B5S_SEC2` | SECTION | 간지 02 — 도입 실행 | — |
| 9 | **`B6_SCENARIO`** | IMAGE | 상대 맞춤 활용 시나리오 | **강제** |
| 10 | **`B7_SUPPLY`** | TABLE | 공급 조건 프레임 (MOQ·리드타임·물류) | **강제** |
| 11 | `B7S_QUALITY` | STATS *(대체: BULLETS)* | 품질 근거 지표 | — |
| 12 | `B8_EFFECT` | BULLETS | 기대 효과 | 표현만 |
| 13 | `B9_NEXT` | CLOSING | 넥스트 스텝 | 상대별 |

**`B7S_QUALITY` 의 STATS 사용 조건** — 자리표시자 맵: *"출처가 확인된 수치만. 세 칸을 채울
근거가 없으면 이 레이아웃을 쓰지 않습니다."* 팩트시트에서 세 칸을 채울 수 있는 조합은
아래 하나뿐이다.

| 칸 | 값 | 라벨 | 출처 |
|---|---|---|---|
| STAT1 | `84.9` | ITI 관능평가 | 소재자료 p.17 |
| STAT2 | `4Vol` | 카보네이션 | 소재자료 p.11 |
| STAT3 | `200` | 미네랄 경도 | 소재자료 p.16 |

이 세 값을 쓰지 않을 경우 STATS 를 쓰지 말고 `BULLETS` 로 대체한다(허용된 유일한 대체).
**기대 효과(`B8_EFFECT`)에는 STATS 를 쓰지 않는다** — 기대 효과 수치는 팩트시트에 없다.

## 4. 해외 바이어 · 영문

영문 레이아웃은 `COVER_EN` / `BULLETS_EN` / `TABLE_EN` **3종뿐**이다.
`SECTION` / `IMAGE` / `COMPARE` / `STATS` / `CLOSING` 의 영문 대응 레이아웃은 템플릿에 없다.
따라서 영문 덱은 이 3종만으로 구성하며, 국문 레이아웃과 **혼용하지 않는다.**

### 4-1. 회사소개서 · 영문 (12장)
`C1_COVER`(COVER_EN) → `C2_KEYMSG` → `C3_COMPANY` → `C4_LAVA` → `C5_TECH` → `C6_FLAVOR`
→ `C7_PRODUCTION` (여기까지 BULLETS_EN) → `C8_CERT`(TABLE_EN) → `C9_LINEUP`(TABLE_EN)
→ `C9S_IP`(TABLE_EN) → `C9S_TRACK`(BULLETS_EN) → `C10_NEXT`(BULLETS_EN)

### 4-2. 제품소개서 · 영문 (12장)
`P1_COVER`(COVER_EN) → `P2_KEYMSG` → `P3_LINEUP` (BULLETS_EN) → `P4_SPEC`(TABLE_EN)
→ `P5_FLAVOR`(BULLETS_EN) → `P6_PACKAGE`(TABLE_EN) → `P7_PALLET`(TABLE_EN)
→ `P8_CERT`(TABLE_EN) → `P9_HANDLING`(BULLETS_EN) → `P9S_EXPORT`(BULLETS_EN)
→ `P9S_OPEN`(TABLE_EN) → `P10_CONTACT`(BULLETS_EN)

### 4-3. B2B 제안서 · 영문 (13장)
`B1_COVER`(COVER_EN) → `B2_KEYMSG` → **`B3_FIT`** (BULLETS_EN) → `B4_DIFF`(TABLE_EN)
→ `B4S_EVIDENCE`(BULLETS_EN) → `B5_PRODUCTS`(TABLE_EN) → **`B6_SCENARIO`**(BULLETS_EN)
→ **`B7_SUPPLY`**(TABLE_EN) → `B7S_QUALITY`(BULLETS_EN) → `B7S_EXPORT`(TABLE_EN)
→ `B8_EFFECT`(BULLETS_EN) → `B8S_OPEN`(TABLE_EN) → `B9_NEXT`(BULLETS_EN)

---

## 5. 자리표시자 글자수 (템플릿 실측 · 코드와 동일)

| 레이아웃 | 자리표시자 | 제한 |
|---|---|---|
| COVER | `COVER_DOCTYPE` / `COVER_HEADLINE` / `COVER_TARGET` / `COVER_DATE` / `IMG_COVER` | 34 / 16×2행 / 30 / 30 / 40×2행 |
| SECTION | `SECTION_NUM` / `SECTION_TITLE` / `SECTION_DESC` | 2 / 18 / 46 |
| BULLETS | `TITLE` / `SUBTITLE` / `BODY_BULLETS` / `IMG_SIDE`(선택) / `SOURCE_NOTE` | 28 / 58 / 5개×30 / 40×2행 / 60 |
| TABLE | `TITLE` / `SUBTITLE` / `SPEC_TABLE` / `SOURCE_NOTE` | 28 / 58 / 4열×8행 / 60 |
| IMAGE | `TITLE` / `SUBTITLE` / `IMG_MAIN` / `IMG_CAPTION` / `BODY_HEAD` / `BODY_TEXT` / `SOURCE_NOTE` | 28 / 58 / 46×2행 / 50 / 16 / 3개×18 / 60 |
| COMPARE | `TITLE` / `SUBTITLE` / `COMPARE_L_LABEL` / `COMPARE_L_BODY` / `COMPARE_R_LABEL` / `COMPARE_R_BODY` / `SOURCE_NOTE` | 28 / 58 / 18 / 4개×22 / 18 / 4개×22 / 60 |
| STATS | `TITLE` / `SUBTITLE` / `STATn_NUM` / `STATn_LABEL` / `STATn_DESC` / `SOURCE_NOTE` | 28 / 58 / 5 / 14 / 20×2행 / 60 |
| CLOSING | `CLOSING_HEADLINE` / `STEPn_TEXT` / `CONTACT_INFO` | 20 / 14 / 60 |
| COVER_EN | `COVER_DOCTYPE_EN` / `COVER_HEADLINE_EN` / `COVER_TARGET_EN` / `COVER_DATE_EN` / `IMG_COVER_EN` | 60 / 26×2행 / 60 / 60 / 60×2행 |
| BULLETS_EN | `TITLE_EN` / `SUBTITLE_EN` / `BODY_BULLETS_EN` / `IMG_SIDE_EN`(선택) / `SOURCE_NOTE_EN` | 56 / 110 / 5개×60 / 60×2행 / 110 |
| TABLE_EN | `TITLE_EN2` / `SUBTITLE_EN2` / `SPEC_TABLE_EN` / `SOURCE_NOTE_EN2` | 56 / 110 / 4열×8행 / 110 |

표 셀 글자수 — 국문 1열 ≤12 / 2·3열 ≤18 / 4열 ≤16, 영문 1열 ≤24 / 2·3열 ≤32 / 4열 ≤28.
헤더 행은 `2E8F98` 바탕 흰 글씨로 템플릿에 고정되어 있다(코드가 건드리지 않는다).

### 맵 문서와 실측이 달랐던 지점 (실측 채택)

| 항목 | 맵 문서 | 템플릿 실측 | 채택 |
|---|---|---|---|
| IMAGE 레이아웃의 `TITLE`/`SUBTITLE`/`SOURCE_NOTE` | 미기재 | 존재 | **존재** (28/58/60 적용) |
| COMPARE 레이아웃의 `TITLE`/`SUBTITLE`/`SOURCE_NOTE` | 미기재 | 존재 | **존재** |
| STATS 레이아웃의 `TITLE`/`SUBTITLE`/`SOURCE_NOTE` | 미기재 | 존재 | **존재** |
| `STATn_DESC` 길이 | 20자 × 2행 | 자리표시자 문구엔 "24자 이내" | **20자 × 2행** (맵 채택) |
| TABLE_EN 자리표시자 이름 | `TITLE_EN` / `SUBTITLE_EN` / `SOURCE_NOTE_EN` | `TITLE_EN2` / `SUBTITLE_EN2` / `SOURCE_NOTE_EN2` | **실측(EN2)** |
| CLOSING 의 `STEPn_NUM` | 미기재 | 존재(01/02/03 고정) | **고정 요소로 분류** |
