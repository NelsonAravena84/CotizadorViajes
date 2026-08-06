# AGENTS.md

App full-Python «Cotizador de Viajes Chile»: scraping en paralelo de Recorrido.cl (pasajes de bus) y Airbnb (hospedaje), dashboard de precios. Dos servicios: **FastAPI backend** (`backend/`) + **Django frontend** (`frontend/`).

## Ejecución (requiere ambos servidores)

Siempre usar el virtualenv de la raíz: `./.venv/bin/...` (el `python` del sistema no tiene las dependencias). Sin framework de tests, sin linter configurado.

```bash
# Terminal 1 — backend primero (puerto 8001)
cd backend
export LD_LIBRARY_PATH=/tmp/opencode/nss/extracted/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
export PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS=1
../.venv/bin/uvicorn main:app --port 8001 --host 127.0.0.1

# Terminal 2 — frontend (puerto 8000)
cd frontend
../.venv/bin/python manage.py runserver 127.0.0.1:8000
```

Abrir `http://127.0.0.1:8000`. Health del backend: `http://127.0.0.1:8001/api/health`. Swagger: `/docs`.

## Gotchas del entorno

- **Playwright no arranca sin las 2 variables de entorno de arriba** (WSL Ubuntu no tiene libnss3/libnspr4; workaround con .debs extraídos en `/tmp/opencode/nss/...`). Ese directorio es temporal: si el backend loguea error al lanzar Chromium, hay que recrearlo. `--no-sandbox` ya está en `BROWSER_ARGS` (`backend/main.py`).
- `backend/` **no es un paquete**: uvicorn se ejecuta desde dentro de `backend/` y los imports son top-level (`from models import …`, `from scrapers._utils import …`). No convertir a imports de paquete sin cambiar el comando de arranque.
- Django llama a FastAPI en `FASTAPI_URL = 'http://127.0.0.1:8001'` hardcodeado en `frontend/config/settings.py`.

## Arquitectura / flujo

- `POST /api/search` (FastAPI) ejecuta ambos scrapers con `asyncio.gather`. Los errores por scraper van en `error_buses` / `error_hospedaje` dentro del JSON (NO como HTTP error) — el frontend los muestra de forma independiente por sección.
- Flujo Django: `GET /` (formulario, rellena desde query params) → `POST /buscar/` (valida ida < vuelta) → httpx → FastAPI → `results.html`. Sección de dashboard solo se muestra si `dashboard_buses`/`dashboard_hospedaje` existen (puede fallar una categoría y la otra no).
- Formateo de precios en CLP con filtros de template en `frontend/cotizador/templatetags/cotizador_extras.py` (`clp`, `fmt_fecha_corta`, `noches`).

## CSS (Tailwind v4, CLI de npm)

- Editar `frontend/static/src/input.css` (design system: paleta nocte/papel/sol/bosque, componentes perforacion/corte/chapa) y **reconstruir**: `cd frontend && npm run build:css` (o `watch:css`). El build genera `static/css/app.css`, servido por `STATICFILES_DIRS`.
- Para trabajo de UI, cargar la skill `frontend-design` (`.agents/skills/frontend-design`).

## Scrapers (solo al tocarlos)

- **Recorrido**: slugs con python-slugify (tildes removidas → `puerto-varas`). Entrar a `/es/bus/{origen}/{destino}` para que el formulario precargue las ciudades. Los campos de fecha ignoran `fill()`: `click()`, `Control+A`, `type("DD/MM/YYYY", delay=30)`. El contenedor de «sin resultados» aparece **incluso con resultados** → validar contando `.father-box__card` primero.
- **Airbnb**: resultados dentro del JSON de `#data-deferred-state-0`; su `wait_for_selector` requiere `state="attached"` (es un `<script>` oculto).

## Verificación rápida

- Backend directo:
  `curl -X POST http://127.0.0.1:8001/api/search -H 'Content-Type: application/json' -d '{"origen":"Santiago","destino":"Puerto Varas","fecha_ida":"2026-08-20","fecha_vuelta":"2026-08-25","personas":2}'`
- E2E vía Django (httpx + CSRF): GET `/`, extraer `csrfmiddlewaretoken`, `POST /buscar/`. Búsqueda de prueba confiable: Santiago → Puerto Varas, 20-08-2026 → 25-08-2026. Esperar ~15-45 s por el scraping.
