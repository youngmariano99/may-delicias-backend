"""Esquemas Pydantic v2 (DTOs) de validación para entrada y salida."""
from app.schemas.producto import ProductoCreate, ProductoResponse, ProductoUpdate
from app.schemas.venta import (
    VentaCreate,
    VentaItemCreate,
    VentaItemResponse,
    VentaResponse,
)

__all__ = [
    "ProductoCreate",
    "ProductoUpdate",
    "ProductoResponse",
    "VentaItemCreate",
    "VentaCreate",
    "VentaItemResponse",
    "VentaResponse",
]
