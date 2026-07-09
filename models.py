from pydantic import BaseModel
from typing import List, Optional, Any

class AgentRequest(BaseModel):
    request: str

class AgentResponse(BaseModel):
    message: str
    document_path: Optional[str] = None
    execution_plan: List[str] = []
    final_result: Optional[Any] = None
