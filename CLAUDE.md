# CLAUDE.md — rag_ia_teams

Motor RAG (FastAPI + Gemini + ChromaDB) exposto para o Microsoft Teams via Power Automate (ação HTTP com header `X-API-KEY`).

## Stack

- Python 3.10 (Dockerfile multi-stage `python:3.10-slim`), FastAPI, uvicorn, ChromaDB, google-genai, slowapi, LangChain, pypdf.
- `server.py`: `POST /api/power_automate/message`, `GET /`, `GET /health`. `governance.py`: redação de PII. `chroma_client.py`, `extract_embeddings.py`.
- Guia de integração: `TUTORIAL_EXECUCAO.md` (exposição local via ngrok).

## Como rodar localmente (macOS)

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # preencher os valores
python server.py       # porta $PORT (padrão 8000)
```

## Variáveis de ambiente (`.env.example`)

`POWER_AUTOMATE_SECRET_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL_NAME`, `CHROMA_DB_PATH`, `GOVERNANCE_MAX_LEVEL`, `ECONOMY_MODE`, `RERANK_THRESHOLD`, `PORT`; o código também lê `GEMINI_EMBEDDING_MODEL_NAME`.

## Armadilhas

- Não há script de ingestão: a base vetorial vem do projeto `rag_ia` (apontar `CHROMA_DB_PATH` para o `chroma_db/` dele; padrão `./chroma_db`).
- Os repositórios `rag_ia_teams` e `teams_and_rag` têm conteúdo idêntico (mesmo histórico); mudanças em um provavelmente devem ser replicadas no outro.

## Fluxo de trabalho

- Autonomia para commitar e dar push na main (projeto pessoal).
- Responder sempre em português do Brasil.
