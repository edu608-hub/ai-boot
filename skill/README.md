# skill/ — 1세대 스킬 9종 (역할 정의 원문 · 이력 보존)

**운영에 쓰이는 스킬은 여기가 아니라 `.claude/skills/` 에 있다.**
Claude Code 가 실제로 읽는 위치는 `.claude/skills/<이름>/SKILL.md` 다.

이 폴더는 1세대에서 정리한 **역할과 책임 경계 정의**를 그대로 보존한 것이다.
"누가 무엇을 하고 무엇을 하지 않는가"의 원문이라 참조 가치가 있어 남긴다.

## 1세대 → 현재 매핑

| 1세대 (`skill/`) | 현재 (`.claude/skills/`) | 비고 |
|---|---|---|
| `tansanoreum-b2b-proposal-chatbot` | `tansan-proposal` | 진입점·오케스트레이터로 통합 |
| `tansanoreum-b2b-proposal-rewrite` | `tansan-proposal` + `.claude/hooks/` | 순서 강제·승인 checkpoint 는 **훅**이 맡는다 (문서가 아니라 기계가 막는다) |
| `situation-judge` | `tansan-situation-intake` + `tansan-judgment-table` | 5요소 확정과 판단표를 두 단계로 분리 |
| `spec-company-intro` | `spec/deck-plans.md` §1 | 규격은 스킬이 아니라 문서+코드(`layouts.py`)로 |
| `spec-product-intro` | `spec/deck-plans.md` §2 | 〃 |
| `spec-b2b-proposal` | `spec/deck-plans.md` §3 + `spec/counterpart-playbook.md` | 〃 |
| `output-format` | `spec/content-schema.md` + `scripts/tansan/validate.py` | 형식 규칙이 실행 가능한 검증기가 됨 |
| `checklist` | `tansan-checklist` + `scripts/run_checklist.py` | 21항목이 자동 판정기가 됨 |
| `pptx-tools` | `tansan-pptx-build` + `scripts/tansan/pptx_engine.py` | python-pptx 의존을 걷어내고 자체 엔진으로 대체 |

## 왜 옮겼나

1세대 스킬은 "무엇을 하지 마라"를 문장으로 적어 두었다. 문장은 지켜지지 않는다.
기계로 판정할 수 있는 금지는 전부 **훅과 검증기**로 내렸고, 규격은 **코드가 읽는 문서**로 옮겼다.
스킬 문서에는 판단이 필요한 부분만 남겼다.
