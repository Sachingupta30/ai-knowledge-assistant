# app/services/document_service.py

from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from app.db.vector_store import get_collection

# Load the embedding model ONCE (loading it is a bit slow, so we don't want to redo this every call)
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")


def load_pdf_text(file_path: str) -> str:
    """Phase 3, Topic 3 — Document Loader"""
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text


def clean_text(text: str) -> str:
    """Phase 3, Topic 4 — Document Processing (simple version)"""
    import re
    text = re.sub(r'\s+', ' ', text)   # collapse extra whitespace
    return text.strip()


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """Phase 2, Topics 8 & 9 — Chunking + Overlap"""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += (chunk_size - overlap)
    return chunks


def process_and_store_document(file_path: str, document_id: int, owner_id: int):
    """
    The full indexing pipeline for one document:
    Load -> Clean -> Chunk -> Embed -> Store
    """
    raw_text = load_pdf_text(file_path)
    cleaned = clean_text(raw_text)
    chunks = chunk_text(cleaned)

    collection = get_collection()

    for i, chunk in enumerate(chunks):
        embedding = embedding_model.encode(chunk).tolist()
        collection.add(
            ids=[f"doc{document_id}_chunk{i}"],
            embeddings=[embedding],
            documents=[chunk],
            metadatas=[{
                "document_id": document_id,
                "owner_id": owner_id,   # important for metadata filtering later! (Phase 2, Topic 7)
                "chunk_index": i
            }]
        )

    return len(chunks)