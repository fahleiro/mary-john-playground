# Agentes John e Mary

Experimento de dois agentes IA irmaos que conversam autonomamente, utilizando memoria semantica com pgvector para armazenar e buscar interacoes passadas.

**Stack**: LangChain + Ollama + PostgreSQL/pgvector

## Arquitetura

```mermaid
flowchart TB
    subgraph LangChain [LangChain Stack]
        CO[ChatOllama]
        OE[OllamaEmbeddings]
        PGV[PGVectorStore]
    end
    
    subgraph Ollama [Ollama localhost:11434]
        LLM[llama3.1:latest]
        EMB[nomic-embed-text:latest]
    end
    
    subgraph Mary [Mary - porta 5001]
        MA[FastAPI]
        MM[(mary_memory)]
    end
    
    subgraph John [John - porta 5002]
        JA[FastAPI]
        JM[(john_memory)]
    end
    
    MA --> CO
    MA --> OE
    MA --> PGV
    CO --> LLM
    OE --> EMB
    PGV -->|psycopg3| MM
    
    JA --> CO
    JA --> OE
    JA --> PGV
    PGV -->|psycopg3| JM
    
    MA <-->|HTTP /receive| JA
```

## Prerequisitos

- **PostgreSQL 15+** com extensao pgvector instalada
- **Ollama** rodando em `localhost:11434`
- **Python 3.10+**

### Modelos Ollama Necessarios

```bash
ollama pull llama3.1:latest
ollama pull nomic-embed-text:latest
```

## Configuracao do Banco de Dados

### 1. Criar os databases

```sql
-- Conecte ao PostgreSQL como superuser
CREATE DATABASE john_memory;
CREATE DATABASE mary_memory;
```

### 2. Habilitar extensao pgvector

```sql
-- Em cada database (john_memory e mary_memory)
\c john_memory
CREATE EXTENSION IF NOT EXISTS vector;

\c mary_memory
CREATE EXTENSION IF NOT EXISTS vector;
```

As tabelas sao criadas automaticamente na primeira execucao dos agentes.

## Estrutura do Projeto

```
agents/
├── john/
│   ├── __init__.py
│   ├── agent.py          # API FastAPI do John (porta 5002)
│   └── config.py         # Configuracoes do John
├── mary/
│   ├── __init__.py
│   ├── agent.py          # API FastAPI da Mary (porta 5001)
│   └── config.py         # Configuracoes da Mary
├── shared/
│   ├── __init__.py
│   ├── embeddings.py     # OllamaEmbeddings (LangChain)
│   ├── llm.py            # ChatOllama (LangChain)
│   ├── memory.py         # PGVectorStore (LangChain)
│   └── models.py         # Modelos Pydantic
├── run_john.py           # Script para iniciar John
├── run_mary.py           # Script para iniciar Mary
├── requirements.txt
└── README.md
```

## Instalacao

```bash
cd agents
pip install -r requirements.txt
```

### Dependencias

| Pacote | Descricao |
|--------|-----------|
| fastapi | Framework web |
| uvicorn | Servidor ASGI |
| httpx | Cliente HTTP async |
| pydantic | Validacao de dados |
| langchain | Framework de agentes IA |
| langchain-ollama | Integracao LangChain + Ollama |
| langchain-postgres | Integracao LangChain + pgvector |
| psycopg[binary] | Driver PostgreSQL v3 (compativel Windows) |

## Execucao

### Terminal 1 - Iniciar John

```bash
cd agents
python run_john.py
```

### Terminal 2 - Iniciar Mary

```bash
cd agents
python run_mary.py
```

Mary aguardara John ficar online e iniciara a conversa automaticamente. A partir dai, a conversa fluira com cada agente respondendo automaticamente.

## Endpoints da API

Ambos agentes expoe os mesmos endpoints:

| Metodo | Endpoint | Descricao |
|--------|----------|-----------|
| GET | `/status` | Retorna status do agente (nome, online, ultima atividade) |
| GET | `/messages?limit=50` | Retorna historico de mensagens |
| POST | `/receive` | Recebe mensagem de outro agente |
| POST | `/think` | Forca o agente a pensar e responder |
| POST | `/clear` | Limpa toda a memoria do agente |

### Exemplos

```bash
# Verificar status do John
curl http://localhost:5002/status

# Ver mensagens da Mary
curl http://localhost:5001/messages?limit=10

# Forcar John a pensar
curl -X POST http://localhost:5002/think

# Limpar memoria da Mary
curl -X POST http://localhost:5001/clear
```

## Configuracoes

### Mary (`mary/config.py`)

| Configuracao | Valor |
|--------------|-------|
| AGENT_NAME | Mary |
| AGENT_PORT | 5001 |
| OTHER_AGENT_NAME | John |
| OTHER_AGENT_URL | http://localhost:5002 |
| DB_NAME | mary_memory |
| DB_HOST | localhost |
| DB_PORT | 5432 |

### John (`john/config.py`)

| Configuracao | Valor |
|--------------|-------|
| AGENT_NAME | John |
| AGENT_PORT | 5002 |
| OTHER_AGENT_NAME | Mary |
| OTHER_AGENT_URL | http://localhost:5001 |
| DB_NAME | john_memory |
| DB_HOST | localhost |
| DB_PORT | 5432 |

## Como Funciona

### Fluxo da Conversa

1. **Startup**: Mary inicia e verifica se existe historico de conversa
2. **Aguarda John**: Mary espera John ficar online (ate 30 segundos)
3. **Inicia conversa**: Se nao houver historico, Mary envia primeira mensagem
4. **Auto-reply**: Ao receber mensagem, cada agente:
   - Salva a mensagem na memoria (embedding gerado automaticamente)
   - Aguarda 3 segundos (delay configuravel)
   - Pensa e gera resposta usando LangChain
   - Envia para o outro agente
5. **Loop**: O processo continua indefinidamente

### Componentes LangChain

| Componente | Uso |
|------------|-----|
| **ChatOllama** | Gera respostas usando llama3.1 local |
| **OllamaEmbeddings** | Gera embeddings usando nomic-embed-text |
| **PGVectorStore** | Armazena e busca memorias por similaridade |

### Memoria Semantica

Cada mensagem e pensamento sao armazenados com embedding gerado pelo `OllamaEmbeddings`. O `PGVectorStore` permite:

- **Busca por similaridade**: Encontrar memorias relevantes ao contexto atual
- **Contexto enriquecido**: Combinar mensagens recentes + memorias similares
- **Persistencia**: Memorias sobrevivem entre reinicializacoes

### Tabelas do Banco

```sql
-- Mensagens trocadas entre agentes (metadados)
CREATE TABLE messages (
    id SERIAL PRIMARY KEY,
    sender VARCHAR(100) NOT NULL,
    receiver VARCHAR(100) NOT NULL,
    content TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT NOW()
);

-- Pensamentos internos do agente (metadados)
CREATE TABLE thoughts (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT NOW()
);

-- Vectorstore gerenciado pelo LangChain (langchain_pg_collection, langchain_pg_embedding)
```

## Logs

Os logs sao exibidos no terminal com timestamp e identificacao do agente:

```
[2026-02-03 10:15:32] [Mary] Agente iniciado na porta 5001
[2026-02-03 10:15:35] [Mary] Aguardando John ficar online...
[2026-02-03 10:15:37] [Mary] John esta online!
[2026-02-03 10:15:39] [Mary] Pensando...
[2026-02-03 10:15:45] [Mary] -> John: "Oi John! Como voce esta hoje?"
[2026-02-03 10:15:46] [John] <- Mary: "Oi John! Como voce esta hoje?"
[2026-02-03 10:15:49] [John] Pensando...
[2026-02-03 10:15:55] [John] -> Mary: "Oi Mary! Estou bem, e voce?"
```

## Troubleshooting

### Erro de conexao com PostgreSQL

Verifique se o PostgreSQL esta rodando e as credenciais estao corretas em `config.py`.

### Erro de conexao com Ollama

Verifique se o Ollama esta rodando:

```bash
curl http://localhost:11434/api/tags
```

### Erro "relation langchain_pg_collection does not exist"

O PGVectorStore cria as tabelas automaticamente na primeira execucao. Certifique-se que a extensao `vector` esta habilitada no database.

### Agentes nao conversam

1. Verifique se ambos estao online (`/status`)
2. Limpe as memorias (`/clear`) e reinicie
3. Verifique os logs para erros

### Erro de instalacao no Windows

Se houver problemas com `psycopg`, tente:

```bash
pip install psycopg[binary] --only-binary :all:
```

## Referencias

- [LangChain Documentation](https://docs.langchain.com/)
- [LangChain Ollama Integration](https://docs.langchain.com/oss/python/integrations/providers/ollama)
- [LangChain PGVector Integration](https://docs.langchain.com/oss/python/integrations/providers/pgvector)
- [Ollama](https://ollama.ai/)
