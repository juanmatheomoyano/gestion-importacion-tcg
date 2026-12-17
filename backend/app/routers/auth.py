from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import solo_admin, usuario_actual
from ..database import get_db
from ..services.seguridad import crear_token, hashear_clave, verificar_clave

router = APIRouter(tags=["usuarios"])


@router.post("/auth/login", response_model=schemas.Token)
def login(datos: schemas.Login, db: Session = Depends(get_db)):
    usuario = db.scalar(
        select(models.Usuario).where(func.lower(models.Usuario.email) == datos.email.lower())
    )
    if usuario is None or not usuario.activo or not verificar_clave(datos.clave, usuario.clave_hash):
        raise HTTPException(status_code=401, detail="Email o clave incorrectos")
    return schemas.Token(
        access_token=crear_token(usuario.id, usuario.rol.value),
        usuario=schemas.Usuario.model_validate(usuario),
    )


@router.get("/auth/yo", response_model=schemas.Usuario)
def yo(usuario: models.Usuario = Depends(usuario_actual)):
    return usuario


@router.post("/auth/cambiar-clave", status_code=204)
def cambiar_clave(
    datos: schemas.CambioClave,
    usuario: models.Usuario = Depends(usuario_actual),
    db: Session = Depends(get_db),
):
    if not verificar_clave(datos.clave_actual, usuario.clave_hash):
        raise HTTPException(status_code=400, detail="La clave actual no es correcta")
    usuario.clave_hash = hashear_clave(datos.clave_nueva)
    db.commit()


@router.get("/usuarios", response_model=list[schemas.Usuario], dependencies=[Depends(solo_admin)])
def listar(db: Session = Depends(get_db)):
    return db.scalars(select(models.Usuario).order_by(models.Usuario.nombre)).all()


@router.post(
    "/usuarios", response_model=schemas.Usuario, status_code=201, dependencies=[Depends(solo_admin)]
)
def crear(datos: schemas.UsuarioCrear, db: Session = Depends(get_db)):
    existe = db.scalar(
        select(models.Usuario).where(func.lower(models.Usuario.email) == datos.email.lower())
    )
    if existe:
        raise HTTPException(status_code=409, detail="Ya hay un usuario con ese email")
    usuario = models.Usuario(
        email=datos.email.lower(),
        nombre=datos.nombre,
        rol=datos.rol,
        clave_hash=hashear_clave(datos.clave),
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


@router.patch("/usuarios/{usuario_id}", response_model=schemas.Usuario)
def modificar(
    usuario_id: int,
    datos: schemas.UsuarioModificar,
    admin: models.Usuario = Depends(solo_admin),
    db: Session = Depends(get_db),
):
    usuario = db.get(models.Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if usuario.id == admin.id and (datos.activo is False or datos.rol == models.Rol.vendedor):
        raise HTTPException(status_code=400, detail="No podés quitarte a vos mismo el acceso de administrador")
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        if campo == "clave":
            usuario.clave_hash = hashear_clave(valor)
        else:
            setattr(usuario, campo, valor)
    db.commit()
    db.refresh(usuario)
    return usuario
