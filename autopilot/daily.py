"""Plan diario determinista: la misma fecha da siempre los mismos productos, plantillas, fondos y música.

Así cada ejecución en la nube puede reconstruir solo las piezas que le tocan, sin guardar estado entre ejecuciones.
"""
import random
from datetime import date, datetime, timedelta

from . import catalog, flux, render
from .catalog import money
from .config import POST_SLOTS, REEL_SLOTS, ROOT, TZ

HASHTAGS = "#glowra #belleza #cuidadopersonal #colombia #pagasalrecibir"
EPOCH = date(2026, 1, 1)
OUT = ROOT / "media"


def pick_products(products, n, day):
    """Rotación por fecha: n productos seguidos del catálogo; con 19 productos y 7 al día no se repiten en 2 días."""
    avail = sorted((p for p in products if p["available"] and p["images"]), key=lambda p: p["handle"])
    random.Random(7).shuffle(avail)  # orden fijo pero mezclado, para no juntar varias pulseras el mismo día
    if not avail:
        return []
    start = ((day - EPOCH).days * n) % len(avail)
    return [avail[(start + k) % len(avail)] for k in range(n)]


def reel_kind(p, used):
    """La plantilla que el producto puede llenar, prefiriendo las que aún no salieron hoy."""
    fits = {"razones": len(p["benefits"]) >= 3, "galeria": len(p["images"]) >= 3,
            "pregunta": True, "oferta": p["compare"] > p["price"]}
    options = [k for k in render.REEL_KINDS if fits[k]] or ["pregunta"]
    return min(options, key=lambda k: (used.count(k), render.REEL_KINDS.index(k)))


def post_kind(p, used):
    fits = {"producto": True, "beneficios": len(p["benefits"]) >= 2, "oferta": p["compare"] > p["price"]}
    return min([k for k in render.POST_KINDS if fits[k]], key=lambda k: (used.count(k), render.POST_KINDS.index(k)))


def caption(p):
    parts = [f"{p['short']} ✨"]
    if p["intro"]:
        parts.append(p["intro"][:220])
    if p["benefits"]:
        parts.append("\n".join("✔️ " + b for b in p["benefits"][:3]))
    price = f"💰 {money(p['price'])}"
    if p["compare"] > p["price"]:
        price += f" (antes {money(p['compare'])})"
    parts.append(price)
    extra = [s for s, ok in (("🚚 Envío a toda Colombia", p["ship_co"]), ("💵 Pagas al recibir", p["cod"])) if ok]
    if extra:
        parts.append("\n".join(extra))
    parts.append("👉 Pídelo en el link de la bio")
    parts.append(HASHTAGS)
    return "\n\n".join(parts)


def slot_dt(day, hhmm):
    h, m = map(int, hhmm.split(":"))
    return datetime(day.year, day.month, day.day, h, m, tzinfo=TZ)


def plan(day, products):
    chosen = pick_products(products, len(REEL_SLOTS) + len(POST_SLOTS), day)
    items, used_r, used_p = [], [], []
    for i, p in enumerate(chosen):
        if i < len(REEL_SLOTS):
            kind, variant, slot, n = "reel", reel_kind(p, used_r), REEL_SLOTS[i], i + 1
            used_r.append(variant)
        else:
            kind, slot, n = "post", POST_SLOTS[i - len(REEL_SLOTS)], i - len(REEL_SLOTS) + 1
            variant = post_kind(p, used_p)
            used_p.append(variant)
        items.append({"id": f"{day:%Y%m%d}-{kind}{n}", "kind": kind, "variant": variant, "product": p,
                      "slot": slot_dt(day, slot), "caption": caption(p)})
    return items


def render_item(it, day):
    rng = random.Random(it["id"])
    bgs = flux.library()
    folder = OUT / day.isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    if it["kind"] == "reel":
        out = folder / f"{it['id']}.mp4"
        render.render_reel(it["variant"], it["product"], rng.sample(bgs, min(2, len(bgs))), out, rng)
    else:
        out = folder / f"{it['id']}.jpg"
        render.render_post(it["variant"], it["product"], rng.choice(bgs), out)
    return out


def due(items, now, before=timedelta(minutes=10), after=timedelta(minutes=50)):
    """Piezas que le tocan a la ejecución de las hh:15: hora entre 50 min antes y 10 min después de ahora."""
    return [it for it in items if now - after < it["slot"] <= now + before]


def today():
    return datetime.now(TZ).date()


def load_products(refresh=True):
    return catalog.refresh() if refresh else catalog.load()
