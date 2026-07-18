# app/api/chat_routes.py
import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.chat_schema import ChatRequest
from app.services.rag_service import (
    get_or_create_conversation,
    get_conversation_history,
    save_message,
    rewrite_query,
    search_relevant_chunks,
    build_rag_prompt,
)
from app.services.llm_service import ask_llm_streaming

router = APIRouter()


@router.post("/")
def chat(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Step 1: Get or create the conversation
    conversation = get_or_create_conversation(db, data.conversation_id, current_user.id)

    # Step 2: Load recent history (BEFORE adding the new message)
    history = get_conversation_history(db, conversation.id)

    # Step 3: Save the user's new message immediately
    save_message(db, conversation.id, role="user", content=data.message)

    # Step 4: Build the RAG prompt (rewrite question + search + build prompt)
    standalone_question = rewrite_query(history, data.message)
    chunks = search_relevant_chunks(standalone_question, current_user.id)
    prompt = build_rag_prompt(data.message, chunks, history)

    # Step 5: Stream the response back, saving the full answer once done
    def event_generator():
        # First event: tell the client which conversation this belongs to
        yield f"data: {json.dumps({'type': 'conversation_id', 'value': conversation.id})}\n\n"

        full_answer = ""
        for text_chunk in ask_llm_streaming(prompt):
            full_answer += text_chunk
            yield f"data: {json.dumps({'type': 'text', 'value': text_chunk})}\n\n"

        save_message(db, conversation.id, role="assistant", content=full_answer)

        # Final event: send citations, built from OUR retrieval metadata (Phase 3, Topic 10)
        citations = [
            {
                "document_id": c["metadata"].get("document_id"),
                "chunk_index": c["metadata"].get("chunk_index"),
            }
            for c in chunks
        ]
        yield f"data: {json.dumps({'type': 'citations', 'value': citations})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")