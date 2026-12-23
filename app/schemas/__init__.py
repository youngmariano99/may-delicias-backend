"""Esquemas Pydantic v2 (DTOs) de validación para entrada y salida."""
from app.schemas.categoria import (
    CategoriaCreate,
    CategoriaResponse,
    CategoriaUpdate,
)
from app.schemas.cliente import ClienteCreate, ClienteResponse, ClienteUpdate
from app.schemas.compra import (
    ActualizacionPrecioCompraCreate,
    CompraCreate,
    CompraResponse,
)
from app.schemas.configuracion import (
    ConfiguracionMarcaResponse,
    ConfiguracionMarcaUpdate,
    HorarioDia,
)
from app.schemas.insumo import (
    HistorialPrecioInsumoResponse,
    ImpactoPrecioInsumoResponse,
    InsumoCreate,
    InsumoResponse,
    InsumoUpdate,
    ProductoAfectadoImpactoResponse,
)
from app.schemas.nota_credito import NotaCreditoCreate, NotaCreditoResponse
from app.schemas.plantilla_whatsapp import (
    PlantillaRenderRequest,
    PlantillaRenderResponse,
    PlantillaWhatsappCreate,
    PlantillaWhatsappResponse,
    PlantillaWhatsappUpdate,
)
from app.schemas.producto import ProductoCreate, ProductoResponse, ProductoUpdate
from app.schemas.proveedor import (
    ProveedorCreate,
    ProveedorResponse,
    ProveedorUpdate,
)
from app.schemas.receta import (
    RecetaInsumoCreate,
    RecetaInsumoResponse,
    RecetaInsumoUpdate,
)
from app.schemas.reportes import (
    ProductoRankingItemResponse,
    RankingProductosResponse,
    ResumenFinancieroResponse,
)
from app.schemas.staging import (
    StagingFilaCreate,
    StagingFilaValidada,
    StagingLoteCreate,
    StagingProcesarItemResponse,
    StagingProcesarResponse,
    StagingResumenResponse,
)
from app.schemas.stock import MovimientoStockCreate, MovimientoStockResponse
from app.schemas.venta import (
    VentaCreate,
    VentaEstadoUpdate,
    VentaItemCreate,
    VentaItemResponse,
    VentaResponse,
)

__all__ = [
    "CategoriaCreate",
    "CategoriaUpdate",
    "CategoriaResponse",
    "ClienteCreate",
    "ClienteUpdate",
    "ClienteResponse",
    "ActualizacionPrecioCompraCreate",
    "CompraCreate",
    "CompraResponse",
    "HorarioDia",
    "ConfiguracionMarcaUpdate",
    "ConfiguracionMarcaResponse",
    "InsumoCreate",
    "InsumoUpdate",
    "InsumoResponse",
    "HistorialPrecioInsumoResponse",
    "ProductoAfectadoImpactoResponse",
    "ImpactoPrecioInsumoResponse",
    "NotaCreditoCreate",
    "NotaCreditoResponse",
    "PlantillaWhatsappCreate",
    "PlantillaWhatsappUpdate",
    "PlantillaWhatsappResponse",
    "PlantillaRenderRequest",
    "PlantillaRenderResponse",
    "ProductoCreate",
    "ProductoUpdate",
    "ProductoResponse",
    "ProveedorCreate",
    "ProveedorUpdate",
    "ProveedorResponse",
    "RecetaInsumoCreate",
    "RecetaInsumoUpdate",
    "RecetaInsumoResponse",
    "ResumenFinancieroResponse",
    "ProductoRankingItemResponse",
    "RankingProductosResponse",
    "StagingFilaCreate",
    "StagingLoteCreate",
    "StagingFilaValidada",
    "StagingResumenResponse",
    "StagingProcesarItemResponse",
    "StagingProcesarResponse",
    "MovimientoStockCreate",
    "MovimientoStockResponse",
    "VentaItemCreate",
    "VentaCreate",
    "VentaEstadoUpdate",
    "VentaItemResponse",
    "VentaResponse",
]
