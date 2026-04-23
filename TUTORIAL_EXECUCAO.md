# Tutorial: Integração RAG via Power Automate (Teams)

Este guia foca nos passos necessários para conectar o motor RAG ao Microsoft Teams utilizando o Power Automate como camada de comunicação, substituindo o Bot Framework direto.

## 1. Configuração de Segurança (.env)

Agora que não usamos mais o App ID da Microsoft, a segurança é feita via uma chave secreta compartilhada entre seu servidor e o Power Automate.

1. No seu arquivo `.env`, adicione ou atualize a chave:
   ```env
   POWER_AUTOMATE_SECRET_KEY=sua_chave_secreta_aqui
   ```
2. Escolha uma string complexa para garantir a segurança da API.

## 2. Execução do Servidor

1. Certifique-se de que as dependências estão atualizadas (sem o Bot Framework):
   ```bash
   pip install -r requirements.txt
   ```
2. Inicie o servidor:
   ```bash
   python server.py
   ```
   *(Ou `py server.py` dependendo da sua instalação)*

## 3. Configuração no Power Automate

Para conectar ao Teams, você deve criar um fluxo no Power Automate que:
1. **Gatilho**: Recebe uma mensagem no Teams (ou comando).
2. **Ação HTTP**: Faz uma requisição POST para o seu servidor.

### Detalhes da Requisição (Ação HTTP):

- **Método**: `POST`
- **URI**: `https://seu-endereco-ngrok.app/api/power_automate/message`
- **Headers**:
  - `Content-Type`: `application/json`
  - `X-API-KEY`: `[Valor definido no seu .env]`
- **Corpo (JSON)**:
  ```json
  {
    "user_email": "email.do.usuario@empresa.com",
    "message": "Qual a cobertura do plano de saúde?"
  }
  ```

### Formato do Retorno:

O servidor responderá com um JSON estrito que você pode usar para responder de volta no Teams:
```json
{
  "resposta_texto": "A cobertura inclui...",
  "fontes_consultadas": ["Documento_A.pdf", "FAQ_Seguros.docx"]
}
```

---

## 4. O que mudou?
- ✅ **Simplificação**: Não é mais necessário configurar Bot ID ou Segredos no portal da Microsoft.
- ✅ **Segurança**: Validação via `X-API-KEY` e Rate Limit baseado no email do usuário.
- ✅ **Markdown**: As respostas já saem formatadas com negritos e quebras de linha compatíveis com o Teams.
