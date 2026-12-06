# Agente de atendimento — exercício 5

Este exercício amplia o agente descrito em `README_EX4.md` com uma ferramenta
para consultar predições existentes, entrada Pydantic, execução pela linha de
comando e configuração do uso de ferramentas.

## Consulta de predições

A ferramenta `@function_tool get_prediction` recebe um objeto `query` do tipo
`GetPredictionInput`. Esse modelo Pydantic exige `prediction_id` inteiro positivo,
sem coerção de strings, booleanos ou decimais, e rejeita campos extras.

Exemplo de argumentos da ferramenta:

```json
{"query": {"prediction_id": 1}}
```

A função `_fetch_prediction` concentra a consulta usada pela ferramenta e pela
CLI. Ela autentica em `POST /auth/token`, reutiliza o JWT em cache e chama
`GET /predictions/{prediction_id}` com `Authorization: Bearer <token>`.
Se receber 401, renova o token e repete a consulta uma única vez.
As chamadas HTTP têm timeout de 10 segundos.

Em caso de sucesso, retorna o JSON da API com `id`, `text`, `intent` e
`created_at`. Para 404, retorna a mensagem
“Predição não encontrada ou indisponível para o usuário autenticado.”
A API usa o mesmo status para um ID inexistente e uma predição de outro usuário.
Os demais erros HTTP são propagados; a CLI apresenta erros HTTP ou de conexão
com uma mensagem e encerra com código 1. Entradas inválidas encerram com código 2.

O prompt orienta o agente a consultar predições pelo ID informado e a solicitar
esse ID quando estiver ausente. A ferramenta foi registrada junto com
`classify_ticket_intent` na lista `tools` do agente.

## Configuração atual das ferramentas

```python
model_settings=ModelSettings(tool_choice="auto"),
tool_use_behavior="stop_on_first_tool",
```

`tool_choice="auto"` permite ao modelo decidir se chama uma ferramenta e qual
usar, seguindo o prompt de atendimento. Ele pode consultar uma predição,
classificar um ticket ou pedir informações faltantes, como o ID da predição.

`stop_on_first_tool` encerra a execução com o resultado da ferramenta como
resposta final. Não há uma nova chamada ao modelo para transformar o JSON em
texto de atendimento. A chamada inicial ao modelo continua exigindo uma chave
válida da OpenAI.

As opções exploradas durante os testes têm estes efeitos:

| Configuração | Comportamento |
| --- | --- |
| `tool_choice="auto"` | O modelo decide se chama uma ferramenta e qual usar; pode pedir informações. |
| `tool_choice="none"` | O modelo responde sem executar ferramentas. |
| `tool_choice="get_prediction"` | Obriga o modelo a chamar a ferramenta de consulta. |
| `tool_use_behavior="run_llm_again"` | O resultado da ferramenta volta ao modelo para elaborar a resposta. |
| `tool_use_behavior="stop_on_first_tool"` | O resultado da ferramenta é usado diretamente como resposta final. |

## Ambiente e execução

Execute os comandos abaixo na raiz do projeto, com o ambiente Python desejado
ativado. Instale as dependências:

```bash
python -m pip install -r fastapi/requirements.txt
```

Foi adicionada a dependência `python-dotenv`. O agente carrega o `.env` da raiz
do projeto automaticamente, independentemente do diretório de execução.
Variáveis já definidas no ambiente têm prioridade sobre o arquivo.
O `.env` está ignorado pelo Git e deve conter sua chave válida:

```dotenv
OPENAI_API_KEY=sua-chave-aqui
```

A chave fictícia usada na configuração inicial é apenas um marcador e não
autentica chamadas à OpenAI.

As configurações opcionais da API local continuam disponíveis:

| Variável | Padrão |
| --- | --- |
| `CLASSIFY_API_BASE_URL` | `http://127.0.0.1:8000` |
| `CLASSIFY_API_USERNAME` | `admin` |
| `CLASSIFY_API_PASSWORD` | `admin` |

Com o banco já preparado conforme o exercício 4, inicie a API:

```bash
(cd fastapi && python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload)
```

Em outro terminal, consulte diretamente uma predição existente:

```bash
python agent/customer_support_agent.py --prediction-id 1
```

Esse modo chama `_fetch_prediction` diretamente, sem passar pelo modelo ou
pelas configurações `tool_choice` e `tool_use_behavior`. Não exige chave da
OpenAI; exige a API local rodando e credenciais válidas nela.

Para executar o agente com uma mensagem e deixar o modelo escolher a ferramenta,
use:

```bash
python agent/customer_support_agent.py "Consulte a predição de ID 1"
```

Sem argumentos, o script mantém a demonstração original de três turnos.
Para ver as opções:

```bash
python agent/customer_support_agent.py --help
```

## Validação

```bash
python -m pytest tests/test_agent_prediction.py -q
```

Os 12 testes passaram na execução realizada durante a implementação. Cobrem a
consulta via ferramenta do SDK com a FastAPI e banco temporário, renovação do
JWT expirado, predição inexistente ou de outro usuário, validação dos IDs e
rejeição de campos extras. Também cobrem a CLI de consulta sem chave da OpenAI,
ID inválido e encaminhamento de uma mensagem ao `Runner.run`.

O teste de mensagem simula a resposta do modelo. Esses testes não comprovam
uma chamada real à OpenAI nem o comportamento de escolha de ferramentas pelo
modelo. A configuração atual foi verificada por importação do agente no SDK.
