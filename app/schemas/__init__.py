"""Esquemas Pydantic v2 (DTOs) de validación para entrada y salida."""
from app.schemas.producto import ProductoCreate, ProductoResponse, ProductoUpdate

__all__ = ["ProductoCreate", "ProductoUpdate", "ProductoResponse"]
