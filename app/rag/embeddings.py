# app/rag/embeddings.py
import os
import weaviate
from weaviate.classes.init import AdditionalConfig, Timeout
from weaviate.classes.config import Configure, Property, DataType
from langchain_weaviate.vectorstores import WeaviateVectorStore
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.config import COLLECTION_NAME, GOOGLE_API_KEY

_client = None
_store_cache = {}


def get_client():
    """Reuse a single local/Docker Weaviate client."""
    global _client
    if _client is None:
        weaviate_url = os.getenv("WEAVIATE_URL", "http://localhost:8080")
        host = weaviate_url.replace("http://", "").replace("https://", "").split(":")[0]
        port = int(weaviate_url.split(":")[-1]) if ":" in weaviate_url else 8080

        _client = weaviate.connect_to_local(
            host=host,
            port=port,
            grpc_port=50051,
            additional_config=AdditionalConfig(
                timeout=Timeout(init=30, query=60, insert=60)
            ),
        )
    return _client


def get_embeddings():
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=GOOGLE_API_KEY,
    )


def ensure_collection(client, collection_name: str = COLLECTION_NAME):
    if not client.collections.exists(collection_name):
        client.collections.create(
            name=collection_name,
            vector_config=Configure.Vectors.self_provided(),
            properties=[
                Property(name="text", data_type=DataType.TEXT),
                Property(name="source", data_type=DataType.TEXT),
                Property(name="type", data_type=DataType.TEXT),
                Property(name="Document_Title", data_type=DataType.TEXT),
                Property(name="Section", data_type=DataType.TEXT),
                Property(name="Subsection", data_type=DataType.TEXT),
            ],
        )
    return collection_name


def get_vector_store(client, collection_name: str = COLLECTION_NAME):
    if collection_name not in _store_cache:
        _store_cache[collection_name] = WeaviateVectorStore(
            client=client,
            index_name=collection_name,
            text_key="text",
            embedding=get_embeddings(),
        )
    return _store_cache[collection_name]


def store_chunks(chunks: list[Document], collection_name: str = COLLECTION_NAME):
    client = get_client()
    ensure_collection(client, collection_name)
    store = get_vector_store(client, collection_name)
    store.add_documents(chunks)
    return client, store