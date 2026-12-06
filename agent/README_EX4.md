# Agente de Atendimento ao Cliente (OpenAI Agents SDK)

Implementa o item "Construa o agente com OpenAI Agents SDK" do TP4:

- `Agent` com system prompt de atendimento ao cliente.
- `@function_tool` (`classify_ticket_intent`) que chama `POST /classify` da API
  FastAPI do projeto (autenticando antes em `POST /auth/token` para obter o JWT).
- `Runner.run` executando o ciclo do agente, em 3 turnos encadeados com
  `result.to_input_list()`.

## Como rodar

1. Suba a API do projeto (na pasta `fastapi/`):
   ```bash
   python sqlite_database.py
   python sqlite_populate.py
   uvicorn main:app --port 8000 --reload
   ```
2. Instale as dependências do agente:
   ```bash
   pip install openai-agents httpx
   ```
3. Configure sua chave da OpenAI (necessária para o raciocínio do agente):
   ```bash
   export OPENAI_API_KEY="sua-chave-aqui"
   ```
4. Rode a demonstração:
   ```bash
   python customer_support_agent.py
   ```

Variáveis opcionais (`CLASSIFY_API_BASE_URL`, `CLASSIFY_API_USERNAME`,
`CLASSIFY_API_PASSWORD`) permitem apontar para outra URL/credenciais da API
(padrão: `http://127.0.0.1:8000`, usuário `admin`/`admin`, já cadastrado em
`fastapi/sqlite_populate.py`).

## O que foi validado neste ambiente

Este ambiente de execução não tem saída de rede para `api.openai.com`
(só para PyPI e alguns registries), então não foi possível rodar o loop
completo do agente (que depende do modelo da OpenAI) aqui. O que **foi**
testado e confirmado funcionando, de ponta a ponta, antes de entregar o
código:

- A API FastAPI do repositório foi instalada e executada localmente
  (`uvicorn main:app`).
- O fluxo de autenticação (`POST /auth/token` com `admin`/`admin`) e a
  chamada a `POST /classify` com o token JWT retornado, usando exatamente a
  lógica implementada em `classify_ticket_intent` — ou seja, a parte de
  integração HTTP da tool foi exercitada de verdade, com estas respostas:

  | Texto enviado | Intenção prevista | Probabilidade |
  |---|---|---|
  | "I want a refund for my broken laptop" | technical issue | 0.2283 |
  | "How do I track my order shipment?" | refund request | 0.3026 |
  | "I would like to cancel my subscription please" | product inquiry | 0.2858 |

  (As probabilidades baixas são esperadas: o README do projeto já registra
  acurácia de 19,14% no modelo treinado no TP4.)
- O `openai-agents` SDK foi instalado e o módulo `customer_support_agent.py`
  foi importado com sucesso: o `Agent` e a `@function_tool` se constroem sem
  erro (`Agent name: Customer Support Agent`, `Tools: ['classify_ticket_intent']`).
- Ao chamar `Runner.run` com uma `OPENAI_API_KEY` de teste, o SDK percorreu
  corretamente toda a lógica interna até tentar abrir a conexão HTTPS para a
  API da OpenAI, falhando ali com `APIConnectionError` — ou seja, o único
  ponto que não pôde ser exercitado foi a chamada de rede para a OpenAI em si,
  bloqueada pela política de rede deste ambiente, não por um erro no código.

