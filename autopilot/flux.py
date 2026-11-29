"""Fondos sin texto con FLUX.2 Klein 4B en el ComfyUI local. Arranca ComfyUI si hace falta y lo apaga al terminar."""
import json
import random
import shutil
import subprocess
import time
import urllib.request
from datetime import date

from .config import COMFY_API, COMFY_DIR, FONDOS, LOGS

W, H = 768, 1344

PROMPTS = {
    "crema": "soft cream silk fabric with gentle folds, warm golden light, subtle rose gold reflections",
    "ciruela": "deep plum purple velvet with soft warm golden bokeh lights, luxury mood, copper glints",
    "rosa": "blush pink satin draped softly, pearl highlights, dreamy diffused daylight",
    "salvia": "pale sage green linen and smooth stones, calm spa mood, soft natural window light",
    "marmol": "white marble surface with soft gold veins, minimal luxury, gentle shadows",
    "durazno": "peach and apricot gradient paper backdrop with soft curved shadows, fresh summer light",
    "noche": "dark charcoal backdrop with soft spotlight and floating golden dust particles, elegant",
}
SUFFIX = ", beauty product photography backdrop, shallow depth of field, empty space in the center, no text, no words, no letters, no products, no people"


def _up():
    try:
        urllib.request.urlopen(COMFY_API + "/", timeout=2)
        return True
    except Exception:  # noqa: BLE001
        return False


def _workflow(prompt, seed, prefix):
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-4b-fp8.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "flux2"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["2", 0]}},
        "5": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": W, "height": H, "batch_size": 1}},
        "6": {"class_type": "Flux2Scheduler", "inputs": {"steps": 4, "width": W, "height": H}},
        "7": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "8": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "9": {"class_type": "BasicGuider", "inputs": {"model": ["1", 0], "conditioning": ["4", 0]}},
        "10": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["7", 0], "guider": ["9", 0], "sampler": ["8", 0], "sigmas": ["6", 0], "latent_image": ["5", 0]}},
        "11": {"class_type": "VAEDecode", "inputs": {"samples": ["10", 0], "vae": ["3", 0]}},
        "12": {"class_type": "SaveImage", "inputs": {"images": ["11", 0], "filename_prefix": prefix}},
    }


def _generate(prompt, seed, out):
    body = json.dumps({"prompt": _workflow(prompt, seed, out.stem)}).encode()
    req = urllib.request.Request(COMFY_API + "/prompt", body, {"Content-Type": "application/json"})
    pid = json.load(urllib.request.urlopen(req))["prompt_id"]
    deadline = time.time() + 600
    while time.time() < deadline:
        h = json.load(urllib.request.urlopen(f"{COMFY_API}/history/{pid}"))
        if pid in h:
            if h[pid]["status"].get("status_str") == "error":
                raise RuntimeError("ComfyUI: error generando fondo")
            img = next(iter(h[pid]["outputs"].values()))["images"][0]
            shutil.copy(COMFY_DIR / "output" / img["subfolder"] / img["filename"], out)
            return out
        time.sleep(3)
    raise TimeoutError("ComfyUI tardó demasiado")


def new_backgrounds(n=2):
    """Genera n fondos nuevos para la biblioteca. Si ComfyUI falla, sigue con los que ya hay."""
    started = None
    made = []
    try:
        if not _up():
            log = open(LOGS / "comfyui.log", "a")
            started = subprocess.Popen([str(COMFY_DIR / ".venv/bin/python"), "main.py", "--listen", "127.0.0.1", "--port", "8188"],
                                       cwd=COMFY_DIR, stdout=log, stderr=log)
            for _ in range(120):
                if _up():
                    break
                time.sleep(1)
        for name in random.sample(list(PROMPTS), n):
            seed = random.randint(1, 2**31)
            out = FONDOS / f"{name}_{date.today():%Y%m%d}_{seed}.png"
            made.append(_generate(PROMPTS[name] + SUFFIX, seed, out))
    except Exception as e:  # noqa: BLE001
        print(f"aviso: FLUX no generó fondos nuevos ({e}); uso la biblioteca")
    finally:
        if started:
            started.terminate()
            started.wait(timeout=30)
    return made


def library():
    return sorted(FONDOS.glob("*.png"))
