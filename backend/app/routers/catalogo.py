from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import schemas
from ..services.catalogo import ClienteCatalogo, ErrorCatalogo, get_cliente_catalogo

router = APIRouter(prefix="/catalogo", tags=["catálogo"])


@router.get("/cartas", response_model=list[schemas.CartaCatalogo])
def buscar_cartas(
    nombre: str = Query(min_length=2),
    limite: int = Query(default=20, ge=1, le=100),
    catalogo: ClienteCatalogo = Depends(get_cliente_catalogo),
):
    try:
        return [asdict(c) for c in catalogo.buscar(nombre, limite)]
    except ErrorCatalogo as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
