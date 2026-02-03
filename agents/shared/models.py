from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class Message(BaseModel):
    """Mensagem trocada entre agentes"""
    sender: str
    content: str
    timestamp: datetime = None
    
    def __init__(self, **data):
        if 'timestamp' not in data or data['timestamp'] is None:
            data['timestamp'] = datetime.now()
        super().__init__(**data)


class AgentStatus(BaseModel):
    """Status de um agente"""
    name: str
    online: bool
    last_activity: Optional[datetime] = None


class ThinkRequest(BaseModel):
    """Requisicao para o agente pensar"""
    context: Optional[str] = None


class ThinkResponse(BaseModel):
    """Resposta do agente apos pensar"""
    thought: str
    message: Optional[str] = None
    sent_to: Optional[str] = None


class ReceiveRequest(BaseModel):
    """Mensagem recebida de outro agente"""
    sender: str
    content: str
