from decimal import Decimal

import pytest

from app.services.costos import (
    GastosLote,
    ItemCompra,
    calcular_costos,
    costo_promedio_ponderado,
    precio_sugerido,
)

D = Decimal


def test_prorratea_envio_e_impuestos_por_valor():
    items = [ItemCompra(1, 2, D("100")), ItemCompra(2, 1, D("200"))]  # 200 y 200 USD
    gastos = GastosLote(
        tipo_cambio=D("1000"), costo_envio_usd=D("40"), impuestos_ars=D("80000")
    )
    a, b = calcular_costos(items, gastos)

    assert a.envio_prorrateado_usd == D("20.00")
    assert a.gastos_prorrateados_ars == D("40000.00")
    # (200 + 20) * 1000 + 40000
    assert a.costo_total_ars == D("260000.00")
    assert a.costo_unitario_ars == D("130000.00")
    assert b.costo_unitario_ars == D("260000.00")


def test_el_total_de_costos_coincide_con_lo_pagado():
    items = [ItemCompra(1, 3, D("12.50")), ItemCompra(2, 7, D("4.99")), ItemCompra(3, 1, D("89"))]
    gastos = GastosLote(
        tipo_cambio=D("1185.5"),
        costo_envio_usd=D("35"),
        impuestos_ars=D("51234.77"),
        otros_gastos_ars=D("3000"),
    )
    costos = calcular_costos(items, gastos)
    pagado = (D("37.50") + D("34.93") + D("89") + D("35")) * D("1185.5") + D("54234.77")
    total = sum(c.costo_total_ars for c in costos)
    assert abs(total - pagado) <= D("0.03")  # diferencia máxima por redondeo


def test_lote_sin_valor_reparte_por_unidades():
    costos = calcular_costos(
        [ItemCompra(1, 1, D("0")), ItemCompra(2, 3, D("0"))],
        GastosLote(tipo_cambio=D("1000"), costo_envio_usd=D("8")),
    )
    assert costos[0].costo_unitario_ars == costos[1].costo_unitario_ars == D("2000.00")


@pytest.mark.parametrize(
    "items, tc",
    [([ItemCompra(1, 0, D("1"))], D("1000")), ([ItemCompra(1, 1, D("1"))], D("0"))],
)
def test_rechaza_datos_invalidos(items, tc):
    with pytest.raises(ValueError):
        calcular_costos(items, GastosLote(tipo_cambio=tc))


def test_precio_sugerido_con_comision():
    # 40 % sobre 10.000 = 14.000, y el canal se queda con el 12,5 %
    assert precio_sugerido(D("10000"), D("0.40"), D("0.125")) == D("16000.00")


def test_costo_promedio_de_varios_lotes():
    gastos = GastosLote(tipo_cambio=D("1000"))
    lote1 = calcular_costos([ItemCompra(1, 2, D("10"))], gastos)
    lote2 = calcular_costos([ItemCompra(1, 3, D("20"))], gastos)
    # (20.000 + 60.000) / 5
    assert costo_promedio_ponderado(lote1 + lote2) == D("16000.00")
