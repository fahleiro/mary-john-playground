import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import httpx

from shared.models import AgentStatus, ThinkRequest, ThinkResponse, ReceiveRequest
from shared.memory import AgentMemory
from shared import llm
from mary.config import (
    AGENT_NAME, AGENT_PORT, OTHER_AGENT_NAME, OTHER_AGENT_URL,
    DB_NAME, DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, SYSTEM_PROMPT
)

app = FastAPI(title=f"Agent {AGENT_NAME}")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Estado do agente
last_activity = datetime.now()
memory: AgentMemory = None
is_thinking = False


def log(msg: str):
    """Log formatado com timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [{AGENT_NAME}] {msg}")


async def check_john_online() -> bool:
    """Verifica se John esta online"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{OTHER_AGENT_URL}/status")
            return response.status_code == 200
    except:
        return False


async def start_conversation_if_empty():
    """Inicia conversa se nao houver mensagens anteriores"""
    await asyncio.sleep(5)
    
    messages = memory.get_messages(limit=1)
    if messages:
        log("Ja existe historico de conversa")
        return
    
    # Aguarda John estar online
    log(f"Aguardando {OTHER_AGENT_NAME} ficar online...")
    for _ in range(30):
        if await check_john_online():
            log(f"{OTHER_AGENT_NAME} esta online!")
            await asyncio.sleep(2)
            await think()
            return
        await asyncio.sleep(1)
    
    log(f"{OTHER_AGENT_NAME} nao ficou online. Iniciando conversa mesmo assim...")
    await think()


@app.on_event("startup")
async def startup():
    global memory
    memory = AgentMemory(
        db_name=DB_NAME,
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD
    )
    log(f"Agente iniciado na porta {AGENT_PORT}")
    
    # Mary inicia a conversa se nao houver historico
    asyncio.create_task(start_conversation_if_empty())


@app.get("/status")
async def get_status() -> AgentStatus:
    """Retorna status do agente"""
    return AgentStatus(
        name=AGENT_NAME,
        online=True,
        last_activity=last_activity
    )


@app.get("/messages")
async def get_messages(limit: int = 50):
    """Retorna historico de mensagens"""
    messages = memory.get_messages(limit)
    return {"messages": messages}


async def auto_reply(delay: float = 2.0):
    """Responde automaticamente apos um delay"""
    global is_thinking
    
    if is_thinking:
        return
    
    await asyncio.sleep(delay)
    
    try:
        await think()
    except Exception as e:
        log(f"Erro no auto-reply: {e}")


@app.post("/receive")
async def receive_message(request: ReceiveRequest):
    """Recebe mensagem de outro agente"""
    global last_activity
    last_activity = datetime.now()
    
    # Salva mensagem recebida (embedding gerado automaticamente pelo memory)
    memory.save_message(
        sender=request.sender,
        receiver=AGENT_NAME,
        content=request.content
    )
    
    log(f"<- {request.sender}: \"{request.content}\"")
    
    # Agenda resposta automatica
    asyncio.create_task(auto_reply(delay=3.0))
    
    return {"status": "received", "from": request.sender}


@app.post("/think")
async def think(request: ThinkRequest = None) -> ThinkResponse:
    """Agente pensa e decide o que fazer"""
    global last_activity, is_thinking
    
    if is_thinking:
        return ThinkResponse(
            thought="Ja estou pensando...",
            message=None,
            sent_to=None
        )
    
    is_thinking = True
    last_activity = datetime.now()
    
    try:
        # Pega contexto recente para usar na busca semantica
        recent_context = memory.get_conversation_context(limit=3)
        
        # Carrega contexto combinando recentes e similares
        context = memory.get_relevant_context(
            query=recent_context,
            recent_limit=8,
            similar_limit=3
        )
        
        # Monta prompt
        prompt = f"""{context}

Agora e sua vez de falar. O que voce diz para {OTHER_AGENT_NAME}?"""
        
        # Gera resposta usando LangChain
        log("Pensando...")
        response = await llm.generate(prompt, SYSTEM_PROMPT)
        
        if not response:
            response = f"Oi {OTHER_AGENT_NAME}!"
        
        # Salva pensamento
        memory.save_thought(f"Pensei em dizer: {response}")
        
        # Salva mensagem enviada
        memory.save_message(
            sender=AGENT_NAME,
            receiver=OTHER_AGENT_NAME,
            content=response
        )
        
        log(f"-> {OTHER_AGENT_NAME}: \"{response}\"")
        
        # Envia para o outro agente
        sent = False
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.post(
                    f"{OTHER_AGENT_URL}/receive",
                    json={"sender": AGENT_NAME, "content": response}
                )
                sent = True
        except Exception as e:
            log(f"Erro ao enviar para {OTHER_AGENT_NAME}: {e}")
        
        return ThinkResponse(
            thought=f"Decidi falar com {OTHER_AGENT_NAME}",
            message=response,
            sent_to=OTHER_AGENT_NAME if sent else None
        )
    finally:
        is_thinking = False


@app.post("/clear")
async def clear_memory():
    """Limpa memoria do agente"""
    memory.clear()
    log("Memoria limpa")
    return {"status": "cleared"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=AGENT_PORT)
