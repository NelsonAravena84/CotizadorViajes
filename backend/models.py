from typing import Optional

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    """Parámetros de búsqueda enviados desde el frontend Django."""

    origen: str = Field(..., min_length=2, description="Ciudad de origen")
    destino: str = Field(..., min_length=2, description="Ciudad de destino")
    fecha_ida: str = Field(..., description="Fecha de ida en formato YYYY-MM-DD")
    fecha_vuelta: str = Field(..., description="Fecha de vuelta en formato YYYY-MM-DD")
    personas: int = Field(1, ge=1, le=16, description="Cantidad de personas")


class BusResult(BaseModel):
    """Un pasaje de bus encontrado en Recorrido.cl."""

    empresa: str
    hora_salida: str
    tipo_servicio: str
    precio_unitario: int
    precio_total: int
    url: str


class AirbnbResult(BaseModel):
    """Un alojamiento encontrado en Airbnb."""

    nombre: str
    descripcion: str
    imagen_url: str
    precio_noche: int
    precio_total: int
    url: str


class DashboardStats(BaseModel):
    """Estadísticas de precios para una categoría."""

    promedio: float
    mas_barato: int
    mas_caro: int


class SearchResponse(BaseModel):
    """Respuesta unificada del endpoint /api/search."""

    origen: str
    destino: str
    fecha_ida: str
    fecha_vuelta: str
    personas: int
    buses: list[BusResult]
    hospedaje: list[AirbnbResult]
    dashboard_buses: Optional[DashboardStats] = None
    dashboard_hospedaje: Optional[DashboardStats] = None
    error_buses: Optional[str] = None
    error_hospedaje: Optional[str] = None
