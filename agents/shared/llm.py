"""Modulo LLM usando LangChain com Ollama"""

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
from typing import Optional

OLLAMA_URL = "http://localhost:11434"
OLLAMA_MODEL = "llama3.1:latest"

# Instancia do modelo
_llm = ChatOllama(
    model=OLLAMA_MODEL,
    base_url=OLLAMA_URL,
    temperature=0.7
)


async def generate(prompt: str, system_prompt: Optional[str] = None) -> str:
    """Gera resposta usando ChatOllama"""
    messages = []
    
    if system_prompt:
        messages.append(SystemMessage(content=system_prompt))
    
    messages.append(HumanMessage(content=prompt))
    
    try:
        response = await _llm.ainvoke(messages)
        return response.content.strip()
    except Exception as e:
        print(f"[LLM] Erro: {e}")
        return ""


def generate_sync(prompt: str, system_prompt: Optional[str] = None) -> str:
    """Versao sincrona do generate"""
    messages = []
    
    if system_prompt:
        messages.append(SystemMessage(content=system_prompt))
    
    messages.append(HumanMessage(content=prompt))
    
    try:
        response = _llm.invoke(messages)
        return response.content.strip()
    except Exception as e:
        print(f"[LLM] Erro: {e}")
        return ""
