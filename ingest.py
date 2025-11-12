import os
from typing import Tuple, List
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from config import DOCS_DIR, INDEX_DIR, CHUNK_SIZE, CHUNK_OVERLAP
from embeddings_provider import get_embeddings
from storage_manager import create_doc_entry, update_doc_entry

from pdf_text import extract_text_pages, clean_text  # <-- 추가

def _pdf_to_pages(file_path: str) -> List[Document]:
    texts = extract_text_pages(file_path)  # 페이지별 문자열 리스트
    docs: List[Document] = []
    for i, text in enumerate(texts):
        docs.append(Document(page_content=text, metadata={"page": i + 1}))
    return docs

def _split_docs(pages: List[Document]) -> List[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", " ", ""],
    )
    # 청킹 전에도 한 번 더 세이프가드(혹시 섞여있을 수 있는 제어문자 제거)
    safe_pages = [Document(page_content=clean_text(d.page_content), metadata=d.metadata) for d in pages]
    return splitter.split_documents(safe_pages)

def ingest_pdf_from_path(src_path: str, title: str) -> Tuple[str, int]:

    """
    1) storage/docs 로 파일 복사
    2) 메타데이터 생성
    3) PDF -> pages -> chunks
    4) 임베딩 & FAISS 생성/저장
    5) 메타데이터 업데이트
    """
    os.makedirs(DOCS_DIR, exist_ok=True)

    filename = os.path.basename(src_path)
    dst_path = os.path.join(DOCS_DIR, filename)

    # 동일 파일명 충동 회피 (간단하게)
    base, ext = os.path.splitext(filename)
    n = 1
    while os.path.exists(dst_path):
        filename = f"{base}({n}){ext}"
        dst_path = os.path.join(DOCS_DIR, filename)
        n += 1

    # 복사
    with open(src_path, "rb") as rf, open(dst_path, "wb") as wf:
        wf.write(rf.read())

    # 메타데이터 생성
    entry = create_doc_entry(title=title or filename, filename=filename)

    # PDF -> pages -> chunks
    pages = _pdf_to_pages(dst_path)
    chunks = _split_docs(pages)

    # 임베딩 & 인덱스 생성
    embeddings = get_embeddings()
    vs = FAISS.from_documents(chunks, embeddings)

    # 인덱스 저장
    index_path = os.path.join(INDEX_DIR, entry["doc_id"])
    os.makedirs(index_path, exist_ok=True)
    vs.save_local(index_path)

    # 메타데이터 업데이트
    update_doc_entry(
        entry["doc_id"], 
        status="indexed",
        index_path=index_path,
        page_count=len(chunks), # 청킹 개수로 저장(실제 페이지 수로 바꾸고 싶으면 len(pages) 로 바꾸면 됨)
    )
    return entry["doc_id"], len(chunks)