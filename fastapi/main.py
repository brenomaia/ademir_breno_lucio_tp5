import base64
import hashlib
import re

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.openapi.docs import get_swagger_ui_html
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from routes.auth import auth_router
from routes.classify import classify_router
from routes.predict import predict_router
from security.rate_limit import limiter

# ZAP TP3 (Medium) "Sub Resource Integrity Attribute Missing": o /docs padrao
# carregava o swagger do cdn.jsdelivr.net sem SRI. Agora a versao fica fixa e cada
# arquivo tem o hash sha384 no atributo integrity. O /redoc tambem usava CDN e foi desligado.
SWAGGER_CDN = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.34.0"
SWAGGER_JS = f"{SWAGGER_CDN}/swagger-ui-bundle.js"
SWAGGER_CSS = f"{SWAGGER_CDN}/swagger-ui.css"
# hash de cada arquivo, gerado com:
#   curl -sL <url> | openssl dgst -sha384 -binary | openssl base64 -A
SWAGGER_SRI = {
    SWAGGER_JS: "sha384-9Td7MKiIr2S83E1kZyyVi8KdJw/S8CpAvu0llLyMeg0xq/hDGiZJfVn0fV4llCmK",
    SWAGGER_CSS: "sha384-4c3vsE5f+trhFyHrFrLM1fFGUn531NIaC7dcqEWIJdoRQJ5CkJbSuSCwXLpaS1KF",
}

app = FastAPI(
    title="API de classificacao de intencoes - TP3",
    description=(
        "API do projeto de bloco que recebe mensagens de atendimento ao cliente e "
        "devolve a intencao prevista.\n\n"
        "**Autenticacao:** faca login em `POST /auth/token` (ou no botao **Authorize**) "
        "e envie o token no cabecalho `Authorization: Bearer <token>`. "
        "As rotas com cadeado exigem o token."
    ),
    version="3.0.0",
    docs_url=None,
    redoc_url=None,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

origins = ["http://localhost:3000"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    # o /docs define a propria CSP, as outras rotas ficam com a mais restrita
    response.headers.setdefault("Content-Security-Policy", "default-src 'none'")
    return response


def build_swagger_page():
    html = get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title="API TP3 - Swagger UI",
        swagger_js_url=SWAGGER_JS,
        swagger_css_url=SWAGGER_CSS,
        swagger_favicon_url=f"{SWAGGER_CDN}/favicon-32x32.png",
    )
    body = html.body
    for url, sri in SWAGGER_SRI.items():
        body = body.replace(
            f'"{url}"'.encode(), f'"{url}" integrity="{sri}" crossorigin="anonymous"'.encode()
        )
    # ZAP TP3 (Medium) "Content Security Policy (CSP) Header Not Set": o /docs
    # ficava sem CSP por causa do script inline do swagger. A CSP abaixo libera
    # so a propria API, o CDN do swagger e esse script inline, pelo hash sha256 dele.
    match = re.search(rb"<script>(.*?)</script>", body, re.S)
    if match is None:
        raise RuntimeError("script inline do swagger nao encontrado, revise a CSP do /docs")
    script_hash = base64.b64encode(hashlib.sha256(match.group(1)).digest()).decode()
    csp = (
        "default-src 'self'; "
        f"script-src 'self' https://cdn.jsdelivr.net 'sha256-{script_hash}'; "
        "style-src 'self' https://cdn.jsdelivr.net; "
        "img-src 'self' data: https://cdn.jsdelivr.net; "
        "frame-ancestors 'none'; form-action 'self'; base-uri 'self'; object-src 'none'"
    )
    return body, csp


# a pagina nao muda, entao o html e o hash sao calculados uma vez so
SWAGGER_HTML, SWAGGER_CSP = build_swagger_page()


@app.get("/docs", include_in_schema=False)
async def swagger_ui():
    return HTMLResponse(SWAGGER_HTML, headers={"Content-Security-Policy": SWAGGER_CSP})


@app.get(
    "/health",
    status_code=status.HTTP_200_OK,
    tags=["status"],
    summary="Verifica se a API esta no ar",
    description="Rota publica, nao precisa de token.",
)
async def home() -> dict:
    return {"message": "Api is healthy!"}


app.include_router(auth_router)
app.include_router(predict_router)

app.include_router(classify_router)
