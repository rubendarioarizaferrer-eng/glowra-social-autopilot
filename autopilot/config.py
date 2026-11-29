"""Configuración del piloto automático de redes de Glowra."""
import os
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
COLA = ROOT / "cola"
LOGS = ROOT / "logs"
FONDOS = DATA / "fondos"
FOTOS = DATA / "fotos"
CATALOG = DATA / "catalog.json"
QUEUE = DATA / "queue.json"
HISTORY = DATA / "history.json"
for d in (DATA, COLA, LOGS, FONDOS, FOTOS):
    d.mkdir(parents=True, exist_ok=True)


def _load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_env()

STORE = "https://glowraoficial.myshopify.com"
TZ = ZoneInfo("America/Bogota")

# Horas pico en Colombia (12:00 a 14:00 y 18:00 a 22:00)
REEL_SLOTS = ["12:15", "13:45", "18:30", "21:15"]
POST_SLOTS = ["13:00", "19:30", "20:30"]

# Cuántos días sin repetir un producto (19 productos en tienda, 7 piezas al día)
NO_REPEAT_DAYS = 2

# Si el Mac estuvo dormido, una pieza de Instagram aún se publica hasta este retraso; después queda vencida.
MAX_LATE_MIN = 90

COMPOSIO_API_KEY = os.environ.get("COMPOSIO_API_KEY", "")
COMPOSIO_USER_ID = os.environ.get("COMPOSIO_USER_ID", "")
IG_ACCOUNT = os.environ.get("COMPOSIO_IG_ACCOUNT", "")  # connected_account_id (ca_...)
FB_ACCOUNT = os.environ.get("COMPOSIO_FB_ACCOUNT", "")
IG_USER_ID = os.environ.get("IG_USER_ID", "40737775525807548")  # @glowra.latam
FB_PAGE_ID = os.environ.get("FB_PAGE_ID", "1391965167324505")  # Glowraoficial

COMFY_DIR = Path.home() / "ComfyUI"
COMFY_API = "http://127.0.0.1:8188"
