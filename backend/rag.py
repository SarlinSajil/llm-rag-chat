from typing import List, Tuple, Dict, Any, cast
import chromadb
from chromadb.utils import embedding_functions
from .config import settings


# Use OpenAI embeddings via chroma helper
openai_ef = embedding_functions.OpenAIEmbeddingFunction(
    api_key=settings.OPENAI_API_KEY,
    model_name=settings.OPENAI_EMBED_MODEL,
)


_client = chromadb.PersistentClient(path=settings.CHROMA_DIR)


def collection_name_for_user(user_id: int) -> str:
    return f"user_{user_id}_docs"


def get_collection(user_id: int):
    name = collection_name_for_user(user_id)
    try:
        return _client.get_collection(name)
    except Exception:
        # Type ignore for embedding function compatibility
        return _client.create_collection(name, embedding_function=openai_ef)  # type: ignore


def add_chunks(user_id: int, doc_id: int, chunks: List[str], filename: str) -> int:
    coll = get_collection(user_id)
    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    # Convert to proper metadata format that ChromaDB expects
    metas = [{"doc_id": str(doc_id), "filename": filename, "chunk": str(i)} for i in range(len(chunks))]
    coll.add(ids=ids, documents=chunks, metadatas=metas)  # type: ignore
    return len(chunks)


def retrieve(user_id: int, query: str, k: int = 4) -> Tuple[List[str], List[Dict[str, Any]]]:
    coll = get_collection(user_id)
    res = coll.query(query_texts=[query], n_results=k)
    
    # Safe extraction with proper type handling
    docs_result = res.get("documents", [[]])
    metas_result = res.get("metadatas", [[]])
    
    docs = docs_result[0] if docs_result and len(docs_result) > 0 else []
    metas = metas_result[0] if metas_result and len(metas_result) > 0 else []
    
    # Cast to expected types for compatibility
    return cast(List[str], docs), cast(List[Dict[str, Any]], metas)