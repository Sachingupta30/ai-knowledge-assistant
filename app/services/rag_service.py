# app/services/rag_service.py

from app.services.llm_service import ask_llm

def rewrite_query(conversation_history: list[dict], new_question: str) -> str:
    """
    Turns a follow-up question into a standalone question, 
    using the recent conversation history. (Phase 3, Topic 9)
    """
    if not conversation_history:
        # No history yet — nothing to rewrite, the question is already standalone
        return new_question

    history_text = "\n".join([f"{m['role']}: {m['content']}" for m in conversation_history])

    prompt = f"""Given this conversation history, rewrite the follow-up question into a 
        complete, standalone question that includes any necessary context. 
        Only output the rewritten question, nothing else.

        Conversation history:
        {history_text}

        Follow-up question: {new_question}

        Standalone question:"""

    standalone_question = ask_llm(prompt, temperature=0.0, max_tokens=100)
    return standalone_question.strip()



from app.db.vector_store import get_collection
from app.services.document_service import embedding_model
import logging
logger = logging.getLogger(__name__)

def search_relevant_chunks(question: str, owner_id: int, top_k: int = 3) -> list[dict]:
    """
    Embed the question and search ChromaDB, filtered to only 
    THIS user's documents. (Phase 2, Topics 1-3 & 7)
    """
    try:
        query_embedding = embedding_model.encode(question).tolist()

        collection = get_collection()
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"owner_id": owner_id}   # metadata filtering — Phase 2, Topic 7!
        )

        chunks = []
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]

        for text, metadata in zip(documents, metadatas):
            chunks.append({"text": text, "metadata": metadata})

        return chunks
    except Exception as e:
        logger.error(f"Vector search failed: {e}")
        return [] # fail gracefully — treat it like "no relevant chunks found"


def build_rag_prompt(question: str, chunks: list[dict], conversation_history: list[dict]) -> str:
    """
    Combines retrieved context + the question into a final prompt,
    following hallucination-reduction best practices. (Phase 3, Topic 11)
    """
    if not chunks:
        context_text = "(No relevant information found in the uploaded documents.)"
    else:
        context_text = "\n\n".join([f"[Source: {c['metadata'].get('document_id')}] {c['text']}" for c in chunks])

    history_text = ""
    if conversation_history:
        history_text = "\n".join([f"{m['role']}: {m['content']}" for m in conversation_history])

    prompt = f"""You are a helpful assistant answering questions about the user's uploaded documents.
        Answer the question using ONLY the context below. Do not use any outside knowledge.
        If the context does not contain enough information to answer, respond exactly with:
        "I don't have enough information to answer that."

        Conversation so far:
        {history_text}

        Context:
        {context_text}

        Question: {question}
        """
    return prompt


def generate_rag_answer(conversation_history: list[dict], question: str, owner_id: int) -> dict:
    """
    The full RAG query pipeline, end to end.
    """
    # Step 1: Rewrite the question to be standalone (Phase 3, Topic 9)
    standalone_question = rewrite_query(conversation_history, question)

    # Step 2 & 3: Embed + search, filtered to this user (Phase 2 + Phase 3, Topic 9)
    chunks = search_relevant_chunks(standalone_question, owner_id)

    # Step 4: Build the grounded prompt (Phase 3, Topic 11)
    prompt = build_rag_prompt(question, chunks, conversation_history)

    # Step 5: Generate the answer
    answer = ask_llm(prompt, temperature=0.2, max_tokens=500)

    # Step 6: Prepare citations (Phase 3, Topic 10)
    citations = [c["metadata"] for c in chunks]

    return {
        "answer": answer,
        "citations": citations,
        "standalone_question": standalone_question
    }

# app/services/rag_service.py (add these)

from typing import Optional

from sqlalchemy.orm import Session
from app.models.conversation import Conversation, Message

def get_or_create_conversation(db: Session, conversation_id: Optional[int], owner_id: int) -> Conversation:
    if conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.owner_id == owner_id
        ).first()
        if conversation:
            return conversation

    # No valid existing conversation — create a new one
    conversation = Conversation(owner_id=owner_id)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def get_conversation_history(db: Session, conversation_id: int, limit: int = 10) -> list[dict]:
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at.desc()).limit(limit).all()

    # Reverse so it's in chronological order (oldest first) — we fetched newest-first above
    messages.reverse()

    return [{"role": m.role, "content": m.content} for m in messages]


def save_message(db: Session, conversation_id: int, role: str, content: str):
    message = Message(conversation_id=conversation_id, role=role, content=content)
    db.add(message)
    db.commit()

def test():
    result = generate_rag_answer(
        conversation_history=[],
        question="title of the document",
        owner_id=1   # use whatever user ID you used to upload your test PDF
    )
    print(result)

# test()