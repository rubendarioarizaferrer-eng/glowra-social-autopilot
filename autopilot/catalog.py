"""Catálogo público de la tienda: sitemap de productos + /products/<handle>.js (products.json está limitado)."""
import html
import json
import re
import time
from pathlib import Path

import requests

from .config import CATALOG, FOTOS, STORE

UA = {"User-Agent": "Mozilla/5.0 (Macintosh) glowra-social-autopilot"}


def _get(url, tries=4):
    for i in range(tries):
        r = requests.get(url, headers=UA, timeout=30)
        if r.status_code == 429:
            time.sleep(15 * (i + 1))
            continue
        r.raise_for_status()
        return r
    r.raise_for_status()


def refresh():
    """Descarga el catálogo. Si falla, se queda con el de la última vez."""
    try:
        root = _get(f"{STORE}/sitemap.xml").text
        sm = [html.unescape(u) for u in re.findall(r"<loc>([^<]*sitemap_products_1\.xml[^<]*)</loc>", root)
              if "/es-mx/" not in u]
        urls = []
        for s in sm:
            urls += re.findall(r"<loc>([^<]*/products/[^<]+)</loc>", _get(s).text)
        products = []
        for u in dict.fromkeys(urls):
            products.append(_get(u + ".js").json())
            time.sleep(0.5)
        if products:
            CATALOG.write_text(json.dumps(products, ensure_ascii=False))
    except Exception as e:  # noqa: BLE001
        print(f"aviso: no se pudo actualizar el catálogo ({e}); uso la copia guardada")
    return load()


def load():
    return [normalize(p) for p in json.loads(CATALOG.read_text())] if CATALOG.exists() else []


def _text(desc_html):
    t = re.sub(r"<br\s*/?>|</p>|</li>|</h\d>", "\n", desc_html or "")
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    return [re.sub(r"\s+", " ", ln).strip() for ln in t.split("\n") if ln.strip()]


EMOJI = re.compile(r"^[☀-➿\U0001F300-\U0001FAFF⭐✅✔]")


LOGISTICS = ("envío", "envio", "pag", "pedido", "whatsapp", "pack", "oferta", "garantía", "retract", "$", "unidad",
             "lleva", "compra", "descuento", "carrito", "black friday", "contraentrega", "despach")


def _benefit(raw):
    """Una viñeta de la ficha convertida en beneficio corto, o None si es logística/precio o no cabe."""
    s = EMOJI.sub("", raw).strip(" :-•✔️").rstrip(".")
    if any(k in s.lower() for k in LOGISTICS) or "×" in s or re.match(r"^\d{1,2}\s", s):
        return None
    if len(s) > 48 and ":" in s:
        s = s.split(":")[0].strip()
    return s if 8 <= len(s) <= 48 else None


def normalize(p):
    lines = _text(p.get("description"))
    li = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<li[^>]*>(.*?)</li>", p.get("description") or "", re.S)]
    benefits = []
    for raw in [ln for ln in lines if EMOJI.match(ln)] + [re.sub(r"\s+", " ", x) for x in li]:
        b = _benefit(raw)
        if b and b not in benefits:
            benefits.append(b)
    full = " ".join(lines).lower()
    short = re.split(r"\s[–—-]\s|\(", p["title"])[0].strip()
    return {
        "handle": p["handle"],
        "title": p["title"],
        "short": short,
        "price": p["price"] / 100,
        "compare": (p.get("compare_at_price") or 0) / 100,
        "available": p.get("available", True),
        "images": ["https:" + i if i.startswith("//") else i for i in p.get("images", [])],
        "benefits": benefits[:4],
        "intro": next((ln for ln in lines if len(ln) > 40 and not EMOJI.match(ln)), ""),
        "cod": any(k in full for k in ("pagas al recibir", "pagas cuando lo recibes", "contraentrega", "contra entrega")),
        "ship_co": "toda colombia" in full,
        "url": f"{STORE}/products/{p['handle']}",
    }


def photo(product, i=0):
    """Foto i del producto, cacheada en disco."""
    imgs = product["images"]
    if not imgs:
        return None
    url = imgs[i % len(imgs)]
    path = FOTOS / f"{product['handle']}_{i % len(imgs)}.jpg"
    if not path.exists():
        path.write_bytes(_get(url).content)
    return Path(path)


def money(v):
    return "$" + f"{v:,.0f}".replace(",", ".")
