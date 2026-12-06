## 7. Findings de Segurança

Foi realizado um scan passivo utilizando o OWASP ZAP versão 2.17.0 sobre a API executada localmente em `http://127.0.0.1:8000`. O relatório incluiu os níveis de risco Alto, Médio, Baixo e Informativo. Foram identificados um finding de severidade **High** e três findings de severidade **Medium**, considerando as ocorrências agrupadas por tipo de alerta.

### 7.1. Finding: Credenciais de Autenticação Capturadas

**7.2. Severidade:**
High (Alto).

**7.3. Confiança:**
Medium (Médio).

**7.4. URL afetada:**
`POST http://127.0.0.1:8000/auth/token`

**7.5. O que foi detectado:**
O ZAP identificou o uso de um mecanismo de autenticação considerado inseguro na requisição de autenticação. A requisição utiliza HTTP e apresenta o mecanismo `Basic`, além do envio de usuário e senha no formulário de autenticação. O relatório classifica o alerta como relacionado a autenticação insegura e informa que um atacante capaz de observar o tráfego poderia obter as credenciais.
**7.6. Por que é um problema:**
A utilização de HTTP sem criptografia permite que informações de autenticação possam ser interceptadas por um atacante que consiga monitorar o tráfego de rede. O risco é especialmente relevante quando as credenciais são transmitidas sem uma camada de transporte segura.

**7.7. Correção realizada:**
A correção ainda não foi realizada no momento deste relatório. O ZAP recomenda utilizar HTTPS e um mecanismo de autenticação que não transmita as credenciais de forma não criptografada.

**7.8. Validação:**
O finding foi confirmado pelo scan passivo do ZAP, que identificou a requisição `POST /auth/token` e a resposta contendo o token de acesso. Uma nova validação deverá ser realizada após a implementação de HTTPS e a adequação do mecanismo de autenticação.

**7.9. Risco aceito, se não corrigido:**
Caso não seja corrigido, permanece o risco de exposição das credenciais durante o tráfego. Para ambiente de produção, o risco não deve ser aceito; a API deve utilizar HTTPS.

---

### 7.1. Finding: Content Security Policy (CSP) Header Not Set

**7.2. Severidade:**
Medium (Médio).

**7.3. Confiança:**
High (Alto).

**7.4. URL afetada:**
`GET http://127.0.0.1:8000/docs`

**7.5. O que foi detectado:**
O ZAP identificou que a página de documentação da API, disponibilizada em `/docs`, não retornou o cabeçalho HTTP `Content-Security-Policy`. Na resposta analisada estavam presentes outros cabeçalhos de segurança, como `Strict-Transport-Security`, `X-Frame-Options` e `X-Content-Type-Options`, porém o CSP não estava presente nessa resposta.
**7.6. Por que é um problema:**
O CSP adiciona uma camada de proteção contra determinados ataques, incluindo XSS e injeção de conteúdo, restringindo quais fontes de recursos podem ser carregadas pelo navegador. A ausência desse cabeçalho reduz uma camada adicional de proteção da aplicação.

**7.7. Correção realizada:**
A correção ainda não foi realizada no momento do scan. O ZAP recomenda configurar o servidor ou a aplicação para enviar o cabeçalho `Content-Security-Policy`.

**7.8. Validação:**
O finding foi confirmado pelo ZAP através da resposta HTTP `200 OK` de `/docs`, na qual o cabeçalho CSP não estava presente. Após a correção, deve ser realizada nova requisição para `/docs` e verificado o recebimento do cabeçalho.

**7.9. Risco aceito, se não corrigido:**
O risco consiste na ausência de uma camada adicional de proteção contra XSS e ataques de injeção de conteúdo. Em ambiente de produção, recomenda-se corrigir o problema.

---

### 7.1. Finding: Sub Resource Integrity Attribute Missing

**7.2. Severidade:**
Medium (Médio).

**7.3. Confiança:**
High (Alto).

**7.4. URL afetada:**
`GET http://127.0.0.1:8000/docs`

Recursos externos identificados:

* `https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css`
* `https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js`

O ZAP registrou duas ocorrências desse finding na página `/docs`.
**7.5. O que foi detectado:**
A página de documentação carrega recursos JavaScript/CSS hospedados externamente sem utilizar o atributo `integrity`. O relatório identifica especificamente a ausência de SRI nos recursos externos utilizados pelo Swagger UI.

**7.6. Por que é um problema:**
O mecanismo de Subresource Integrity permite ao navegador verificar se um recurso externo corresponde ao conteúdo esperado. Sem essa validação, uma alteração maliciosa no recurso hospedado externamente poderia ser carregada pela aplicação.

**7.7. Correção realizada:**
A correção ainda não foi realizada no momento do scan. O ZAP recomenda fornecer um atributo `integrity` válido para os recursos externos.

**7.8. Validação:**
O finding foi confirmado pela presença dos recursos externos na página `/docs`, incluindo o CSS e o JavaScript do Swagger UI, sem atributo `integrity`.

**7.9. Risco aceito, se não corrigido:**
O risco está relacionado à possibilidade de comprometimento de recursos externos utilizados pela documentação. Como mitigação, recomenda-se utilizar SRI ou hospedar os recursos localmente.

---

### 7.1. Finding: Configuração Incorreta Entre Domínios

**7.2. Severidade:**
Medium (Médio).

**7.3. Confiança:**
Medium (Médio).

**7.4. URL afetada:**
`GET https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css`

**7.5. O que foi detectado:**
O ZAP identificou uma configuração de CORS permissiva no domínio externo utilizado pelo Swagger UI. A resposta analisada apresentou `access-control-allow-origin: *` e `access-control-expose-headers: *`.
**7.6. Por que é um problema:**
Uma política CORS permissiva pode permitir que aplicações de outros domínios realizem determinadas requisições e leiam respostas. O próprio relatório ressalta que o risco é reduzido quando a API exige autenticação, mas a configuração pode permitir acesso a dados disponibilizados sem autenticação.

**7.7. Correção realizada:**
Esse finding está associado ao domínio externo `cdn.jsdelivr.net`, utilizado para carregar recursos do Swagger UI, e não diretamente à configuração CORS da API local. A correção deve ser feita preferencialmente evitando a dependência externa ou utilizando recursos hospedados localmente.

**7.8. Validação:**
O ZAP confirmou a configuração através da resposta HTTP do recurso hospedado no CDN, que retornou `access-control-allow-origin: *`.

**7.9. Risco aceito, se não corrigido:**
O risco é considerado limitado neste cenário porque o finding está relacionado a um recurso público do CDN utilizado pelo Swagger UI e não a dados autenticados da API. Ainda assim, recomenda-se reduzir a dependência de recursos externos quando possível.

---

### Conclusão

O scan passivo do OWASP ZAP identificou **1 finding High e 3 findings Medium**, além de alertas de menor severidade e informativos. Os principais pontos encontrados estão relacionados ao mecanismo de autenticação, à ausência de CSP na documentação, à ausência de Subresource Integrity nos recursos externos do Swagger UI e à configuração permissiva do recurso externo utilizado pela documentação.

As correções devem ser implementadas e posteriormente validadas com uma nova execução do ZAP, principalmente para confirmar a remoção do finding High e dos findings Medium relacionados diretamente à aplicação local.
