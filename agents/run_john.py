#!/usr/bin/env python3
"""Script para iniciar o agente John"""

import uvicorn
import sys
import os

# Adiciona o diretorio agents ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from john.config import AGENT_PORT

if __name__ == "__main__":
    print("Iniciando agente John...")
    uvicorn.run(
        "john.agent:app",
        host="0.0.0.0",
        port=AGENT_PORT,
        reload=False
    )
