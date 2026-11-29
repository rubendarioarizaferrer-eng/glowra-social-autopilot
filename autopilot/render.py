"""Reels 9:16 (MP4 con música) y publicaciones 4:5 (JPEG) a partir de un producto del catálogo."""
import random
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageStat

from .catalog import money, photo
from .config import DATA

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
BOLD, DEMI, MED, HEAVY = "ExtraBold", "SemiBold", "Medium", "ExtraBold"
PLUM, CREAM, GOLD, COPPER, WHITE = "#3a1f3a", "#fdf5ee", "#d8b07a", "#c8694b", "#ffffff"
FPS, FADE = 30, 0.45
MUSIC = DATA / "musica"


def font(size, idx=BOLD):
    from PIL import ImageFont
    return ImageFont.truetype(str(FONTS / f"Montserrat-{idx}.ttf"), size)


def _ffmpeg():
    import shutil
    exe = shutil.which("ffmpeg")
    if not exe:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    return exe


class Canvas:
    def __init__(self, bg_path, w, h):
        self.w, self.h = w, h
        im = ImageOps.fit(Image.open(bg_path).convert("RGB"), (w, h), Image.LANCZOS)
        self.dark = ImageStat.Stat(im.convert("L")).mean[0] < 120
        veil = Image.new("RGB", (w, h), "black" if self.dark else CREAM)
        self.im = Image.blend(im, veil, 0.25 if self.dark else 0.2)
        self.d = ImageDraw.Draw(self.im)
        self.ink = WHITE if self.dark else PLUM
        self.accent = GOLD if self.dark else COPPER
        self.soft = CREAM if self.dark else "#6b4a5e"

    def wrap(self, text, size, idx, max_w, max_lines=3):
        """Parte el texto en líneas que caben; reduce la letra si no cabe en max_lines."""
        while size > 28:
            f = font(size, idx)
            lines, cur = [], ""
            for word in text.split():
                t = (cur + " " + word).strip()
                if self.d.textlength(t, font=f) <= max_w:
                    cur = t
                else:
                    lines.append(cur)
                    cur = word
            lines.append(cur)
            if len(lines) <= max_lines and all(self.d.textlength(ln, font=f) <= max_w for ln in lines):
                return lines, f
            size -= 6
        return [text], font(size, idx)

    def text(self, y, text, size, idx=HEAVY, fill=None, max_lines=3, margin=90):
        lines, f = self.wrap(text, size, idx, self.w - 2 * margin, max_lines)
        for ln in lines:
            w = self.d.textlength(ln, font=f)
            self.d.text(((self.w - w) / 2, y), ln, font=f, fill=fill or self.ink)
            y += f.size * 1.2
        return y

    def pill(self, y, text, size=52, fill=None, color=WHITE, idx=DEMI):
        lines, f = self.wrap(text, size, idx, self.w - 260, 1)
        s = lines[0]
        w = self.d.textlength(s, font=f)
        h = f.size + 34
        self.d.rounded_rectangle(((self.w - w) / 2 - 42, y, (self.w + w) / 2 + 42, y + h), h // 2, fill=fill or self.accent)
        self.d.text(((self.w - w) / 2, y + 11), s, font=f, fill=color)
        return y + h

    def card(self, img_path, box_w, box_h, cy, radius=44):
        p = Image.open(img_path).convert("RGB")
        p.thumbnail((box_w, box_h), Image.LANCZOS)
        x, y = (self.w - p.width) // 2, int(cy - p.height / 2)
        sh = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(sh).rounded_rectangle((x + 8, y + 26, x + p.width + 8, y + p.height + 26), radius, fill=120)
        self.im.paste(Image.new("RGB", (self.w, self.h), "#1e0f1a"), (0, 0), sh.filter(ImageFilter.GaussianBlur(36)))
        m = Image.new("L", p.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, *p.size), radius, fill=255)
        self.im.paste(p, (x, y), m)
        return y, y + p.height

    def price(self, y, product, big=180):
        # panel translúcido detrás del precio para que se lea sobre cualquier fondo
        h = big * (1.35 + (0.6 if product["compare"] > product["price"] else 0))
        w = self.d.textlength(money(product["price"]), font=font(big, HEAVY)) + 120
        panel = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(panel).rounded_rectangle(((self.w - w) / 2, y - 20, (self.w + w) / 2, y + h), 40,
                                                fill=(20, 10, 18, 120) if self.dark else (253, 245, 238, 190))
        self.im.paste(Image.alpha_composite(self.im.convert("RGBA"), panel).convert("RGB"))
        self.d = ImageDraw.Draw(self.im)
        if product["compare"] > product["price"]:
            f = font(int(big * 0.42), MED)
            s = "Antes " + money(product["compare"])
            w = self.d.textlength(s, font=f)
            self.d.text(((self.w - w) / 2, y), s, font=f, fill=self.soft)
            self.d.line(((self.w - w) / 2 - 8, y + f.size * 0.68, (self.w + w) / 2 + 8, y + f.size * 0.68), fill=self.accent, width=7)
            y += f.size * 1.4
        return self.text(y, money(product["price"]), big, HEAVY, fill=self.accent, max_lines=1)


def footer(c, product, y):
    if product["cod"]:
        y = c.pill(y, "Pagas al recibir", 54) + 30
    if product["ship_co"]:
        y = c.text(y, "Envío a toda Colombia", 54, DEMI, fill=c.soft, max_lines=1) + 10
    c.text(c.h - 190, "GLOWRA", 62, HEAVY, fill=c.accent, max_lines=1)


# ---------- escenas de reel (1080x1920) ----------
RW, RH = 1080, 1920


def s_hook(bg, lines):
    c = Canvas(bg, RW, RH)
    y = 640
    for i, (t, size) in enumerate(lines):
        y = c.text(y, t, size, HEAVY if i != 2 else DEMI, fill=c.accent if i == 0 else None) + 20
    return c.im


def s_photo(bg, product, i, title, pill_text=None):
    c = Canvas(bg, RW, RH)
    y = c.text(150, title, 100, HEAVY, max_lines=2)
    c.card(photo(product, i), 820, 980, max(1040, y + 520))
    if pill_text:
        c.pill(1600, pill_text, 50, fill=PLUM if not c.dark else COPPER, color=CREAM)
    return c.im


def s_list(bg, product, title, items, i=0):
    c = Canvas(bg, RW, RH)
    y = c.text(180, title, 92, HEAVY, max_lines=2)
    c.card(photo(product, i), 560, 560, y + 340)
    y = y + 680
    for it in items[:3]:
        y = c.pill(y, it, 48, fill=PLUM if not c.dark else COPPER, color=CREAM) + 26
    return c.im


def s_price(bg, product):
    c = Canvas(bg, RW, RH)
    y = c.text(360, product["short"], 108, HEAVY, max_lines=2) + 90
    y = c.price(y, product, 190) + 120
    footer(c, product, y)
    return c.im


def reel_scenes(kind, product, bgs):
    b = lambda k: bgs[k % len(bgs)]  # noqa: E731
    ben = product["benefits"]
    off = product["compare"] > product["price"]
    pct = round((product["compare"] - product["price"]) / product["compare"] * 100) if off else 0
    if kind == "razones" and len(ben) >= 3:
        return [
            (s_hook(b(0), [("3 razones para probar", 72), (product["short"], 120)]), 2.6),
            (s_photo(b(1), product, 0, "1. " + ben[0]), 2.8),
            (s_photo(b(1), product, 1, "2. " + ben[1]), 2.8),
            (s_photo(b(1), product, 2, "3. " + ben[2]), 2.8),
            (s_price(b(0), product), 3.8),
        ]
    if kind == "galeria" and len(product["images"]) >= 2:
        scenes = [(s_photo(b(0), product, i, product["short"] if i == 0 else "", ben[i] if i < len(ben) else None), 2.6)
                  for i in range(min(4, len(product["images"])))]
        return scenes + [(s_price(b(1), product), 3.8)]
    if kind == "pregunta":
        return [
            (s_hook(b(0), [("¿Ya lo conoces?", 80), (product["short"], 120)]), 2.6),
            (s_photo(b(1), product, 0, product["short"], ben[0] if ben else None), 3.2),
            (s_list(b(1), product, "Lo que te va a gustar", ben, 1) if ben else s_photo(b(1), product, 1, product["short"]), 3.6),
            (s_price(b(0), product), 3.8),
        ]
    # "oferta" (por defecto)
    hook = [(f"{pct}% de descuento" if pct >= 10 else "Nuevo en Glowra", 84), (product["short"], 120)]
    return [
        (s_hook(b(0), hook), 2.6),
        (s_photo(b(1), product, 0, product["short"], ben[0] if ben else None), 3.2),
        (s_list(b(1), product, "Por qué te va a encantar", ben, 0) if ben else s_photo(b(1), product, 1, product["short"]), 3.6),
        (s_price(b(0), product), 4.0),
    ]


def _music(rng):
    tracks = sorted(MUSIC.glob("*.mp3"))
    return rng.choice(tracks) if tracks else None


def render_reel(kind, product, bgs, out: Path, rng=random):
    scenes = reel_scenes(kind, product, bgs)
    with tempfile.TemporaryDirectory() as tmp:
        clips = []
        for i, (im, dur) in enumerate(scenes):
            png, mp4 = Path(tmp) / f"{i}.png", Path(tmp) / f"{i}.mp4"
            im.save(png)
            n = int(dur * FPS)
            z = f"1+0.06*on/{n}" if i % 2 == 0 else f"1.06-0.06*on/{n}"
            subprocess.run([_ffmpeg(), "-y", "-loglevel", "error", "-loop", "1", "-i", str(png), "-vf",
                            f"scale=2160:3840,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={RW}x{RH}:fps={FPS},format=yuv420p",
                            "-frames:v", str(n), "-c:v", "libx264", "-crf", "19", str(mp4)], check=True)
            clips.append((mp4, dur))
        inputs, chain, prev, off = [], [], "[0:v]", 0.0
        for c, _ in clips:
            inputs += ["-i", str(c)]
        for i in range(1, len(clips)):
            off += clips[i - 1][1] - FADE
            chain.append(f"{prev}[{i}:v]xfade=transition=fade:duration={FADE}:offset={off:.2f}[v{i}]")
            prev = f"[v{i}]"
        total = sum(d for _, d in clips) - FADE * (len(clips) - 1)
        music = _music(rng)
        args = [_ffmpeg(), "-y", "-loglevel", "error", *inputs]
        fc = ";".join(chain) if chain else "[0:v]null[v0]"
        vmap = prev if chain else "[v0]"
        if music:
            args += ["-stream_loop", "-1", "-i", str(music)]
            fc += f";[{len(clips)}:a]atrim=0:{total:.2f},afade=t=in:d=0.3,afade=t=out:st={total - 1.5:.2f}:d=1.5,loudnorm=I=-14:TP=-1.5[a]"
            args += ["-filter_complex", fc, "-map", vmap, "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
        else:
            args += ["-filter_complex", fc, "-map", vmap]
        args += ["-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-t", f"{total:.2f}", str(out)]
        subprocess.run(args, check=True)
    return out, total


# ---------- publicaciones (1080x1350, JPEG) ----------
PW, PH = 1080, 1350


def render_post(kind, product, bg, out: Path):
    c = Canvas(bg, PW, PH)
    ben = product["benefits"]
    if kind == "beneficios" and ben:
        y = c.text(90, product["short"], 80, HEAVY, max_lines=2)
        c.card(photo(product, 0), 520, 430, y + 250)
        y += 520
        for it in ben[:3]:
            y = c.pill(y, it, 42, fill=PLUM if not c.dark else COPPER, color=CREAM) + 22
        c.price(max(y + 10, 1130), product, 90)
    elif kind == "oferta" and product["compare"] > product["price"]:
        pct = round((product["compare"] - product["price"]) / product["compare"] * 100)
        c.pill(90, f"{pct}% de descuento", 60)
        y = c.text(230, product["short"], 76, HEAVY, max_lines=2)
        c.card(photo(product, 0), 560, 460, y + 270)
        y = c.price(y + 540, product, 130) + 20
        if product["cod"]:
            c.pill(y, "Pagas al recibir", 44)
    else:  # "producto"
        y = c.text(80, product["short"], 86, HEAVY, max_lines=2)
        c.card(photo(product, 0), 760, 700, y + 400)
        c.price(y + 790, product, 110)
    c.im.save(out, "JPEG", quality=92)
    return out


REEL_KINDS = ["oferta", "razones", "galeria", "pregunta"]
POST_KINDS = ["producto", "beneficios", "oferta"]
