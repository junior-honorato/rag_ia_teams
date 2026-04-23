# Motor RAG Corporativo - Integração Microsoft Teams via Power Automate

Este projeto implementa um motor de **Retrieval-Augmented Generation (RAG)** de alto desempenho, utilizando **Google Gemini** e **ChromaDB**, projetado especificamente para integração com o Microsoft Teams através do Power Automate.

## 🚀 Funcionalidades Principais

- **Motor RAG Multimodal**: Processamento de textos e documentos com busca semântica avançada.
- **Integração Simplificada**: Interface via API REST (FastAPI) otimizada para chamadas HTTP do Power Automate.
- **Segurança Corporativa**: 
  - Validação de requisições via `X-API-KEY`.
  - Governança de dados com filtragem de PII (Redação de dados sensíveis).
  - Isolamento de logs por usuário.
- **Performance**:
  - **Cache Semântico**: Respostas instantâneas para perguntas recorrentes, economizando tokens do Gemini.
  - **Query Expansion**: Melhora a precisão da busca reescrevendo perguntas ambíguas.
  - **Re-ranking**: Refinamento dos resultados mais relevantes usando LLM.
- **Rate Limiting**: Proteção contra abusos baseada no e-mail do usuário do Teams.

## 🛠️ Stack Tecnológica

- **Backend**: FastAPI (Python)
- **IA/LLM**: Google Gemini (via `google-genai`)
- **Banco Vetorial**: ChromaDB (Local Persistente)
- **Embeddings**: Gemini Embedding Model (`text-embedding-004`)
- **Rate Limit**: SlowAPI

## 📋 Pré-requisitos

- Python 3.10+
- Google Gemini API Key
- Power Automate (para a camada de interface no Teams)
- Ngrok (ou similar para exposição do servidor local)

## 🔧 Configuração

1. Clone o repositório:
   ```bash
   git clone https://github.com/junior-honorato/rag_ia_teams.git
   cd rag_ia_teams
   ```

2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure o arquivo `.env`:
   ```env
   # Segurança
   POWER_AUTOMATE_SECRET_KEY=sua_chave_secreta

   # Google Gemini
   GEMINI_API_KEY=sua_chave_aqui
   GEMINI_MODEL_NAME=gemini-2.0-flash-exp

   # RAG Config
   GOVERNANCE_MAX_LEVEL=4
   ECONOMY_MODE=false
   ```

## 📖 Como Usar

### Iniciando o Servidor
```bash
python server.py
```

### Integração com Power Automate
O servidor expõe o endpoint `POST /api/power_automate/message`.

**Exemplo de Payload:**
```json
{
  "user_email": "usuario@empresa.com",
  "message": "Qual o procedimento para reembolso?"
}
```

**Exemplo de Resposta:**
```json
{
  "resposta_texto": "O procedimento para reembolso consiste em...",
  "fontes_consultadas": ["Manual_RH.pdf", "Politica_Viagens.docx"]
}
```

## 📄 Documentação Adicional

Para um guia passo a passo sobre como vincular ao Teams, consulte o [TUTORIAL_EXECUCAO.md](TUTORIAL_EXECUCAO.md).

## ⚖️ Licença

Este projeto é para uso interno corporativo.
