"""uv run python -m autopilot <nube|plan|muestra|fondos> [AAAA-MM-DD]

nube     (lo usa la tarea en la nube) genera las piezas que tocan ahora, las aloja y escribe manifest.json
prueba   como nube pero con la primera pieza del día, para probar el entorno (no publica nada)
plan     muestra el plan de un día (productos, plantillas, horas)
muestra  renderiza todas las piezas de un día en media/<fecha>/ para verlas (no publica nada)
fondos   (en el Mac) genera 2 fondos nuevos con FLUX en el ComfyUI local; luego súbelos con git push
"""
import json
import sys
from datetime import date, datetime

from . import daily
from .config import ROOT, TZ


def main(argv):
    cmd = argv[0] if argv else "plan"
    day = date.fromisoformat(argv[1]) if len(argv) > 1 else daily.today()
    if cmd in ("nube", "prueba"):
        now = datetime.now(TZ)
        items = daily.plan(now.date(), daily.load_products())
        items = items[:1] if cmd == "prueba" else daily.due(items, now)
        manifest = []
        if items:
            from .hosting import publish_files
            files = [daily.render_item(it, now.date()) for it in items]
            urls = publish_files(files)
            for it, f in zip(items, files):
                manifest.append({"id": it["id"], "kind": it["kind"], "product": it["product"]["short"],
                                 "slot": it["slot"].isoformat(), "url": urls[str(f)],
                                 "mime": "video/mp4" if it["kind"] == "reel" else "image/jpeg",
                                 "caption": it["caption"]})
        (ROOT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
        print(json.dumps(manifest, ensure_ascii=False, indent=1) if manifest else "[] nada que publicar en esta hora")
    elif cmd == "plan":
        for it in daily.plan(day, daily.load_products(refresh=False)):
            print(f"{it['slot']:%H:%M}  {it['id']:16} {it['variant']:10} {it['product']['short']}")
    elif cmd == "muestra":
        for it in daily.plan(day, daily.load_products()):
            print(daily.render_item(it, day))
    elif cmd == "fondos":
        from .flux import new_backgrounds
        for f in new_backgrounds(2):
            print(f)
    else:
        print(__doc__)


main(sys.argv[1:])
