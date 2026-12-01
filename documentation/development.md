# Desenvolvimento local

## Pré-requisitos (verificados no ambiente de desenvolvimento atual)
Python 3.12 · JDK 21 · Maven 3.9 · Node LTS + npm · Git. Docker é opcional (necessário apenas para o Compose).

## 1. ai-core
```powershell
cd ai-core
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest                      # testes

# execução
copy config\models.example.json config\models.json        # edite com modelos REAIS disponíveis
$env:NEXUS_SERVICE_TOKEN = "<segredo com 16+ caracteres>"
$env:NEXUS_MODELS_CONFIG = "config\models.json"
.\.venv\Scripts\python.exe -m uvicorn nexus_ai.main:app_factory --factory --port 8000
```
Sem `NEXUS_MODELS_CONFIG` (ou sem provedores habilitados) o serviço sobe, mas `/v1/chat` responde 503 `no_provider_available` — comportamento intencional (não há respostas simuladas).

## 2. backend
Requer PostgreSQL 16 (`NEXUS_DB_*`) ou o Compose.
```powershell
cd backend
mvn test                                                    # testes (H2 em modo PostgreSQL)
$env:NEXUS_JWT_SECRET = "<32+ bytes>"
$env:NEXUS_SERVICE_TOKEN = "<mesmo do ai-core>"
$env:NEXUS_DB_PASSWORD = "<senha>"
$env:NEXUS_BOOTSTRAP_ADMIN_EMAIL = "admin@exemplo.com"
$env:NEXUS_BOOTSTRAP_ADMIN_PASSWORD = "<12+ caracteres>"
mvn spring-boot:run
```
OpenAPI: defina `NEXUS_SWAGGER_ENABLED=true` e abra `/swagger-ui.html`.

## 3. frontend
```powershell
cd frontend
npm install
npm test
npm start       # http://localhost:4200  (proxy /api -> http://localhost:8080)
```

## 4. Docker Compose
```powershell
copy .env.example .env                            # preencher (raiz do repositório)
# gerar models.json para o gateway apontando para o Ollama do compose:
cd ai-core; .\.venv\Scripts\python -m nexus_ai.ollama.cli gen-config --gateway-url http://ollama:11434 --output ..\docker\models.json; cd ..
docker compose --env-file .env -f docker/docker-compose.yml up --build
# GPU NVIDIA (opcional): adicionar -f docker/docker-compose.gpu.yml
```
Somente o frontend (porta 4200) é publicado; backend, ai-core e PostgreSQL ficam na rede interna.

## Variáveis de ambiente
| Variável | Módulo | Descrição |
|---|---|---|
| NEXUS_SERVICE_TOKEN | ai-core, backend | Segredo compartilhado (≥16) |
| NEXUS_MODELS_CONFIG | ai-core | Caminho do JSON de provedores/modelos |
| OPENAI_API_KEY, ANTHROPIC_API_KEY, … | ai-core | Referenciadas por `api_key_env` |
| NEXUS_JWT_SECRET | backend | ≥ 32 bytes; sem ele a aplicação não inicia |
| NEXUS_DB_URL/USER/PASSWORD | backend | PostgreSQL |
| NEXUS_BOOTSTRAP_ADMIN_EMAIL/PASSWORD | backend | Primeiro admin (somente se não há usuários) |
| NEXUS_CORS_ORIGINS | backend | Origens permitidas (separadas por vírgula) |
