from .conftest import ADMIN, VENDEDOR, iniciar_sesion


def test_sin_sesion_no_se_accede(anonimo):
    assert anonimo.get("/productos").status_code == 401
    assert anonimo.get("/reportes/resumen").status_code == 401
    assert anonimo.get("/salud").status_code == 200


def test_login_correcto_e_incorrecto(anonimo):
    r = anonimo.post("/auth/login", json={"email": "ADMIN@prueba.com", "clave": ADMIN["clave"]})
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["usuario"]["rol"] == "admin"
    assert "clave_hash" not in cuerpo["usuario"]

    r = anonimo.post("/auth/login", json={"email": ADMIN["email"], "clave": "equivocada"})
    assert r.status_code == 401
    r = anonimo.post("/auth/login", json={"email": "nadie@prueba.com", "clave": "x"})
    assert r.status_code == 401


def test_token_falso_rechazado(anonimo):
    r = anonimo.get("/productos", headers={"Authorization": "Bearer inventado"})
    assert r.status_code == 401


def test_yo_y_cambio_de_clave(anonimo):
    cabecera = iniciar_sesion(anonimo, VENDEDOR)
    assert anonimo.get("/auth/yo", headers=cabecera).json()["email"] == VENDEDOR["email"]

    r = anonimo.post(
        "/auth/cambiar-clave",
        json={"clave_actual": "mal", "clave_nueva": "nueva-clave-123"},
        headers=cabecera,
    )
    assert r.status_code == 400
    r = anonimo.post(
        "/auth/cambiar-clave",
        json={"clave_actual": VENDEDOR["clave"], "clave_nueva": "nueva-clave-123"},
        headers=cabecera,
    )
    assert r.status_code == 204
    assert anonimo.post("/auth/login", json=VENDEDOR).status_code == 401
    assert (
        anonimo.post(
            "/auth/login", json={"email": VENDEDOR["email"], "clave": "nueva-clave-123"}
        ).status_code
        == 200
    )


def test_vendedor_no_administra(anonimo):
    cabecera = iniciar_sesion(anonimo, VENDEDOR)
    assert anonimo.get("/usuarios", headers=cabecera).status_code == 403
    r = anonimo.put(
        "/canales/web", json={"comision": "0.1", "costo_fijo_ars": "0"}, headers=cabecera
    )
    assert r.status_code == 403
    # Pero sí puede trabajar con productos.
    r = anonimo.post("/productos", json={"nombre": "Sobre suelto"}, headers=cabecera)
    assert r.status_code == 201


def test_admin_gestiona_usuarios(client):
    r = client.post(
        "/usuarios",
        json={"email": "Luca@Prueba.com", "nombre": "Luca", "clave": "clave-de-luca", "rol": "vendedor"},
    )
    assert r.status_code == 201
    nuevo = r.json()
    assert nuevo["email"] == "luca@prueba.com"

    r = client.post(
        "/usuarios", json={"email": "luca@prueba.com", "nombre": "Otro", "clave": "clave-de-otro"}
    )
    assert r.status_code == 409
    r = client.post("/usuarios", json={"email": "sin-arroba", "nombre": "X", "clave": "12345678"})
    assert r.status_code == 422

    assert len(client.get("/usuarios").json()) == 3

    r = client.patch(f"/usuarios/{nuevo['id']}", json={"activo": False})
    assert r.json()["activo"] is False
    assert client.post("/auth/login", json={"email": "luca@prueba.com", "clave": "clave-de-luca"}).status_code == 401


def test_admin_no_se_quita_su_propio_acceso(client):
    yo = client.get("/auth/yo").json()
    assert client.patch(f"/usuarios/{yo['id']}", json={"activo": False}).status_code == 400
    assert client.patch(f"/usuarios/{yo['id']}", json={"rol": "vendedor"}).status_code == 400
    assert client.patch("/usuarios/999", json={"nombre": "X"}).status_code == 404
