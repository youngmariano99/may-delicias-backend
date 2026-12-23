"""Modelos ORM de SQLAlchemy 2.0 (Capa de persistencia)."""
from app.models.categoria import Categoria
from app.models.cliente import Cliente
from app.models.compra import Compra
from app.models.configuracion import ConfiguracionMarca
from app.models.insumo import HistorialPrecioInsumo, Insumo
from app.models.nota_credito import NotaCredito
from app.models.plantilla_whatsapp import PlantillaWhatsapp
from app.models.producto import Producto
from app.models.proveedor import Proveedor
from app.models.receta import RecetaInsumo
from app.models.staging import StagingPrecioProveedor
from app.models.venta import MovimientoStock, Venta, VentaItem

__all__ = [
    "Categoria",
    "Cliente",
    "Compra",
    "ConfiguracionMarca",
    "Insumo",
    "HistorialPrecioInsumo",
    "NotaCredito",
    "PlantillaWhatsapp",
    "Producto",
    "Proveedor",
    "RecetaInsumo",
    "StagingPrecioProveedor",
    "Venta",
    "VentaItem",
    "MovimientoStock",
]
