# app/api/document_routes.py

import os
import shutil
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.document import Document
from app.schemas.document_schema import DocumentResponse
from app.workers.indexing_worker import index_document_task

router = APIRouter()

UPLOAD_DIR = "uploaded_files"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload", response_model=DocumentResponse)
def upload_document(
    file: UploadFile = File(...),
    # current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    print(f"Uploading file: {file.filename}")
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    current_user = db.query(User).filter(User.id == 1).first()
    # Step 1: Save the file to disk
    file_path = os.path.join(UPLOAD_DIR, f"{current_user.id}_{file.filename}")
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    # Step 2: Create a Document record with status "processing"
    document = Document(
        owner_id=current_user.id,
        filename=file.filename,
        status="processing"
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    # Step 3: Queue the background job — DO NOT process it here directly!
    index_document_task.delay(file_path, document.id, current_user.id)
    return document
