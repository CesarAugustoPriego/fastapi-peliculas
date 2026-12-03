"""Entrada de Vercel para el catálogo y la API bajo el mismo dominio."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from main import app as api

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/docs", include_in_schema=False)
def docs():
    return RedirectResponse("/api/docs")


app.mount("/api", api)
app.mount("/", StaticFiles(directory=Path(__file__).with_name("frontend"), html=True))
