"""Publicación vía Composio: Facebook se programa en Facebook al aprobar; Instagram se publica a su hora (tarea cada 15 min)."""
import json
from datetime import datetime, timedelta

from .config import (COMPOSIO_API_KEY, COMPOSIO_USER_ID, FB_ACCOUNT, FB_PAGE_ID, IG_ACCOUNT, IG_USER_ID, LOGS,
                     MAX_LATE_MIN, TZ)
from .daily import load_queue, save_queue

_client = None


def client():
    global _client
    if _client is None:
        if not COMPOSIO_API_KEY:
            raise SystemExit("Falta COMPOSIO_API_KEY en .env (ver README)")
        from composio import Composio
        _client = Composio(api_key=COMPOSIO_API_KEY)
    return _client


def run(slug, args, account):
    r = client().tools.execute(slug, args, connected_account_id=account or None, user_id=COMPOSIO_USER_ID or None,
                               dangerously_skip_version_check=True)
    data = r if isinstance(r, dict) else r.model_dump()
    with open(LOGS / "publicaciones.log", "a") as f:
        f.write(json.dumps({"t": datetime.now(TZ).isoformat(), "slug": slug, "ok": data.get("successful"),
                            "error": data.get("error"), "data": data.get("data")}, ensure_ascii=False, default=str) + "\n")
    if not data.get("successful"):
        raise RuntimeError(f"{slug}: {data.get('error')}")
    return data.get("data") or {}


def schedule_facebook(it):
    """Programa la pieza en la página de Facebook (Facebook la publica aunque el Mac esté apagado)."""
    when = int(datetime.fromisoformat(it["slot"]).timestamp())
    if when < datetime.now(TZ).timestamp() + 15 * 60:  # Facebook exige al menos 10 min de margen
        when = int(datetime.now(TZ).timestamp() + 20 * 60)
    if it["kind"] == "reel":
        d = run("FACEBOOK_PUBLISH_PAGE_REEL", {"page_id": FB_PAGE_ID, "video": it["file"], "description": it["caption"],
                                                "video_state": "SCHEDULED", "scheduled_publish_time": when}, FB_ACCOUNT)
    else:
        d = run("FACEBOOK_CREATE_PHOTO_POST", {"page_id": FB_PAGE_ID, "photo": it["file"], "message": it["caption"],
                                                "published": False, "scheduled_publish_time": when}, FB_ACCOUNT)
    it["facebook"] = {"status": "programado", "at": when, "id": d.get("id") or d.get("post_id") or d.get("video_id")}


def publish_instagram(it):
    args = {"ig_user_id": IG_USER_ID, "caption": it["caption"]}
    if it["kind"] == "reel":
        args |= {"video_file": it["file"], "media_type": "REELS", "share_to_feed": True}
    else:
        args |= {"image_file": it["file"]}
    cid = run("INSTAGRAM_POST_IG_USER_MEDIA", args, IG_ACCOUNT).get("id")
    d = run("INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH", {"ig_user_id": IG_USER_ID, "creation_id": cid, "max_wait_seconds": 300},
            IG_ACCOUNT)
    it["instagram"] = {"status": "publicado", "id": d.get("id"), "at": datetime.now(TZ).isoformat()}


def approve(ids=None, day=None):
    q = load_queue()
    day = day or datetime.now(TZ).date().isoformat()
    n = 0
    for it in q:
        if it["status"] != "pendiente" or (ids and it["id"] not in ids) or (not ids and it["date"] != day):
            continue
        it["status"] = "aprobado"
        try:
            schedule_facebook(it)
        except Exception as e:  # noqa: BLE001
            it["facebook"] = {"status": "error", "error": str(e)[:300]}
        n += 1
        save_queue(q)
    print(f"{n} piezas aprobadas")
    return n


def reject(ids):
    q = load_queue()
    for it in q:
        if it["id"] in ids and it["status"] in ("pendiente", "aprobado"):
            it["status"] = "rechazado"
    save_queue(q)


def due(now=None):
    """Publica en Instagram lo aprobado cuya hora llegó. Lo que lleva demasiado retraso queda vencido."""
    now = now or datetime.now(TZ)
    q = load_queue()
    for it in q:
        if it["status"] != "aprobado" or it["instagram"].get("status") in ("publicado", "vencido"):
            continue
        slot = datetime.fromisoformat(it["slot"])
        if slot > now:
            continue
        if now - slot > timedelta(minutes=MAX_LATE_MIN):
            it["instagram"] = {"status": "vencido"}
        else:
            try:
                publish_instagram(it)
            except Exception as e:  # noqa: BLE001
                tries = it["instagram"].get("tries", 0) + 1
                it["instagram"] = {"status": "error" if tries >= 3 else "reintentar", "tries": tries, "error": str(e)[:300]}
        save_queue(q)
    for it in q:
        if it["status"] == "aprobado" and it["instagram"].get("status") in ("publicado", "vencido", "error"):
            it["status"] = "publicado" if it["instagram"]["status"] == "publicado" else "incompleto"
    save_queue(q)
