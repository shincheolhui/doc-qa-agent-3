import os
import json
import uuid
import shutil
import datetime as dt
from typing import List, Dict, Optional
from config import STORAGE_ROOT, DOCS_DIR, INDEX_DIR, METADATA_PATH

def _ensure_dir():
    os.makedirs(STORAGE_ROOT, exist_ok=True)
    os.makedirs(DOCS_DIR, exist_ok=True)
    os.makedirs(INDEX_DIR, exist_ok=True)

def load_metadata() -> List[Dict]:
    _ensure_dir()
    if not os.path.exists(METADATA_PATH):
        return []
    with open(METADATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_metadata(items: List[Dict]):
    _ensure_dir()
    with open(METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

def create_doc_entry(title: str, filename: str, page_count: int = 0) -> Dict:
    items = load_metadata()
    doc_id = dt.datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    entry = {
        "doc_id": doc_id,
        "title": title,
        "filename": filename,       # storage/docs/ 에 저장된 파일명
        "uploaded_at": dt.datetime.now().isoformat(timespec="seconds"),
        "page_count": page_count,   # PDF 페이지 수 또는 청킹 결과 수
        "status": "uploaded_only",  # "indexed" 로 업데이트
        "index_path": None,         # 인덱스 파일의 경로
        "notes": "",                # 메모
    }
    items.append(entry)
    save_metadata(items)
    return entry

def update_doc_entry(doc_id: str, **kwargs):
    items = load_metadata()
    for it in items:
        if it["doc_id"] == doc_id:
            it.update(kwargs)
            break
    save_metadata(items)

def delete_doc_entry(doc_id: str):
    items = load_metadata()
    items = [x for x in items if x["doc_id"] != doc_id]
    save_metadata(items)

def get_entry(doc_id: str) -> Optional[Dict]:
    for it in load_metadata():
        if it["doc_id"] == doc_id:
            return it
    return None

def list_docs(order_desc: bool = True) -> List[Dict]:
    items = load_metadata()
    items.sort(key=lambda x: x.get("uploaded_at", ""), reverse=order_desc)
    return items

def delete_document(doc_id: str) -> (bool, str):
    entry = get_entry(doc_id)
    if not entry:
        return False, "존재하지 않는 문서입니다."
        
    # 1) 원본 PDF 삭제
    pdf_path = os.path.join(DOCS_DIR, entry["filename"])
    if os.path.exists(pdf_path):
        os.remove(pdf_path)

    # 2) 인덱스 폴더 삭제
    if entry.get("index_path") and os.path.exists(entry["index_path"]):
        shutil.rmtree(entry["index_path"], ignore_errors=True)

    # 3) 메타데이터 삭제
    delete_doc_entry(doc_id)
    return True, "문서가 성공적으로 삭제되었습니다."