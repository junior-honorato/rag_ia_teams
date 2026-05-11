import os
import json
import time
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Request, Response, HTTPException, Header, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai
from google.genai import types

# SlowAPI for Rate Limiting
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Core RAG imports (from local files)
from extract_embeddings import get_embedding
from chroma_client import ChromaManager
from governance import redact_text

load_dotenv()

# --- CONFIGURAÇÃO DE SEGURANÇA E AMBIENTE ---
POWER_AUTOMATE_SECRET_KEY = os.environ.get("POWER_AUTOMATE_SECRET_KEY")

if not os.environ.get("GEMINI_API_KEY"):
    raise Exception("ERRO: Preencha GEMINI_API_KEY no arquivo .env")

if not POWER_AUTOMATE_SECRET_KEY:
    print("AVISO: POWER_AUTOMATE_SECRET_KEY não definida no .env. A API pode estar vulnerável.")

# --- INICIALIZAÇÃO RAG ---
# Inicializa o cliente Gemini com a chave do .env
genai_client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
db = ChromaManager()
GOVERNANCE_MAX_LEVEL = int(os.environ.get("GOVERNANCE_MAX_LEVEL", 4))
ECONOMY_MODE = os.environ.get("ECONOMY_MODE", "false").lower() == "true"
RERANK_THRESHOLD = float(os.environ.get("RERANK_THRESHOLD", 0.85))

# --- MODELOS PYDANTIC ---
class MessageRequest(BaseModel):
    user_email: str
    message: str

class MessageResponse(BaseModel):
    resposta_texto: str
    fontes_consultadas: List[str]

# --- RATE LIMITING ---
def get_user_email_key(request: Request):
    """Retorna o email do usuário para o Rate Limiter, ou o IP como fallback."""
    return getattr(request.state, "user_email", get_remote_address(request))

limiter = Limiter(key_func=get_user_email_key)
app = FastAPI(title="RAG Power Automate Service")
app.state.limiter = limiter

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "LIMITE_DE_REQUISICOES", "message": "Você atingiu o limite de mensagens permitidas. Aguarde um instante."}
    )

# --- SEGURANÇA (API KEY) ---
async def verify_api_key(x_api_key: Optional[str] = Header(None)):
    """Valida a chave de API no header X-API-KEY."""
    if not POWER_AUTOMATE_SECRET_KEY:
        return
    if x_api_key != POWER_AUTOMATE_SECRET_KEY:
        raise HTTPException(status_code=401, detail="Não autorizado: X-API-KEY inválida ou ausente.")

# --- LÓGICA DO MOTOR RAG ---

def _expand_query(query: str) -> str:
    """Expande a query do usuário para melhorar a busca semântica."""
    prompt = f"Reescreva para busca semântica corporativa: {query}"
    try:
        res = genai_client.models.generate_content(
            model=os.environ.get("GEMINI_MODEL_NAME", "gemini-2.0-flash-exp"),
            contents=prompt
        )
        return res.text.strip() or query
    except: return query

def _rerank_results(query: str, results: List[Dict], top_n: int) -> List[Dict]:
    """Utiliza o Gemini para re-ranquear os resultados mais relevantes."""
    snippets = ""
    for idx, r in enumerate(results):
        snippets += f"\n[{idx}] {r['metadata'].get('conteudo', '')[:200]}"
    
    prompt = f"Pergunta: {query}\nTrechos: {snippets}\nRetorne os índices JSON dos {top_n} melhores."
    try:
        res = genai_client.models.generate_content(
            model=os.environ.get("GEMINI_MODEL_NAME", "gemini-2.0-flash-exp"),
            contents=prompt
        )
        raw = res.text.strip().replace("```json", "").replace("```", "").strip()
        indices = json.loads(raw)
        return [results[i] for i in indices if 0 <= i < len(results)]
    except: return results[:top_n]

async def process_rag_flow(user_query: str) -> Dict[str, Any]:
    """Fluxo principal do motor RAG: Cache -> Expansão -> Busca -> Geração."""
    # PASSO 1: Cache Semântico
    query_vector = get_embedding(genai_client, text=user_query)
    cached_answer = db.check_cache(query_vector, threshold=0.04)
    
    if cached_answer:
        return {
            "resposta_texto": f"{cached_answer}\n\n*(Resposta recuperada do cache)*",
            "fontes_consultadas": ["Cache Semântico"]
        }

    # PASSO 2: Query Expansion
    search_query = user_query
    if not ECONOMY_MODE:
        search_query = _expand_query(user_query)
        query_vector = get_embedding(genai_client, text=search_query)

    # PASSO 3: Busca e Re-ranking
    resultados = db.search_similar(query_vector, top_k=15)
    matches_raw = resultados.get("matches", [])
    
    top_score = matches_raw[0].get("score", 0) if matches_raw else 0
    if not ECONOMY_MODE and top_score < RERANK_THRESHOLD:
        matches = _rerank_results(user_query, matches_raw, top_n=5)
    else:
        matches = matches_raw[:5]

    # PASSO 4: Geração de Resposta
    context_description = ""
    seen_parents = set()
    sources = []

    for m in matches:
        meta = m.get("metadata", {})
        source_name = meta.get('original_file', 'Documento')
        if source_name not in sources:
            sources.append(source_name)

        if meta.get("tipo") == "child_chunk" and meta.get("parent_id") not in seen_parents:
            seen_parents.add(meta.get("parent_id"))
            parent_text = redact_text(meta.get('parent_content', '...'), max_level=GOVERNANCE_MAX_LEVEL)
            context_description += f"\n\n[Fonte: {source_name}]:\n{parent_text}"
        elif meta.get("tipo") == "chunk" and "conteudo" in meta:
            conteudo_redacted = redact_text(meta['conteudo'], max_level=GOVERNANCE_MAX_LEVEL)
            context_description += f"\n\n[Fonte: {source_name}]:\n{conteudo_redacted}"

    system_prompt = f"""
Você é o assistente corporativo "Seguradora".
Responda APENAS com base nos documentos fornecidos abaixo.
Se a informação não estiver nos documentos, diga que não sabe.

FONTES:
{context_description}
"""
    user_query_redacted = redact_text(user_query, max_level=GOVERNANCE_MAX_LEVEL)
    
    response = genai_client.models.generate_content(
        model=os.environ.get("GEMINI_MODEL_NAME", "gemini-2.0-flash-exp"),
        contents=[{"role": "user", "parts": [{"text": user_query_redacted}]}],
        config=types.GenerateContentConfig(system_instruction=system_prompt)
    )

    final_text = response.text
    
    # PASSO 5: Salvar em Cache
    db.save_to_cache(query_vector, final_text, user_query)

    return {
        "resposta_texto": final_text,
        "fontes_consultadas": sources
    }

# --- ENDPOINTS ---

@app.post("/api/power_automate/message", response_model=MessageResponse, dependencies=[Depends(verify_api_key)])
@limiter.limit("20/minute")
async def power_automate_message(request: Request, payload: MessageRequest):
    """Endpoint principal para integração com Power Automate."""
    # Injetamos o email no state para que o key_func do Limiter possa ler
    request.state.user_email = payload.user_email
    
    try:
        rag_result = await process_rag_flow(payload.message)
        
        # Formatação final para Teams (Markdown)
        fontes_str = ", ".join(rag_result["fontes_consultadas"])
        final_response = f"{rag_result['resposta_texto']}\n\n---\n**Fontes consultadas:** {fontes_str}"
        
        return MessageResponse(
            resposta_texto=final_response,
            fontes_consultadas=rag_result["fontes_consultadas"]
        )
    except Exception as e:
        print(f"[Erro API] {str(e)}")
        raise HTTPException(status_code=500, detail="Erro interno ao processar sua solicitação.")

@app.get("/")
async def root():
    return {
        "message": "Servidor RAG Teams (Power Automate) ativo!",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "api": "/api/power_automate/message (POST)"
        }
    }

@app.get("/health")
async def health():
    return {"status": "ok", "service": "RAG Power Automate Integration"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
