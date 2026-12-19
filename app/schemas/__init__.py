"""Esquemas Pydantic v2 (DTOs) de validación para entrada y salida."""
from app.schemas.categoria import (
    CategoriaCreate,
    CategoriaResponse,
    CategoriaUpdate,
)
from app.schemas.producto import ProductoCreate, ProductoResponse, ProductoUpdate
from app.schemas.proveedor import (
    ProveedorCreate,
    ProveedorResponse,
    ProveedorUpdate,
)
from app.schemas.venta import (
    VentaCreate,
    VentaItemCreate,
    VentaItemResponse,
    VentaResponse,
)

__all__ = [
    "CategoriaCreate",
    "CategoriaUpdate",
    "CategoriaResponse",
    "ProductoCreate",
    "ProductoUpdate",
    "ProductoResponse",
    "ProveedorCreate",
    "ProveedorUpdate",
    "ProveedorResponse",
    "VentaItemCreate",
    "VentaCreate",
    "VentaItemResponse",
    "VentaResponse",
]
