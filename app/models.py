from pydantic import BaseModel, Field
from typing import Optional

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="The user's message")
    tenant_id: str = Field(..., min_length=1, description="The tenant identifier")

class ChatResponse(BaseModel):
    reply: str
    model: str
    tenant_id: str
    request_id: str
