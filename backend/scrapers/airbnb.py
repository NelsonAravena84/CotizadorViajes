"""Scraper de hospedaje en Airbnb.

Airbnb entrega los resultados de búsqueda dentro de un JSON embebido en la
página (`script#data-deferred-state-0`), que incluye nombre, imágenes y
precios por estadía completa. Extraerlo directamente es mucho más estable que
recorrer el DOM con selectores.
"""

import base64
import json
import re
from typing import Optional

from models import AirbnbResult, SearchRequest
from scrapers._utils import USER_AGENT, VIEWPORT, parse_price, slugify

BASE_URL = "https://www.airbnb.com"
ROOM_URL = "https://www.airbnb.cl/rooms"


async def scrape_airbnb(
    browser,
    request: SearchRequest,
) -> tuple[list[AirbnbResult], Optional[str]]:
    """Busca alojamientos en Airbnb y devuelve (resultados, mensaje de error)."""
    destino_slug = slugify(request.destino)
    if not destino_slug:
        return [], "Indica un destino válido."

    noches = _noches(request.fecha_ida, request.fecha_vuelta)
    url = (
        f"{BASE_URL}/s/{destino_slug}--Chile/homes"
        f"?checkin={request.fecha_ida}"
        f"&checkout={request.fecha_vuelta}"
        f"&adults={request.personas}"
    )

    context = await browser.new_context(
        user_agent=USER_AGENT, viewport=VIEWPORT, locale="es-CL"
    )
    try:
        page = await context.new_page()
        await page.goto(url, timeout=90000, wait_until="domcontentloaded")

        try:
            await page.wait_for_selector(
                "script#data-deferred-state-0", state="attached", timeout=45000
            )
        except Exception:
            return [], (
                "Airbnb no respondió o bloqueó la búsqueda. "
                "Inténtalo de nuevo en un momento."
            )

        contenido = await page.locator("script#data-deferred-state-0").inner_text()
        return _parse_resultados(contenido, request, noches, destino_slug)
    except Exception as exc:  # noqa: BLE001 - error aislado del otro scraper
        return [], f"No se pudo consultar Airbnb: {exc}"
    finally:
        await context.close()


def _parse_resultados(
    contenido: str,
    request: SearchRequest,
    noches: int,
    destino_slug: str,
) -> tuple[list[AirbnbResult], Optional[str]]:
    try:
        datos = json.loads(contenido)
    except json.JSONDecodeError:
        return [], "Airbnb devolvió datos inesperados."

    resultados_raw = _buscar_search_results(datos)
    if resultados_raw is None:
        return [], "No se encontraron alojamientos para ese destino y fechas."

    resultados: list[AirbnbResult] = []
    for item in resultados_raw[:10]:
        if not isinstance(item, dict):
            continue

        nombre = item.get("title") or ""
        if not nombre:
            continue

        precio_total = _precio_total(item.get("structuredDisplayPrice") or {})
        if not precio_total:
            continue

        precio_noche = round(precio_total / noches) if noches else precio_total

        imagenes = item.get("contextualPictures") or []
        imagen_url = imagenes[0].get("picture", "") if imagenes else ""

        resultados.append(
            AirbnbResult(
                nombre=nombre,
                descripcion=_descripcion(item),
                imagen_url=imagen_url,
                precio_noche=precio_noche,
                precio_total=precio_total,
                url=f"{ROOM_URL}/{_listing_id(item)}",
            )
        )

    if not resultados:
        return [], "Airbnb no encontró alojamientos para esas fechas."
    return resultados, None


def _buscar_search_results(datos) -> Optional[list]:
    """Navega el JSON de Airbnb hasta la lista de resultados de hospedaje."""
    try:
        for entrada in datos.get("niobeClientData", []):
            if not isinstance(entrada, list) or len(entrada) < 2:
                continue
            data = entrada[1].get("data", {}) if isinstance(entrada[1], dict) else {}
            presentacion = data.get("presentation", {})
            stays = presentacion.get("staysSearch", {})
            resultados = (stays.get("results", {}) or {}).get("searchResults")
            if isinstance(resultados, list):
                return resultados
    except (AttributeError, KeyError, TypeError):
        return None
    return None


def _precio_total(structured_display_price: dict) -> int:
    linea = (structured_display_price.get("primaryLine") or {}).get("price")
    if not linea:
        linea = (structured_display_price.get("primaryLine") or {}).get("discountedPrice")
    return parse_price(linea)


def _descripcion(item: dict) -> str:
    subtitulo = item.get("subtitle")
    if subtitulo:
        return subtitulo

    contenido = item.get("structuredContent") or {}
    linea_principal = contenido.get("primaryLine") or []
    detalle = [m.get("body", "") for m in linea_principal if m.get("body")]
    return " · ".join(detalle)


def _listing_id(item: dict) -> str:
    """Decodifica el id base64 del listado y extrae el número del inmueble."""
    enc = ((item.get("demandStayListing") or {}).get("id")) or ""
    try:
        decodificado = base64.b64decode(enc).decode("utf-8", errors="ignore")
    except Exception:  # noqa: BLE001
        decodificado = enc
    numero = re.sub(r"[^\d]", "", decodificado)
    return numero or "0"


def _noches(fecha_ida: str, fecha_vuelta: str) -> int:
    try:
        from datetime import date

        ida = date.fromisoformat(fecha_ida)
        vuelta = date.fromisoformat(fecha_vuelta)
        return max((vuelta - ida).days, 1)
    except ValueError:
        return 1
