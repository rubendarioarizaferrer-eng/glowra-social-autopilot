# Glowra: piloto automático de redes

Publica cada día **4 reels + 3 publicaciones** de productos de la tienda en **Instagram (@glowra.latam)** y en la
**página de Facebook Glowraoficial**, en horas pico de Colombia, sin revisión y sin depender del Mac: lo hace una
tarea programada de Claude Code en la nube con la conexión de Composio.

| Hora Bogotá | Pieza |
|---|---|
| 12:15 | Reel 1 |
| 13:15 | Reel 2 + Publicación 1 |
| 18:15 | Reel 3 |
| 19:15 | Publicación 2 |
| 20:15 | Publicación 3 |
| 21:15 | Reel 4 |

## Cómo funciona
1. La tarea en la nube corre a las hh:15 de Bogotá de esas 6 horas (cron `15 17,18,23,0,1,2 * * *` en UTC).
2. `uv run python -m autopilot nube` lee el catálogo público de la tienda, arma el **plan del día** (siempre el mismo
   para la misma fecha: 7 productos en rotación, sin repetir de un día al siguiente), renderiza solo las piezas de esa
   hora y las sube a la rama `claude/media` de este repo. jsDelivr las sirve como `video/mp4` / `image/jpeg`.
3. El agente publica cada pieza con Composio: Instagram (contenedor + publicar) y Facebook (reel o foto).

Fondos: biblioteca en `data/fondos/`. Para añadir fondos nuevos con FLUX (en el Mac, con ComfyUI):
`uv run python -m autopilot fondos && git add data/fondos && git commit -m "fondos" && git push`.

## Comandos
```
uv run python -m autopilot plan [AAAA-MM-DD]     # qué sale ese día y a qué hora
uv run python -m autopilot muestra [AAAA-MM-DD]  # renderiza el día en media/ para verlo (no publica)
uv run python -m autopilot prueba                # renderiza y aloja la primera pieza (no publica)
uv run pytest -q
```

## Notas
- Textos solo con datos de la ficha (precio, precio anterior, viñetas; "pagas al recibir" solo si la ficha lo dice).
- Música: pistas CC0 de Freesound en `data/musica/` (créditos en los `.attribution.txt`). Fuente Montserrat (OFL).
- TikTok no está incluido: sin app auditada solo permite vídeos privados.
