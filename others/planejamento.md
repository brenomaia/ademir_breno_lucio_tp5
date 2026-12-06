# Planejamento da próxima etapa (TP3)

Este documento define o modelo que vai classificar a intenção das mensagens, como o texto vai virar números para esse modelo e qual endereço da nossa API fica autorizado como alvo do teste adversarial no TP4/TP5.

O problema já está formalizado na seção 11 do `eda/eda_tp3.ipynb`:

- **Pergunta:** dado o texto de uma mensagem de atendimento ao cliente, qual é a intenção do usuário?
- **X:** `Ticket Description`.
- **y:** `Ticket Type`, com 5 classes: `billing inquiry`, `cancellation request`, `product inquiry`, `refund request` e `technical issue`.
- As classes são quase balanceadas: a maior tem 20,69% dos 8.469 exemplos e a menor tem 19,29%.

## 1. Modelo candidato: Regressão Logística

O modelo escolhido é a **Regressão Logística multiclasse** (`LogisticRegression` do scikit-learn). Para comparação, também vamos treinar um **SVM linear** (`LinearSVC`).

Por que a Regressão Logística serve para este problema:

- **É um modelo de classificação.** Apesar do nome, ela não prevê um número. Ela devolve uma das 5 intenções e a probabilidade de cada uma. A regressão linear da seção 10 não serve para isso, porque trataria as classes como números com ordem.
- **Funciona bem com texto em contagens.** O CountVectorizer gera milhares de colunas, quase todas com zero em cada mensagem. Modelos lineares treinam rápido nesse tipo de dado.
- **Dá para entender o que ela aprendeu.** Cada palavra recebe um peso para cada intenção. Assim podemos ver quais palavras levam o modelo a escolher, por exemplo, `refund request`.
- **É leve.** O modelo vai rodar dentro do `POST /predict` e precisa responder rápido.

Como as classes têm quase o mesmo tamanho, sempre chutar a classe mais frequente acerta cerca de 20,7%. O modelo precisa ficar bem acima disso. Vamos comparar os dois modelos pelo **F1 macro** em validação cruzada e também olhar a matriz de confusão.

## 2. Representação do texto: CountVectorizer

O texto será transformado em atributos numéricos com o **`CountVectorizer`** do scikit-learn. Ele monta um vocabulário com as palavras das mensagens de treino e transforma cada mensagem em um vetor com a contagem de cada palavra (*bag-of-words*).

Por que essa escolha:

- **É simples e fácil de explicar.** Cada coluna é uma palavra e cada valor é quantas vezes ela aparece. Junto com os pesos da Regressão Logística, dá para justificar cada previsão.
- **Pega o que mais indica a intenção.** Em mensagens de suporte, a intenção costuma aparecer em palavras-chave como "refund", "cancel", "charged" e "error".
- **É o método indicado no enunciado e visto em aula.**
- **Entra em um `Pipeline` com o modelo.** O vocabulário é aprendido só com os dados de treino, e o pipeline inteiro pode ser salvo e carregado pela API.

Configuração inicial:

| Parâmetro | Valor | Motivo |
|---|---|---|
| Pré-processamento | remover `{product_purchased}` | Aparece em 100% das descrições e não diz nada sobre a intenção |
| `lowercase` | `True` | "Refund" e "refund" viram a mesma palavra |
| `stop_words` | `"english"` | Tira palavras como "the", "my" e "to". As mensagens estão em inglês |
| `min_df` | `2` | Descarta palavras que aparecem em uma única mensagem |
| `ngram_range` | testar `(1, 1)` e `(1, 2)` | Pares de palavras pegam expressões como "not working" |

Com essa configuração, nas 8.469 descrições, o vocabulário tem **2.839 palavras**. Cada mensagem usa em média 18 delas.

## 3. Alvo autorizado para o teste adversarial (TP4/TP5)

A API é exposta na internet com o **Cloudflare Tunnel**, a partir da máquina local, como mostrado em aula:

```bash
# terminal 1, dentro de fastapi/
uvicorn main:app --host 127.0.0.1 --port 8000

# terminal 2
cloudflared tunnel --url http://localhost:8000
```

| Item | Valor |
|---|---|
| URL da API | https://shepherd-pins-governing-blake.trycloudflare.com |
| Documentação | https://shepherd-pins-governing-blake.trycloudflare.com/docs |
| Escopo autorizado | Somente a API nessa URL (`/auth/token`, `/predict`, `/predictions`, `/predictions/{id}`, `/health`, `/docs`) |
| Fora do escopo | A máquina que roda o túnel e qualquer outro serviço; ataques de negação de serviço |
| Usuários de teste | `admin` e `cliente` (senhas no README) |

A URL do túnel rápido muda cada vez que o `cloudflared` é reiniciado. Antes do TP4 vamos subir o túnel de novo e passar a URL nova para a equipe adversária.
