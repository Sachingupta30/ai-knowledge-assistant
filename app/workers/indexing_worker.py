# app/workers/indexing_worker.py (updated)

import logging
from app.workers.celery_app import celery_app
from app.services.document_service import process_and_store_document
from app.db.database import SessionLocal
from app.models.document import Document

logger = logging.getLogger(__name__)

@celery_app.task
def index_document_task(file_path: str, document_id: int, owner_id: int):
    logger.info(f"Starting indexing for document_id={document_id}")
    try:
        num_chunks = process_and_store_document(file_path, document_id, owner_id)
        
        db = SessionLocal()
        document = db.query(Document).filter(Document.id == document_id).first()
        document.status = "ready"
        db.commit()
        db.close()
        
        logger.info(f"Successfully indexed document_id={document_id}, chunks={num_chunks}")
        return {"status": "success", "chunks_created": num_chunks}
    
    except Exception as e:
        logger.error(f"Failed to index document_id={document_id}: {e}")
        db = SessionLocal()
        document = db.query(Document).filter(Document.id == document_id).first()
        document.status = "failed"
        db.commit()
        db.close()
        raise e