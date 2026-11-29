from datetime import date, datetime, timedelta

import pytest

from autopilot import daily, publish
from autopilot.catalog import _benefit, money
from autopilot.config import TZ


def prod(h="p", price=50000, compare=90000, ben=("Uno largo", "Dos largo", "Tres largo"), imgs=3, cod=True):
    return {"handle": h, "short": h.upper(), "title": h, "price": price, "compare": compare, "available": True,
            "images": ["x"] * imgs, "benefits": list(ben), "intro": "", "cod": cod, "ship_co": True}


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


def test_no_repite_productos_recientes():
    ps = [prod(f"p{i}") for i in range(10)]
    hist = {"p0": "2026-11-29", "p1": "2026-11-28"}
    chosen = daily.pick_products(ps, 7, date(2026, 11, 30), hist)
    assert {"p0", "p1"}.isdisjoint(p["handle"] for p in chosen)


def test_plantillas_variadas_segun_producto():
    used = []
    for p in [prod(), prod(), prod(ben=(), imgs=1), prod()]:
        used.append(daily.reel_kind(p, used))
    assert len(set(used)) == 4


def test_galeria_solo_con_varias_fotos():
    assert daily.reel_kind(prod(ben=(), imgs=1, compare=0), ["pregunta"]) == "pregunta"


def _queue(tmp_path, monkeypatch, slot):
    monkeypatch.setattr(daily, "QUEUE", tmp_path / "q.json")
    it = {"id": "a", "date": "2026-11-29", "kind": "reel", "file": "f.mp4", "caption": "c", "slot": slot.isoformat(),
          "status": "aprobado", "instagram": {}, "facebook": {}, "title": "t"}
    daily.save_queue([it])
    calls = []
    monkeypatch.setattr(publish, "publish_instagram", lambda i: (calls.append(i["id"]), i.update(instagram={"status": "publicado"})))
    return calls


def test_publica_a_su_hora_y_no_antes(tmp_path, monkeypatch):
    slot = datetime(2026, 11, 29, 12, 15, tzinfo=TZ)
    calls = _queue(tmp_path, monkeypatch, slot)
    publish.due(slot - timedelta(minutes=5))
    assert calls == []
    publish.due(slot + timedelta(minutes=3))
    assert calls == ["a"] and daily.load_queue()[0]["status"] == "publicado"


def test_muy_tarde_queda_vencido(tmp_path, monkeypatch):
    slot = datetime(2026, 11, 29, 12, 15, tzinfo=TZ)
    calls = _queue(tmp_path, monkeypatch, slot)
    publish.due(slot + timedelta(hours=5))
    assert calls == [] and daily.load_queue()[0]["instagram"]["status"] == "vencido"


def test_pendiente_nunca_se_publica(tmp_path, monkeypatch):
    slot = datetime(2026, 11, 29, 12, 15, tzinfo=TZ)
    calls = _queue(tmp_path, monkeypatch, slot)
    q = daily.load_queue()
    q[0]["status"] = "pendiente"
    daily.save_queue(q)
    publish.due(slot + timedelta(minutes=3))
    assert calls == []
