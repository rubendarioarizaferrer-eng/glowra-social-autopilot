# Glowra: piloto automático de redes

Cada día genera **4 reels + 3 publicaciones** con productos de la tienda (rotando, sin repetir en 2 días), los deja
para revisión y, cuando los apruebas, los publica en **Instagram (@glowra.latam)** y en la **página de Facebook
Glowraoficial** en horas pico de Colombia.

| Hora Bogotá | Pieza |
|---|---|
| 12:15 · 13:45 · 18:30 · 21:15 | Reels |
| 13:00 · 19:30 · 20:30 | Publicaciones (imagen 4:5) |

## Cómo funciona
1. **06:00 Bogotá en adelante:** la tarea de launchd (cada 15 min) genera la tanda del día: catálogo público de la
   tienda, 2 fondos nuevos con FLUX.2 Klein en el ComfyUI local, vídeos con música CC0 y textos sacados de la ficha.
   Te avisa con una notificación y abre `cola/<fecha>/revision.html`.
2. **Tú revisas y apruebas:** `uv run python -m autopilot aprobar` (todo el día) o `rechazar ID` para quitar una pieza.
   Nada se publica sin aprobar.
3. **Facebook** queda programado en Facebook al aprobar (sale a su hora aunque el Mac esté apagado).
   **Instagram** se publica desde el Mac a su hora: el Mac debe estar encendido y despierto. Si una pieza lleva más de
   90 min de retraso, queda "vencida" en vez de publicarse a deshoras.

## Comandos
```
uv run python -m autopilot estado      # qué hay en cola y en qué estado
uv run python -m autopilot generar     # forzar la tanda de hoy
uv run python -m autopilot aprobar [ID ...]
uv run python -m autopilot rechazar ID ...
uv run python -m autopilot cuentas     # IDs de las cuentas conectadas en Composio
launchd/instalar.sh · launchd/desinstalar.sh
```

## Configuración (una vez)
`.env` (copia de `.env.example`): `COMPOSIO_API_KEY` nueva, y los IDs que muestra `autopilot cuentas`.

## Notas
- TikTok no está incluido: sin app auditada solo permite vídeos privados. Los reels de `cola/` sirven para subirlos a mano.
- Los textos solo usan datos de la ficha (precio, precio anterior, viñetas, pago al recibir si la ficha lo dice).
- Música: pistas CC0 de Freesound en `data/musica/` (créditos en los `.attribution.txt`).
- Registros: `logs/auto.log`, `logs/publicaciones.log`.
