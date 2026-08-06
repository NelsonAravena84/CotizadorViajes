"""API de Cotizador de Viajes Chile.

Expone el endpoint `POST /api/search`, que ejecuta el scraping de Recorrido.cl
y Airbnb en paralelo (`asyncio.gather`) y devuelve resultados más estadísticas
de precios por categoría.
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from playwright.async_api import async_playwright

from models import (
    DashboardStats,
    SearchRequest,
    SearchResponse,
)
from scrapers.airbnb import scrape_airbnb
from scrapers.recorrido import scrape_recorrido

logger = logging.getLogger("uvicorn.error")

BROWSER_ARGS = ["--no-sandbox"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lanza un único navegador Chromium reutilizado por todos los scrapers."""
    app.state.browser = None
    app.state.playwright = None
    try:
        pw = await async_playwright().start()
        browser = await pw.chromium.launch(headless=True, args=BROWSER_ARGS)
        app.state.playwright = pw
        app.state.browser = browser
        logger.info("Playwright Chromium iniciado.")
    except Exception as exc:  # noqa: BLE001
        logger.error("No se pudo iniciar Chromium: %s", exc)
    yield
    if app.state.browser is not None:
        await app.state.browser.close()
    if app.state.playwright is not None:
        await app.state.playwright.stop()


app = FastAPI(title="Cotizador de Viajes Chile", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"app": "Cotizador de Viajes Chile API", "status": "ok"}


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "browser": "disponible" if app.state.browser is not None else "no disponible",
    }


@app.post("/api/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    browser = app.state.browser
    if browser is None:
        raise HTTPException(
            status_code=503,
            detail="El navegador no está disponible. Instala Chromium con `playwright install chromium`.",
        )

    (buses, error_buses), (hospedaje, error_hospedaje) = await asyncio.gather(
        scrape_recorrido(browser, request),
        scrape_airbnb(browser, request),
    )

    return SearchResponse(
        origen=request.origen,
        destino=request.destino,
        fecha_ida=request.fecha_ida,
        fecha_vuelta=request.fecha_vuelta,
        personas=request.personas,
        buses=buses,
        hospedaje=hospedaje,
        dashboard_buses=_calcular_dashboard(buses, "precio_unitario"),
        dashboard_hospedaje=_calcular_dashboard(hospedaje, "precio_noche"),
        error_buses=error_buses,
        error_hospedaje=error_hospedaje,
    )


def _calcular_dashboard(items: list, atributo: str) -> DashboardStats | None:
    """Calcula promedio, más barato y más caro de una lista de resultados."""
    if not items:
        return None
    valores = [getattr(item, atributo) for item in items if getattr(item, atributo)]
    if not valores:
        return None
    return DashboardStats(
        promedio=round(sum(valores) / len(valores)),
        mas_barato=min(valores),
        mas_caro=max(valores),
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
