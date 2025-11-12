import os
import gradio as gr
from typing import List, Dict
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import PromptTemplate
from langchain_openai import OpenAIEmbeddings

from config import DOCS_DIR
from storage_manager import list_docs, get_entry, delete_document, update_doc_entry
from ingest import ingest_pdf_from_path
from embeddings_provider import get_embeddings

import re
CTRL = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")

def _preview(s: str, limit: int = 300) -> str:
    s = CTRL.sub("", s or "")
    s = re.sub(r"\s+", " ", s).strip()
    return (s[:limit] + "...") if len(s) > limit else s

# --------- UI helpers ---------
def _docs_table() -> List[List[str]]:
    rows = []
    for d in list_docs():
        rows.append([
            d["doc_id"],
            d.get("title",""),
            d.get("filename",""),
            d.get("status",""),
            str(d.get("page_count","")),
            d.get("uploaded_at",""),
        ])
    return rows

# --------- Tab 1: 업로드 & 인덱싱 ---------
def upload_and_index(file_path: str, title: str):
    if not file_path:
        return "파일을 선택하세요.", gr.update(value=_docs_table())
    try:
        doc_id, chunks = ingest_pdf_from_path(file_path, title or "")
        return f"✅ 인덱스 생성 완료: doc_id={doc_id}, chunks={chunks}", gr.update(value=_docs_table())
    except Exception as e:
        return f"❌ 실패: {e}", gr.update(value=_docs_table())

# --------- Tab 2: 관리 ---------
def refresh_docs():
    return gr.update(value=_docs_table())

def reindex(doc_id: str):
    entry = get_entry(doc_id)
    if not entry:
        return "존재하지 않는 doc_id 입니다.", gr.update(value=_docs_table())

    # 원본 파일 경로
    src_path = os.path.join(DOCS_DIR, entry["filename"])
    if not os.path.exists(src_path):
        return "원본 PDF가 존재하지 않습니다.", gr.update(value=_docs_table())

    try:
        # 기존 인덱스는 ingest 안에서 덮어쓰지 않으므로, 여기서 상태를 초기화 후 재인덱스
        update_doc_entry(doc_id, status="uploaded_only", index_path=None, page_count=0)
        # 재인덱스
        new_doc_id, chunks = ingest_pdf_from_path(src_path, entry.get("title",""))
        # 주의: ingest는 새 doc_id를 만듭니다. 기존 doc_id 유지가 필요하면 별도 함수로 구현하세요.
        return (
            f"⚠️ 안내: 재인덱스는 새 doc_id를 생성합니다. (old={doc_id} → new={new_doc_id}, chunks={chunks})",
            gr.update(value=_docs_table())
        )
    except Exception as e:
        return f"❌ 실패: {e}", gr.update(value=_docs_table())

def delete_doc(doc_id: str):
    ok, msg = delete_document(doc_id)
    return msg, gr.update(value=_docs_table())

# --------- Tab 3: 간단 검색 ---------
def list_doc_choices() -> List[str]:
    return [f"{d['doc_id']} | {d['title']}" for d in list_docs() if d.get("status") == "indexed"]

def _parse_choice(choice: str) -> str:
    # "docid | title" 형식에서 doc_id만 추출
    if not choice: return ""
    return choice.split("|")[0].strip()

def search_in_doc(choice: str, query: str, k: int):
    doc_id = _parse_choice(choice)
    if not doc_id:
        return "문서를 선택하세요.", []

    entry = get_entry(doc_id)
    if not entry or entry.get("status") != "indexed" or not entry.get("index_path"):
        return "해당 문서는 인덱스가 없습니다.", []

    try:
        embeddings = get_embeddings()
        vs = FAISS.load_local(entry["index_path"], embeddings, allow_dangerous_deserialization=True)
        # 점수까지 보고 싶다면:
        docs_scores = vs.similarity_search_with_score(query, k=k)
        results = []
        for d, score in docs_scores:
            prev = _preview(d.page_content, 300)
            results.append(f"[score={score:.4f}] p{d.metadata.get('page','?')} :: {prev}")
        return f"총 {len(results)}개", results
    except Exception as e:
        return f"❌ 실패: {e}", []

# --------- Gradio app ---------
with gr.Blocks(title="Doc & VectorDB Console") as demo:
    gr.Markdown("# 📚 문서 & 벡터DB 관리 콘솔")
    with gr.Tab("1) 업로드 & 인덱싱"):
        with gr.Row():
            file_in = gr.File(label="PDF 선택", file_count="single", file_types=[".pdf"], type="filepath")
        title_in = gr.Textbox(label="문서 제목 (선택)", placeholder="예: 인사 규정 v3.1")
        run_btn = gr.Button("인덱스 생성", variant="primary")
        status_out = gr.Markdown()
        table = gr.Dataframe(headers=["doc_id","title","filename","status","chunks","uploaded_at"], value=_docs_table(), interactive=False)

        run_btn.click(upload_and_index, inputs=[file_in, title_in], outputs=[status_out, table])

    with gr.Tab("2) 문서/인덱스 관리"):
        refresh_btn = gr.Button("목록 새로고침")
        table2 = gr.Dataframe(headers=["doc_id","title","filename","status","chunks","uploaded_at"], value=_docs_table(), interactive=False)
        with gr.Row():
            doc_id_in = gr.Textbox(label="doc_id", placeholder="예: 20251112-123456-abc123")
        with gr.Row():
            reindex_btn = gr.Button("재인덱스(새 doc_id 생성됨)")
            delete_btn = gr.Button("문서 + 인덱스 삭제", variant="stop")
        manage_status = gr.Markdown()

        refresh_btn.click(refresh_docs, outputs=[table2])
        reindex_btn.click(reindex, inputs=[doc_id_in], outputs=[manage_status, table2])
        delete_btn.click(delete_doc, inputs=[doc_id_in], outputs=[manage_status, table2])

    with gr.Tab("3) 간단 검색(Semantic)"):
        doc_choice = gr.Dropdown(label="검색할 인덱스 선택", choices=list_doc_choices(), interactive=True)
        reload_choices = gr.Button("인덱스 목록 새로고침")
        query_in = gr.Textbox(label="질문/검색어", placeholder="예: 연차 사용 기준은?")
        topk = gr.Slider(label="Top K", minimum=1, maximum=10, step=1, value=4)
        search_btn = gr.Button("검색", variant="primary")
        search_info = gr.Markdown()
        search_results = gr.JSON()

        reload_choices.click(lambda: gr.update(choices=list_doc_choices()), outputs=[doc_choice])
        search_btn.click(search_in_doc, inputs=[doc_choice, query_in, topk], outputs=[search_info, search_results])

if __name__ == "__main__":
    # 필요하면 서버용 host/port 지정 가능
    # demo.launch(server_name="0.0.0.0", server_port=7860)
    demo.launch()
