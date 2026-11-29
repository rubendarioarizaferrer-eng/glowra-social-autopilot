"""uv run python -m autopilot <auto|generar|aprobar|rechazar|publicar|estado|cuentas> [IDs]"""
import subprocess
import sys
from datetime import datetime

from .config import TZ


def main(argv):
    cmd, args = (argv[0], argv[1:]) if argv else ("estado", [])
    if cmd == "generar":
        from .daily import generate
        page = generate()
        print(page)
        subprocess.run(["osascript", "-e", 'display notification "Revisa y aprueba la tanda de hoy" with title "Glowra: tanda lista"'])
        subprocess.run(["open", str(page)])
    elif cmd == "aprobar":
        from .publish import approve
        approve(args or None)
    elif cmd == "rechazar":
        from .publish import reject
        reject(args)
    elif cmd == "auto":
        # lo que corre launchd cada 15 min: genera la tanda del día (desde las 6:00 Bogotá) y publica lo que toque
        from .daily import load_queue
        now = datetime.now(TZ)
        if now.hour >= 6 and not any(it["date"] == now.date().isoformat() for it in load_queue()):
            main(["generar"])
        from .config import COMPOSIO_API_KEY
        if COMPOSIO_API_KEY:
            from .publish import due
            due()
    elif cmd == "publicar":
        from .publish import due
        due()
    elif cmd == "cuentas":
        from .publish import client
        for a in client().connected_accounts.list(toolkit_slugs=["instagram", "facebook"]).items:
            print(a.toolkit.slug, a.id, a.status, getattr(a, "user_id", ""))
    elif cmd == "estado":
        from .daily import load_queue
        today = datetime.now(TZ).date().isoformat()
        for it in load_queue():
            if it["date"] >= today:
                hora = datetime.fromisoformat(it["slot"]).strftime("%d/%m %H:%M")
                print(f"{it['id']:16} {it['kind']:5} {hora}  {it['status']:10} IG:{it['instagram'].get('status', '-'):10} "
                      f"FB:{it['facebook'].get('status', '-'):10} {it['title']}")
    else:
        print(__doc__)


main(sys.argv[1:])
