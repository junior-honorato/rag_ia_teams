# --- ESTÁGIO DE CONSTRUÇÃO ---
FROM python:3.10-slim as builder

WORKDIR /app

# Instalar dependências do sistema necessárias para compilação (se houver)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# --- ESTÁGIO FINAL ---
FROM python:3.10-slim

# Criar utilizador não-root para segurança corporativa
RUN groupadd -r appgroup && useradd -r -g appgroup appuser

WORKDIR /app

# Copiar apenas os pacotes instalados e o código
COPY --from=builder /root/.local /home/appuser/.local
COPY . .

# Ajustar permissões para o diretório de dados (ChromaDB e Logs)
RUN mkdir -p chroma_db repositorio && \
    chown -R appuser:appgroup /app

# Configurar variáveis de ambiente para o Python encontrar os pacotes
ENV PATH=/home/appuser/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1

USER appuser

EXPOSE 8000

CMD ["python", "server.py"]
