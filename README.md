# Cotizador de Viajes Chile 🚌🏠

Aplicación web full-Python para cotizar pasajes de bus (Recorrido.cl) y hospedaje (Airbnb) en Chile.

## Tecnologías

- **Frontend:** Django 4.2 + Tailwind CSS
- **Backend/API:** FastAPI
- **Scraping:** Playwright (Chromium headless)

## Instalación

### 1. Instalar dependencias del backend

```bash
cd backend
pip install -r requirements.txt
playwright install chromium
```

### 2. Instalar dependencias del frontend

```bash
cd frontend
pip install -r requirements.txt
```

## Ejecución

### Iniciar el backend (FastAPI) — Terminal 1

```bash
cd backend
uvicorn main:app --port 8001 --reload
```

Swagger UI disponible en: http://localhost:8001/docs

### Iniciar el frontend (Django) — Terminal 2

```bash
cd frontend
python manage.py runserver 8000
```

Aplicación disponible en: http://localhost:8000

## Uso

1. Abre http://localhost:8000 en tu navegador
2. Ingresa ciudad de **Origen** (ej: Santiago)
3. Ingresa ciudad de **Destino** (ej: Concepción)
4. Selecciona **Fecha de ida** y **Fecha de vuelta**
5. Indica la **cantidad de personas** que viajan
6. Haz clic en **Buscar**
7. La app buscará simultáneamente en Recorrido.cl y Airbnb
8. Verás los resultados de pasajes y hospedaje, más el dashboard de estadísticas de precios

## Estructura del proyecto

```
ViajesCotizador/
├── PLAN.md              # Plan de implementación
├── README.md            # Este archivo
├── backend/             # FastAPI + Scrapers
│   ├── main.py
│   ├── models.py
│   ├── scrapers/
│   │   ├── recorrido.py
│   │   └── airbnb.py
│   └── requirements.txt
└── frontend/            # Django
    ├── manage.py
    ├── config/          # Configuración Django
    ├── cotizador/       # App principal
    └── requirements.txt
```
