"""Configuración del piloto automático de redes de Glowra."""
import os
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LOGS = ROOT / "logs"
FONDOS = DATA / "fondos"
FOTOS = DATA / "fotos"
CATALOG = DATA / "catalog.json"
for d in (DATA, LOGS, FONDOS, FOTOS):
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

# Horas pico en Colombia (12:00 a 14:00 y 18:00 a 22:00). La tarea en la nube corre a las hh:15 de Bogotá:
# 12:15, 13:15, 18:15, 19:15, 20:15 y 21:15, y cada ejecución publica lo que cae en su hora.
REEL_SLOTS = ["12:15", "13:15", "18:15", "21:15"]
POST_SLOTS = ["13:15", "19:15", "20:15"]

IG_USER_ID = "40737775525807548"  # @glowra.latam
FB_PAGE_ID = "1391965167324505"  # página Glowraoficial

COMFY_DIR = Path.home() / "ComfyUI"
COMFY_API = "http://127.0.0.1:8188"
