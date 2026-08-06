---
name: pptx-tools
description: 파워포인트(.pptx) 발표 자료를 만들거나 읽거나 편집할 때 사용. 발표 슬라이드·제안 덱 작성, 제목/본문/표/이미지 배치, 텍스트 추출, pptx↔PDF/이미지 변환. 사용자가 PPT·슬라이드·발표자료를 언급하거나 .pptx 산출물을 요청하면 이 skill 을 쓴다.
---

# 파워포인트(.pptx) 처리

워크스페이스에서 작업, 결과는 **`share_file`** 로 전달.

## 도구

- **python-pptx**: 생성/편집. 설치 — `uv tool install python-pptx` 또는 `uv pip install --system python-pptx`
- **libreoffice** (soffice, 설치됨): pptx ↔ PDF, 슬라이드 → 이미지
- **pdftoppm** (설치됨): PDF → PNG (썸네일/미리보기)

## 생성 — python-pptx

```python
from pptx import Presentation
from pptx.util import Inches, Pt
prs = Presentation()
# 표지
s = prs.slides.add_slide(prs.slide_layouts[0])
s.shapes.title.text = "2026 사업 계획"
s.placeholders[1].text = "기획팀"
# 본문
s = prs.slides.add_slide(prs.slide_layouts[1])
s.shapes.title.text = "추진 배경"
body = s.placeholders[1].text_frame
body.text = "첫 번째 항목"
body.add_paragraph().text = "두 번째 항목"
prs.save("deck.pptx")
```
한글 폰트(Noto CJK)는 컨테이너에 있어 그대로 렌더된다.

## 텍스트 추출

```python
from pptx import Presentation
for i, s in enumerate(Presentation("deck.pptx").slides, 1):
    for sh in s.shapes:
        if sh.has_text_frame:
            print(f"[slide {i}] {sh.text_frame.text}")
```

## PDF / 이미지 변환 (미리보기·검토용)

```bash
soffice --headless -env:UserInstallation=file:///tmp/lo_$$ \
  --convert-to pdf --outdir . deck.pptx
pdftoppm -r 120 -png deck.pdf slide      # slide-1.png, slide-2.png ...
```
변환 후 이미지를 직접 보고 레이아웃이 깨지지 않았는지 확인한 뒤 사용자에게 전달한다.

## 마무리

```
share_file("deck.pptx")
```
