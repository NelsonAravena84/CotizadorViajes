"""Scraper de pasajes de bus en Recorrido.cl.

Recorrido renderiza los resultados con JavaScript después de enviar el
formulario de búsqueda. La URL directa (`/es/bus/{origen}/{destino}`) deja
precargadas las ciudades en el formulario; aquí rellenamos las fechas, lo
enviamos y parseamos la página de resultados (tarjetas `father-box__card`).
"""

from typing import Optional

from bs4 import BeautifulSoup

from models import BusResult, SearchRequest
from scrapers._utils import USER_AGENT, VIEWPORT, parse_price, slugify

BASE_URL = "https://www.recorrido.cl"


async def _set_date(page, selector: str, fecha_iso: str) -> None:
    """Rellena un campo de fecha dd/mm/yyyy escribiendo tecla a tecla.

    El datepicker de Recorrido ignora el valor asignado por fill(), por eso
    se enfoca el campo, se limpia y se escribe con un pequeño retardo.
    """
    fecha_dd_mm_yyyy = "/".join(reversed(fecha_iso.split("-")))
    campo = page.locator(selector)
    await campo.click()
    await campo.press("Control+A")
    await campo.type(fecha_dd_mm_yyyy, delay=30)


async def scrape_recorrido(
    browser,
    request: SearchRequest,
) -> tuple[list[BusResult], Optional[str]]:
    """Busca pasajes en Recorrido.cl y devuelve (resultados, mensaje de error)."""
    origen_slug = slugify(request.origen)
    destino_slug = slugify(request.destino)
    if not origen_slug or not destino_slug:
        return [], "Indica un origen y un destino válidos."

    context = await browser.new_context(
        user_agent=USER_AGENT, viewport=VIEWPORT, locale="es-CL"
    )
    try:
        page = await context.new_page()

        await page.goto(
            f"{BASE_URL}/es/bus/{origen_slug}/{destino_slug}",
            timeout=60000,
            wait_until="domcontentloaded",
        )

        # Si la ciudad no existe, Recorrido no renderiza el formulario.
        try:
            await page.wait_for_selector("#bus_travel_departure_date", timeout=20000)
        except Exception:
            return [], (
                "No encontramos esa ruta en Recorrido.cl. Revisa que el origen "
                "y el destino estén bien escritos."
            )

        await _set_date(page, "#bus_travel_departure_date", request.fecha_ida)
        await _set_date(page, "#bus_travel_return_date", request.fecha_vuelta)
        await page.click("#bus-search-submit")

        try:
            await page.wait_for_selector(
                ".father-box__card, .components--search-results--empty-results__container",
                timeout=45000,
            )
        except Exception:
            return [], "Recorrido.cl tardó demasiado en responder. Inténtalo de nuevo."

        html = await page.content()
        return _parse_resultados(html, request, origen_slug, destino_slug)
    except Exception as exc:  # noqa: BLE001 - error aislado del otro scraper
        return [], f"No se pudo consultar Recorrido.cl: {exc}"
    finally:
        await context.close()


def _parse_resultados(
    html: str,
    request: SearchRequest,
    origen_slug: str,
    destino_slug: str,
) -> tuple[list[BusResult], Optional[str]]:
    soup = BeautifulSoup(html, "html.parser")

    tarjetas = soup.select(".father-box__card")
    if not tarjetas:
        if soup.select_one(".components--search-results--empty-results__container"):
            return [], (
                "Recorrido.cl no encontró pasajes para esa ruta y esas fechas. "
                "Prueba con otra fecha."
            )
        return [], "Recorrido.cl no devolvió resultados para esa búsqueda."

    resultados: list[BusResult] = []
    for tarjeta in tarjetas[:10]:
        empresa = _texto(tarjeta, ".father-box__operator-name")
        if not empresa:
            continue

        hora = _primera_salida(tarjeta)

        filas_servicio = tarjeta.select(".father-box__service-row")
        if not filas_servicio:
            continue

        servicio = filas_servicio[0]
        tipo_servicio = _texto(servicio, ".father-box__service-name") or "Servicio"
        precio_unitario = parse_price(_texto(servicio, ".father-box__price"))
        if not precio_unitario:
            continue

        resultados.append(
            BusResult(
                empresa=empresa,
                hora_salida=hora,
                tipo_servicio=tipo_servicio,
                precio_unitario=precio_unitario,
                precio_total=precio_unitario * request.personas,
                url=f"{BASE_URL}/es/bus/{origen_slug}/{destino_slug}",
            )
        )

    if not resultados:
        return [], "Recorrido.cl no devolvió tarifas para esa búsqueda."
    return resultados, None


def _texto(elemento, selector: str) -> str:
    encontrado = elemento.select_one(selector)
    return encontrado.get_text(strip=True) if encontrado else ""


def _primera_salida(tarjeta) -> str:
    """Devuelve el valor de la primera fila de la sección de horarios."""
    fila = tarjeta.select_one(".father-box__timetable-row .father-box__timetable-value")
    return fila.get_text(strip=True) if fila else ""
