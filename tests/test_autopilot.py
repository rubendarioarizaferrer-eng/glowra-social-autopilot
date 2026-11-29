from datetime import date, datetime, timedelta

import pytest

from autopilot import daily
from autopilot.catalog import _benefit, money
from autopilot.config import TZ


def prod(h="p", price=50000, compare=90000, ben=("Uno largo", "Dos largo", "Tres largo"), imgs=3, cod=True):
    return {"handle": h, "short": h.upper(), "title": h, "price": price, "compare": compare, "available": True,
            "images": ["x"] * imgs, "benefits": list(ben), "intro": "", "cod": cod, "ship_co": True}


CAT = [prod(f"p{i:02}") for i in range(19)]


def test_money_formato_colombiano():
    assert money(89900) == "$89.900"


@pytest.mark.parametrize("raw,ok", [
    ("🚚 Envío gratis a toda Colombia", None),
    ("💵 Pagas al recibir, en efectivo", None),
    ("01 Piel muy blanca", None),
    ("2 × Base Mágica Serum 10", None),
    ("✨ Acabado natural y luminoso", "Acabado natural y luminoso"),
    ("Cero esfuerzo: se usa como tu crema dental de siempre, 2 veces al día.", "Cero esfuerzo"),
])
def test_beneficios_filtran_logistica(raw, ok):
    assert _benefit(raw) == ok


def test_caption_sin_pago_al_recibir_si_la_ficha_no_lo_dice():
    c = daily.caption(prod(cod=False))
    assert "Pagas al recibir" not in c and "antes $90.000" in c


def test_plan_determinista_y_completo():
    a, b = daily.plan(date(2026, 12, 1), CAT), daily.plan(date(2026, 12, 1), CAT)
    assert [i["id"] for i in a] == [i["id"] for i in b]
    assert [i["product"]["handle"] for i in a] == [i["product"]["handle"] for i in b]
    assert sum(i["kind"] == "reel" for i in a) == 4 and sum(i["kind"] == "post" for i in a) == 3


def test_no_repite_producto_en_dias_seguidos():
    d1 = {i["product"]["handle"] for i in daily.plan(date(2026, 12, 1), CAT)}
    d2 = {i["product"]["handle"] for i in daily.plan(date(2026, 12, 2), CAT)}
    assert len(d1) == 7 and not d1 & d2


def test_cada_pieza_cae_en_una_sola_ejecucion():
    """Las ejecuciones son a las hh:15 de Bogotá, a veces con unos minutos de retraso."""
    day = date(2026, 12, 1)
    items = daily.plan(day, CAT)
    runs = [datetime(2026, 12, 1, h, 15, tzinfo=TZ) + timedelta(minutes=7) for h in (12, 13, 18, 19, 20, 21)]
    seen = [it["id"] for r in runs for it in daily.due(items, r)]
    assert sorted(seen) == sorted(i["id"] for i in items)


def test_plantillas_variadas_segun_producto():
    used = []
    for p in [prod(), prod(), prod(ben=(), imgs=1), prod()]:
        used.append(daily.reel_kind(p, used))
    assert len(set(used)) == 4


def test_galeria_solo_con_varias_fotos():
    assert daily.reel_kind(prod(ben=(), imgs=1, compare=0), ["pregunta"]) == "pregunta"
