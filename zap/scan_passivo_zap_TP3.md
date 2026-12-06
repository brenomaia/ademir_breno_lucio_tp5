# Auditoria final com OWASP ZAP (TP3)

## Como o scan foi feito

- Ferramenta: OWASP ZAP 2.17.0, imagem Docker `ghcr.io/zaproxy/zaproxy:stable`.
- Alvo: API rodando localmente na porta 8000.
- Plano usado: `zap/plano_zap.yaml`, com importação do `/openapi.json`, spider a partir do `/docs` e scan passivo.
- Comando:

```bash
docker run --rm -v "$(pwd)/zap:/zap/wrk:rw" ghcr.io/zaproxy/zaproxy:stable \
  zap.sh -cmd -autorun /zap/wrk/plano_zap.yaml
```

O plano aponta para `host.docker.internal:8000`, que é o endereço da máquina vista de dentro do container.

## Relatórios

| Arquivo | Quando |
|---|---|
| `relatorio_zap_tp3_antes.html` / `.json` | Antes das correções do TP3 |
| `relatorio_zap_tp3.html` / `.json` | **Relatório final**, depois das correções |
| `tp2/` | Relatório e análise entregues no TP2 |

## Resumo

| Severidade | Antes | Depois |
|---|---|---|
| High | 0 | 0 |
| Medium | 2 | **0** |
| Low | 1 | 0 |
| Informational | 2 | 2 |

Os dois findings Medium vinham da página `/docs`. O FastAPI monta o Swagger com arquivos do CDN `cdn.jsdelivr.net` e com um script inline, e por isso a rota ficava sem CSP.

---

## Finding 1: Content Security Policy (CSP) Header Not Set

- **Severidade:** Medium (confiança High).
- **URL:** `GET /docs`.
- **Risco:** a CSP diz ao navegador de onde ele pode carregar scripts. Sem ela, se alguém conseguir injetar um script na página (XSS), o navegador executa sem restrição.
- **Correção:** o `/docs` padrão foi desligado e trocado por uma rota própria em `fastapi/main.py` (função `swagger_ui`). Ela gera a mesma página do Swagger e envia uma CSP que permite só a própria API, o CDN do Swagger e o script inline do Swagger, identificado pelo hash SHA-256 dele:

```
default-src 'self'; script-src 'self' https://cdn.jsdelivr.net 'sha256-...';
style-src 'self' https://cdn.jsdelivr.net; img-src 'self' data: https://cdn.jsdelivr.net;
frame-ancestors 'none'; form-action 'self'; base-uri 'self'; object-src 'none'
```

  O middleware `security_headers` usa `setdefault`, então as outras rotas continuam com `default-src 'none'`.
- **Evidência:** o finding não aparece em `relatorio_zap_tp3.html`. A resposta do `/docs` agora tem o cabeçalho:

```bash
$ curl -s -D - -o /dev/null http://127.0.0.1:8000/docs | grep -i content-security
content-security-policy: default-src 'self'; script-src 'self' https://cdn.jsdelivr.net 'sha256-P28/j37f0MgfkZ2lTEH5bnnfZ8YlHZ4cHtK+EWL/Qhw='; ...
```

  A página abre normalmente no navegador, sem erro de CSP no console.
- **No código:** comentário `ZAP TP3 (Medium) "Content Security Policy (CSP) Header Not Set"` em `fastapi/main.py`.

## Finding 2: Sub Resource Integrity Attribute Missing

- **Severidade:** Medium (confiança High).
- **URL:** `GET /docs` (tags `<script>` e `<link>` que apontavam para `cdn.jsdelivr.net`).
- **Risco:** a página carregava JavaScript de um servidor de terceiros sem o atributo `integrity`. Se o CDN fosse comprometido ou o arquivo trocado, o navegador executaria o código alterado na origem da nossa API, com acesso ao token digitado no Authorize.
- **Correção:** a versão do Swagger UI foi fixada (`swagger-ui-dist@5.34.0`) e as tags do `swagger-ui-bundle.js` e do `swagger-ui.css` ganharam o atributo `integrity` com o hash SHA-384 de cada arquivo, junto com `crossorigin="anonymous"`. Se o arquivo do CDN for alterado, o hash não bate e o navegador não executa. O `/redoc`, que também usava CDN, foi desligado.
- **Evidência:** o finding não aparece em `relatorio_zap_tp3.html`. O Low "Cross-Domain JavaScript Source File Inclusion", que tinha a mesma causa, também sumiu. O HTML do `/docs` agora tem:

```html
<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.34.0/swagger-ui-bundle.js" integrity="sha384-9Td7MKiIr2S83E1kZyyVi8KdJw/S8CpAvu0llLyMeg0xq/hDGiZJfVn0fV4llCmK" crossorigin="anonymous"></script>
```

  A página abre normalmente no navegador, sem erro de SRI ou de CSP no console.
- **No código:** comentário `ZAP TP3 (Medium) "Sub Resource Integrity Attribute Missing"` em `fastapi/main.py`.

---

## Findings restantes (Informational)

- **Authentication Request Identified** e **Modern Web Application (Informational):** só informam que existe uma rota de login e que o `/docs` usa JavaScript. Não são vulnerabilidades.
