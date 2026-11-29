"""Aloja los archivos de la ejecución en una rama propia del repo público y devuelve URLs de jsDelivr fijadas al commit.

Instagram y Facebook descargan el vídeo/imagen desde una URL pública; jsDelivr la sirve con el tipo correcto (video/mp4, image/jpeg).
La rama claude/media se reescribe en cada ejecución con un solo commit, así el repo no crece con los vídeos.
"""
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import requests

from .config import ROOT

BRANCH = "claude/media"


def _git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def repo_slug():
    url = _git("remote", "get-url", "origin", cwd=ROOT)
    m = re.search(r"github\.com[/:]([^/]+/[^/.]+)", url)
    if not m:
        raise RuntimeError(f"no reconozco el remoto de GitHub: {url}")
    return m.group(1)


def publish_files(files):
    origin = _git("remote", "get-url", "origin", cwd=ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _git("init", "-q", cwd=tmp)
        _git("config", "user.name", "glowra-autopilot", cwd=tmp)
        _git("config", "user.email", "autopilot@users.noreply.github.com", cwd=tmp)
        for f in files:
            shutil.copy(f, tmp / Path(f).name)
        _git("add", "-A", cwd=tmp)
        _git("commit", "-qm", "media", cwd=tmp)
        sha = _git("rev-parse", "HEAD", cwd=tmp)
        subprocess.run(["git", "push", "-q", "--force", origin, f"HEAD:refs/heads/{BRANCH}"], cwd=tmp, check=True)
    slug = repo_slug()
    urls = {}
    for f in files:
        name = Path(f).name
        url = f"https://cdn.jsdelivr.net/gh/{slug}@{sha}/{name}"
        # Calienta la caché de jsDelivr si la red lo permite. En la nube de Claude el proxy bloquea jsDelivr,
        # pero quien descarga la URL es Meta, no este entorno, así que un fallo aquí no es un error.
        try:
            for _ in range(5):
                if requests.head(url, timeout=20, allow_redirects=True).status_code == 200:
                    break
                time.sleep(5)
        except requests.RequestException:
            pass
        urls[str(f)] = url
    return urls
