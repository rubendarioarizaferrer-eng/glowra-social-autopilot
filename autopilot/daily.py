"""Tanda diaria: elige productos, genera 4 reels + 3 publicaciones, las pone en la cola como pendientes y arma la página de revisión."""
import html
import json
import random
from datetime import date, datetime, timedelta

from . import catalog, flux, render
from .catalog import money
from .config import COLA, HISTORY, NO_REPEAT_DAYS, POST_SLOTS, QUEUE, REEL_SLOTS, TZ

HASHTAGS = "#glowra #belleza #cuidadopersonal #colombia #pagasalrecibir"


def load_queue():
    return json.loads(QUEUE.read_text()) if QUEUE.exists() else []


def save_queue(q):
    tmp = QUEUE.with_suffix(".tmp")
    tmp.write_text(json.dumps(q, ensure_ascii=False, indent=1))
    tmp.replace(QUEUE)


def _history():
    return json.loads(HISTORY.read_text()) if HISTORY.exists() else {}


def pick_products(products, n, day, history):
    """Los menos usados recientemente; evita repetir los de los últimos NO_REPEAT_DAYS días si hay alternativas."""
    avail = [p for p in products if p["available"] and p["images"]]
    cutoff = (day - timedelta(days=NO_REPEAT_DAYS)).isoformat()
    fresh = [p for p in avail if history.get(p["handle"], "") < cutoff]
    pool = fresh if len(fresh) >= n else avail
    random.shuffle(pool)
    pool.sort(key=lambda p: history.get(p["handle"], ""))
    return (pool * n)[:n]


def reel_kind(p, used):
    """La plantilla que el producto puede llenar, prefiriendo las que aún no salieron hoy."""
    fits = {"razones": len(p["benefits"]) >= 3, "galeria": len(p["images"]) >= 3,
            "pregunta": True, "oferta": p["compare"] > p["price"]}
    options = [k for k in render.REEL_KINDS if fits[k]] or ["pregunta"]
    return min(options, key=lambda k: (used.count(k), render.REEL_KINDS.index(k)))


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


def slot_iso(day, hhmm):
    h, m = map(int, hhmm.split(":"))
    return datetime(day.year, day.month, day.day, h, m, tzinfo=TZ).isoformat()


def generate(day: date | None = None, new_bgs=2):
    day = day or datetime.now(TZ).date()
    q = load_queue()
    if any(it["date"] == day.isoformat() for it in q):
        print(f"ya hay una tanda para {day}; nada que hacer")
        return review_page(day)
    products = catalog.refresh()
    if not products:
        raise SystemExit("catálogo vacío: no puedo generar")
    flux.new_backgrounds(new_bgs)
    bgs = flux.library()
    if not bgs:
        raise SystemExit("no hay fondos en data/fondos")
    hist = _history()
    chosen = pick_products(products, len(REEL_SLOTS) + len(POST_SLOTS), day, hist)
    folder = COLA / day.isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    items = []
    used = []
    for i, (slot, p) in enumerate(zip(REEL_SLOTS, chosen)):
        kind = reel_kind(p, used)
        used.append(kind)
        out = folder / f"reel{i + 1}_{p['handle'][:40]}.mp4"
        render.render_reel(kind, p, random.sample(bgs, min(2, len(bgs))), out)
        items.append(_item(day, "reel", kind, p, out, slot))
    for i, (slot, p) in enumerate(zip(POST_SLOTS, chosen[len(REEL_SLOTS):])):
        fits = {"producto": True, "beneficios": len(p["benefits"]) >= 2, "oferta": p["compare"] > p["price"]}
        kind = min([k for k in render.POST_KINDS if fits[k]],
                   key=lambda k: (used.count(k), render.POST_KINDS.index(k)))
        used.append(kind)
        out = folder / f"post{i + 1}_{p['handle'][:40]}.jpg"
        render.render_post(kind, p, random.choice(bgs), out)
        items.append(_item(day, "post", kind, p, out, slot))
    for p in chosen:
        hist[p["handle"]] = day.isoformat()
    HISTORY.write_text(json.dumps(hist, ensure_ascii=False, indent=1))
    save_queue(q + items)
    return review_page(day)


def _item(day, kind, variant, p, out, slot):
    return {
        "id": f"{day:%Y%m%d}-{out.stem.split('_')[0]}",
        "date": day.isoformat(), "kind": kind, "variant": variant,
        "product": p["handle"], "title": p["short"], "file": str(out),
        "caption": caption(p), "slot": slot_iso(day, slot),
        "status": "pendiente", "instagram": {}, "facebook": {},
    }


def review_page(day):
    items = [it for it in load_queue() if it["date"] == day.isoformat()]
    cards = []
    for it in items:
        rel = it["file"].split(f"/{day.isoformat()}/")[-1]
        media = (f'<video src="{rel}" controls playsinline preload="metadata"></video>' if it["kind"] == "reel"
                 else f'<img src="{rel}" alt="">')
        hora = datetime.fromisoformat(it["slot"]).strftime("%H:%M")
        cards.append(f'<article class="{it["status"]}"><div class="m">{media}</div><div class="t">'
                     f'<b>{it["id"]}</b> · {it["kind"]} ({it["variant"]}) · {hora} Bogotá · <i>{it["status"]}</i>'
                     f'<pre>{html.escape(it["caption"])}</pre></div></article>')
    page = COLA / day.isoformat() / "revision.html"
    page.write_text(f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Glowra · tanda {day}</title>
<style>body{{font:15px -apple-system,sans-serif;background:#f6f1ec;color:#2b1a26;margin:24px}}
h1{{font-size:22px}}code{{background:#fff;padding:2px 6px;border-radius:4px}}
section{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:18px}}
article{{background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 1px 4px #0002}}
article.rechazado{{opacity:.4}} .m video,.m img{{width:100%;display:block;background:#000}}
.t{{padding:12px}} pre{{white-space:pre-wrap;font:13px -apple-system,sans-serif;color:#555}}</style>
<h1>Tanda del {day}: {len(items)} piezas para Instagram y Facebook</h1>
<p>Aprobar todo: <code>cd ~/glowra-social-autopilot && uv run python -m autopilot aprobar</code><br>
Quitar una pieza: <code>uv run python -m autopilot rechazar ID</code> · Estado: <code>uv run python -m autopilot estado</code></p>
<section>{''.join(cards)}</section>""")
    return page
