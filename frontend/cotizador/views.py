from datetime import date
from urllib.parse import urlencode

import httpx
from django.conf import settings
from django.shortcuts import render

from .templatetags.cotizador_extras import noches_entre

CAMPOS_FORM = ("origen", "destino", "fecha_ida", "fecha_vuelta")


def index(request):
    """Formulario de búsqueda. Acepta parámetros GET para precargar valores."""
    form = {campo: (request.GET.get(campo) or "").strip() for campo in CAMPOS_FORM}
    try:
        form["personas"] = int(request.GET.get("personas") or "1")
    except ValueError:
        form["personas"] = 1
    form["personas"] = max(1, min(form["personas"], 16))
    return render(request, "index.html", {"form": form})


def buscar(request):
    """Recibe el formulario, consulta la API FastAPI y renderiza los resultados."""
    origen = (request.POST.get("origen") or "").strip()
    destino = (request.POST.get("destino") or "").strip()
    fecha_ida = (request.POST.get("fecha_ida") or "").strip()
    fecha_vuelta = (request.POST.get("fecha_vuelta") or "").strip()
    try:
        personas = int(request.POST.get("personas") or "1")
        personas = max(1, min(personas, 16))
    except ValueError:
        personas = 1

    form = {
        "origen": origen,
        "destino": destino,
        "fecha_ida": fecha_ida,
        "fecha_vuelta": fecha_vuelta,
        "personas": personas,
    }

    error_formulario = None
    if not origen or not destino:
        error_formulario = "Completa el origen y el destino para iniciar la búsqueda."
    elif not fecha_ida or not fecha_vuelta:
        error_formulario = "Selecciona la fecha de ida y la fecha de vuelta."
    elif _vuelta_antes_que_ida(fecha_ida, fecha_vuelta):
        error_formulario = "La fecha de vuelta no puede ser anterior a la fecha de ida."

    data = None
    if not error_formulario:
        data = _consultar_api(form)

    return render(
        request,
        "results.html",
        {
            "form": form,
            "data": data,
            "error_formulario": error_formulario,
            "noches": (
                noches_entre(fecha_ida, fecha_vuelta)
                if fecha_ida and fecha_vuelta and not error_formulario
                else 0
            ),
            "nueva_url": f"/?{urlencode({k: str(v) for k, v in form.items()})}",
        },
    )


def _vuelta_antes_que_ida(ida: str, vuelta: str) -> bool:
    try:
        return date.fromisoformat(vuelta) < date.fromisoformat(ida)
    except ValueError:
        return False


def _consultar_api(form: dict) -> dict:
    """Llama a POST /api/search de FastAPI. Devuelve dict con datos o con error."""
    try:
        respuesta = httpx.post(
            f"{settings.FASTAPI_URL}/api/search",
            json=form,
            timeout=180,
        )
    except httpx.HTTPError as exc:
        return {
            "error_general": (
                "No se pudo conectar con el motor de búsqueda (FastAPI en "
                f"{settings.FASTAPI_URL}). Asegúrate de que esté iniciado. ({exc})"
            )
        }

    if respuesta.status_code != 200:
        detalle = ""
        try:
            detalle = respuesta.json().get("detail", "")
        except ValueError:
            detalle = respuesta.text[:200]
        return {
            "error_general": f"El motor de búsqueda respondió con un error. {detalle}"
        }
    return respuesta.json()
