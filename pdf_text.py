# pdf_text.py
from typing import List
import re

# 1) 가독성 정규화 (제어문자/널 제거, 공백 정리, 합자 보정 등)
_CTRL_PATTERN = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")
_LIGATURES = {
    "ﬁ": "fi",
    "ﬂ": "fl",
    "ﬀ": "ff",
    "ﬃ": "ffi",
    "ﬄ": "ffl",
    "’": "'",
    "“": '"',
    "”": '"',
    "–": "-",
    "—": "-",
    "\u00A0": " ",
}

def clean_text(s: str) -> str:
    if not s:
        return ""
    for k, v in _LIGATURES.items():
        s = s.replace(k, v)
    s = _CTRL_PATTERN.sub("", s)      # 제어문자 제거
    s = re.sub(r"[ \t]+", " ", s)     # 연속 공백 1칸
    s = re.sub(r"\n{3,}", "\n\n", s)  # 너무 많은 개행 줄이기
    return s.strip()

def printable_ratio(s: str) -> float:
    if not s:
        return 0.0
    printable = sum(ch.isprintable() for ch in s)
    return printable / max(1, len(s))

# 2) 페이지 단위 텍스트 추출 (1순위 PyMuPDF, 실패/저품질 시 2순위 pdfminer.six)
def extract_text_pages(path: str) -> List[str]:
    pages: List[str] = []

    # (A) PyMuPDF 우선
    try:
        import fitz  # PyMuPDF
        with fitz.open(path) as doc:
            for p in doc:
                t = p.get_text("text")  # 레이아웃 반영 텍스트
                t = clean_text(t)
                pages.append(t)
    except Exception:
        pages = []

    # 최소 품질 확인(페이지별 가독성/길이)
    good = [t for t in pages if len(t) >= 20 and printable_ratio(t) >= 0.6]

    # (B) 품질이 낮거나 비어있으면 pdfminer로 폴백
    if len(pages) == 0 or len(good) < max(1, int(0.5 * max(1, len(pages)))):
        try:
            from pdfminer.high_level import extract_text
            # pdfminer는 page_numbers로 페이지별 추출 가능
            # 페이지 수를 알기 위해 한 번 전체 텍스트를 호출하지 않고,
            # 실패 시엔 대략 200페이지까지 시도(대부분의 내부 문서엔 충분)
            # 필요시 PyMuPDF가 열리면 page count를 얻어서 넘겨도 됨.
            fallback_pages: List[str] = []
            # 안전빵: 0~199 시도, 실패하면 break
            for i in range(0, 200):
                try:
                    t = extract_text(path, page_numbers=[i])
                    if t is None:
                        if i == 0:   # 첫 페이지부터 None이면 더 이상 없음
                            break
                        # None이지만 앞서 페이지가 있었다면 종료
                        break
                    t = clean_text(t)
                    if not t and i > 0:
                        # 빈 페이지가 이어지면 종료
                        break
                    fallback_pages.append(t)
                except Exception:
                    break
            if fallback_pages:
                pages = fallback_pages
        except Exception:
            pass

    # 최종 정리
    if not pages:
        pages = [""]  # 최소 1페이지 보장
    return pages
