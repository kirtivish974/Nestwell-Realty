# app/rag/ingestion.py
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.config import DATASET_DIR, COLLECTION_NAME
from app.rag.chunking import run_chunking_pipeline
from app.rag.embeddings import store_chunks


def run_ingestion():
    chunks = run_chunking_pipeline(str(DATASET_DIR))
    client, _ = store_chunks(chunks, collection_name=COLLECTION_NAME)
    print(f"Stored {len(chunks)} chunks in Weaviate collection '{COLLECTION_NAME}'")
    client.close()


if __name__ == "__main__":
    run_ingestion()