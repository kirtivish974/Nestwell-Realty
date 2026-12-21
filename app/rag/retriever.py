# app/rag/retriever.py
from app.config import COLLECTION_NAME
from app.rag.embeddings import get_client, get_vector_store


def retrieve_chunks(
    query: str,
    k: int = 4,
    collection_name: str = COLLECTION_NAME,
    alpha: float = 0.5,
):
    client = get_client()
    store = get_vector_store(client, collection_name)
    return store.similarity_search(query, k=k, alpha=alpha)