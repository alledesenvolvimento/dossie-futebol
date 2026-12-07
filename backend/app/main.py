from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import check_database_connection
from app.routers import admin, publico

app = FastAPI(
    title="Dossiê do Futebol API",
    version="0.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[f"http://{settings.api_host}"],
    allow_origin_regex=r"^http://127\.0\.0\.1(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(publico.router)
app.include_router(admin.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    """Verifica se a API e o banco de dados estão operacionais."""
    db_status = "ok"
    try:
        check_database_connection()
    except Exception:
        db_status = "unavailable"
    return {
        "status": "ok",
        "database": db_status,
        "project": "Dossiê do Futebol",
        "environment": settings.app_env,
    }
