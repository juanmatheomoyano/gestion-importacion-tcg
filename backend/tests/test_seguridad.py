import pytest

from app.services.seguridad import (
    TokenInvalido,
    crear_token,
    hashear_clave,
    leer_token,
    verificar_clave,
)


def test_la_clave_se_guarda_con_sal_y_se_verifica():
    h1 = hashear_clave("una-clave-larga", iteraciones=1000)
    h2 = hashear_clave("una-clave-larga", iteraciones=1000)
    assert h1 != h2  # sal distinta en cada hash
    assert h1.startswith("pbkdf2_sha256$1000$")
    assert verificar_clave("una-clave-larga", h1)
    assert not verificar_clave("otra-clave-larga", h1)


def test_clave_corta_rechazada():
    with pytest.raises(ValueError):
        hashear_clave("corta")


@pytest.mark.parametrize("guardada", ["", "texto-plano", "md5$1$a$b", "pbkdf2_sha256$x"])
def test_hash_mal_formado_no_valida(guardada):
    assert not verificar_clave("cualquier-clave", guardada)


def test_token_ida_y_vuelta():
    assert leer_token(crear_token(7, "admin")) == 7


def test_token_vencido_o_alterado():
    with pytest.raises(TokenInvalido):
        leer_token(crear_token(7, "admin", minutos=-1))
    token = crear_token(7, "admin")
    with pytest.raises(TokenInvalido):
        leer_token(token[:-2] + ("aa" if not token.endswith("aa") else "bb"))
    with pytest.raises(TokenInvalido):
        leer_token("no-es-un-token")
