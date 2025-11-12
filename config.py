import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", None)
OPNEAI_EMBEDDING_MODEL = os.getenv("OPNEAI_EMBEDDING_MODEL", "text-embedding-3-small")

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1200"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))

STORAGE_ROOT = "storage"
DOCS_DIR = os.path.join(STORAGE_ROOT, "docs")
INDEX_DIR = os.path.join(STORAGE_ROOT, "indexes")
METADATA_PATH = os.path.join(STORAGE_ROOT, "metadata.json")








