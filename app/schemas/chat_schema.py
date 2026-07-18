# app/schemas/chat_schema.py

from typing import Optional

from pydantic import BaseModel

class ChatRequest(BaseModel):
    conversation_id: Optional[int] = None   # None = start a NEW conversation
    message: str