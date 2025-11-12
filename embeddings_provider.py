from typing import Optional
from langchain_openai import OpenAIEmbeddings
from config import OPENAI_API_KEY, OPENAI_BASE_URL, OPNEAI_EMBEDDING_MODEL

def get_embeddings():
    """
    기본: OpenAI 임베딩 사용.
    - 차후 로컬 임베딩으로 바꾸고 싶으면 여기만 교체하면 됩니다.
    """
    if not OPENAI_API_KEY:
        raise RuntimeError(
            "OPENAI_API_KEY 가 설정되어 있지 않습니다. .env 에 키를 설정하세요."
        )
    kwargs = {}
    if OPENAI_BASE_URL:
        kwargs["base_url"] = OPENAI_BASE_URL

    return OpenAIEmbeddings(
        model=OPNEAI_EMBEDDING_MODEL,
        api_key=OPENAI_API_KEY,
        **kwargs
    )
    