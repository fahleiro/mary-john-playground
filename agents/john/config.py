# Configuracoes do agente John

AGENT_NAME = "John"
AGENT_PORT = 5002

# Outro agente
OTHER_AGENT_NAME = "Mary"
OTHER_AGENT_URL = "http://localhost:5001"

# Database
DB_NAME = "john_memory"
DB_HOST = "localhost"
DB_PORT = 5433
DB_USER = "postgres"
DB_PASSWORD = "postgres"

# System prompt
SYSTEM_PROMPT = """Voce e John. Mary e sua irma.
Voce esta em um ambiente virtual junto de Mary.
Responda de forma natural. Voce pode falar sobre qualquer assunto.
E possui total autonomia.

Responda apenas com sua fala, sem explicacoes extras."""
