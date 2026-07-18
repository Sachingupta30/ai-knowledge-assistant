# app/db/vector_store.py

import chromadb
from app.config import settings

chroma_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)

def get_collection(collection_name: str = "documents"):
    return chroma_client.get_or_create_collection(name=collection_name)