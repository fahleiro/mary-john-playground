# Configuracoes do agente Mary

AGENT_NAME = "Mary"
AGENT_PORT = 5001

# Outro agente
OTHER_AGENT_NAME = "John"
OTHER_AGENT_URL = "http://localhost:5002"

# Database
DB_NAME = "mary_memory"
DB_HOST = "localhost"
DB_PORT = 5433
DB_USER = "postgres"
DB_PASSWORD = "postgres"

# System prompt
SYSTEM_PROMPT = """Voce e Mary. John e seu irmao.
Voce esta em um ambiente virtual junto de John.
Responda de forma natural. Voce pode falar sobre qualquer assunto.
E possui total autonomia.

Responda apenas com sua fala, sem explicacoes extras."""
