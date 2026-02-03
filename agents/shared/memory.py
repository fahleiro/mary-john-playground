"""Memoria do agente usando LangChain com PGVector"""

import psycopg
from datetime import datetime
from typing import List, Dict, Optional
from langchain_postgres import PGVector
from langchain_core.documents import Document

from shared.embeddings import get_embeddings


class AgentMemory:
    """Memoria do agente usando PostgreSQL com pgvector via LangChain"""
    
    def __init__(self, db_name: str, host: str = "localhost", port: int = 5433, 
                 user: str = "postgres", password: str = "postgres"):
        
        # Connection string formato psycopg3
        self.connection_string = f"postgresql+psycopg://{user}:{password}@{host}:{port}/{db_name}"
        
        self.conn_params = {
            "dbname": db_name,
            "host": host,
            "port": port,
            "user": user,
            "password": password,
        }
        
        # Embeddings do LangChain
        self._embeddings = get_embeddings()
        
        # Inicializa banco e vectorstore
        self._init_db()
        self._init_vectorstore()
    
    def _get_conn(self):
        """Retorna conexao psycopg3"""
        return psycopg.connect(**self.conn_params)
    
    def _init_db(self):
        """Cria tabelas auxiliares se nao existirem"""
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                # Habilita extensao pgvector
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
                
                # Tabela de mensagens (metadados)
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS messages (
                        id SERIAL PRIMARY KEY,
                        sender VARCHAR(100) NOT NULL,
                        receiver VARCHAR(100) NOT NULL,
                        content TEXT NOT NULL,
                        timestamp TIMESTAMP DEFAULT NOW()
                    )
                """)
                
                # Tabela de pensamentos (metadados)
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS thoughts (
                        id SERIAL PRIMARY KEY,
                        content TEXT NOT NULL,
                        timestamp TIMESTAMP DEFAULT NOW()
                    )
                """)
                
                conn.commit()
    
    def _init_vectorstore(self):
        """Inicializa vectorstore do LangChain"""
        self._vectorstore = PGVector(
            embeddings=self._embeddings,
            collection_name="agent_memory",
            connection=self.connection_string,
            use_jsonb=True
        )
    
    def save_message(self, sender: str, receiver: str, content: str, 
                     embedding: Optional[List[float]] = None) -> int:
        """Salva uma mensagem"""
        # Salva na tabela de metadados
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO messages (sender, receiver, content) 
                       VALUES (%s, %s, %s) RETURNING id""",
                    (sender, receiver, content)
                )
                msg_id = cur.fetchone()[0]
                conn.commit()
        
        # Salva no vectorstore para busca semantica
        doc = Document(
            page_content=content,
            metadata={
                "type": "message",
                "sender": sender,
                "receiver": receiver,
                "msg_id": msg_id,
                "timestamp": datetime.now().isoformat()
            }
        )
        self._vectorstore.add_documents([doc])
        
        return msg_id
    
    def save_thought(self, content: str, embedding: Optional[List[float]] = None) -> int:
        """Salva um pensamento"""
        # Salva na tabela de metadados
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO thoughts (content) VALUES (%s) RETURNING id""",
                    (content,)
                )
                thought_id = cur.fetchone()[0]
                conn.commit()
        
        # Salva no vectorstore
        doc = Document(
            page_content=content,
            metadata={
                "type": "thought",
                "thought_id": thought_id,
                "timestamp": datetime.now().isoformat()
            }
        )
        self._vectorstore.add_documents([doc])
        
        return thought_id
    
    def get_messages(self, limit: int = 50) -> List[Dict]:
        """Retorna ultimas mensagens"""
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """SELECT sender, receiver, content, timestamp 
                       FROM messages ORDER BY timestamp DESC LIMIT %s""",
                    (limit,)
                )
                rows = cur.fetchall()
                messages = [
                    {
                        "sender": row[0],
                        "receiver": row[1],
                        "content": row[2],
                        "timestamp": row[3]
                    }
                    for row in rows
                ]
                return list(reversed(messages))
    
    def search_similar(self, query: str, limit: int = 5) -> List[Dict]:
        """Busca memorias similares usando vectorstore"""
        try:
            results = self._vectorstore.similarity_search_with_score(query, k=limit)
            return [
                {
                    "content": doc.page_content,
                    "metadata": doc.metadata,
                    "similarity": 1 - score  # Converte distancia para similaridade
                }
                for doc, score in results
            ]
        except Exception as e:
            print(f"[MEMORY] Erro na busca semantica: {e}")
            return []
    
    def get_conversation_context(self, limit: int = 10) -> str:
        """Retorna contexto da conversa para o prompt"""
        messages = self.get_messages(limit)
        if not messages:
            return "Nenhuma conversa anterior."
        
        context_lines = []
        for msg in messages:
            context_lines.append(f"{msg['sender']}: {msg['content']}")
        
        return "\n".join(context_lines)
    
    def get_relevant_context(self, query: str, 
                             recent_limit: int = 5, 
                             similar_limit: int = 3) -> str:
        """Retorna contexto combinando mensagens recentes e similares"""
        # Mensagens recentes
        recent = self.get_messages(recent_limit)
        
        # Mensagens similares via busca semantica
        similar = self.search_similar(query, similar_limit) if query else []
        
        context_parts = []
        
        if recent:
            context_parts.append("Conversa recente:")
            for msg in recent:
                context_parts.append(f"  {msg['sender']}: {msg['content']}")
        
        if similar:
            # Filtra similares que ja estao nas recentes
            recent_contents = {m['content'] for m in recent}
            unique_similar = [s for s in similar if s['content'] not in recent_contents]
            
            if unique_similar:
                context_parts.append("\nMemorias relevantes:")
                for mem in unique_similar:
                    sender = mem['metadata'].get('sender', 'unknown')
                    context_parts.append(f"  {sender}: {mem['content']}")
        
        return "\n".join(context_parts) if context_parts else "Nenhuma conversa anterior."
    
    def clear(self):
        """Limpa toda a memoria"""
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM messages")
                cur.execute("DELETE FROM thoughts")
                conn.commit()
        
        # Limpa vectorstore recriando a collection
        try:
            self._vectorstore.delete_collection()
            self._init_vectorstore()
        except Exception as e:
            print(f"[MEMORY] Erro ao limpar vectorstore: {e}")
