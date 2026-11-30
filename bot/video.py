"""Reels de diciembre: la frase en grande con luces navideñas que titilan y música decembrina propia."""
import math
import random
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import imagen as I
import musica

W, H, FPS = 1080, 1920, 30
COLORES_LUCES = [(230, 57, 70), (233, 180, 76), (120, 200, 110), (246, 235, 211), (90, 160, 230)]


def _base(config):
    d = config["diseno"]
    img = Image.new("RGB", (W * I.ESCALA, H * I.ESCALA))
    I._fondo(img, d)
    draw = ImageDraw.Draw(img)
    I._etiqueta(draw, d, "SUENA A DICIEMBRE", W * I.ESCALA, 250 * I.ESCALA)
    return img.resize((W, H), Image.LANCZOS)


def _luces():
    """Posiciones de dos guirnaldas colgando arriba."""
    puntos = []
    for fila, (y0, comba) in enumerate(((60, 70), (150, 45))):
        n = 13 if fila == 0 else 11
        for i in range(n):
            u = (i + 0.5) / n
            x = int(u * W)
            y = int(y0 + comba * math.sin(math.pi * u))
            puntos.append((x, y, COLORES_LUCES[(i + fila * 2) % len(COLORES_LUCES)], random.random() * 6.28))
    return puntos


def _dibujar_luces(capa, puntos, t, pulso):
    draw = ImageDraw.Draw(capa)
    # el cable
    for fila in (puntos[:13], puntos[13:]):
        draw.line([(0, fila[0][1] - 20)] + [(x, y - 14) for x, y, _, _ in fila] + [(W, fila[-1][1] - 20)],
                  fill=(20, 40, 30, 255), width=3)
    brillo = Image.new("RGBA", capa.size, (0, 0, 0, 0))
    db = ImageDraw.Draw(brillo)
    for x, y, c, fase in puntos:
        on = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 5 + fase)) * (0.7 + 0.3 * pulso)
        r = 26
        db.ellipse((x - r, y - r, x + r, y + r), fill=c + (int(150 * on),))
        draw.rectangle((x - 5, y - 20, x + 5, y - 11), fill=(60, 70, 60, 255))
        cc = tuple(int(v * (0.45 + 0.55 * on)) for v in c)
        draw.ellipse((x - 10, y - 12, x + 10, y + 16), fill=cc + (255,))
    capa.alpha_composite(brillo.filter(ImageFilter.GaussianBlur(14)))
    return capa


def crear_reel(ruta_post, config, ruta_mp4, variante=None, estilo=None):
    """Crea el video MP4 (1080x1920, ~20 s) a partir de la imagen de la publicación."""
    ruta_mp4 = Path(ruta_mp4)
    ruta_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "musica.wav"
        estilo = estilo or config.get("estilo_musica", "chucu")
        if estilo == "variado":
            estilo = random.choice(musica.ESTILOS)
        dur = musica.componer(wav, estilo=estilo, variante=variante)
        base = _base(config)
        post = Image.open(ruta_post).convert("RGB")
        ancho = 940
        post = post.resize((ancho, int(post.height * ancho / post.width)), Image.LANCZOS)
        sombra = Image.new("RGBA", (post.width + 60, post.height + 60), (0, 0, 0, 0))
        ImageDraw.Draw(sombra).rounded_rectangle((30, 40, post.width + 30, post.height + 40), 20,
                                                 fill=(0, 0, 0, 110))
        sombra = sombra.filter(ImageFilter.GaussianBlur(16))
        puntos = _luces()
        cy = 400 + post.height // 2
        beat = 60 / musica.BPM[estilo]
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(wav),
               "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
               "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-shortest", "-movflags", "+faststart",
               str(ruta_mp4)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for k in range(int(dur * FPS)):
            t = k / FPS
            pulso = math.exp(-((t % beat) / beat) * 4)  # golpecito en cada tiempo
            entrada = min(1, t / 0.6)
            escala = (0.92 + 0.08 * (1 - (1 - entrada) ** 3)) * (1 + 0.012 * pulso)
            frame = base.copy().convert("RGBA")
            frame = _dibujar_luces(frame, puntos, t, pulso)
            pw, ph = int(post.width * escala), int(post.height * escala)
            p = post.resize((pw, ph), Image.BILINEAR)
            s = sombra.resize((pw + 60, ph + 60), Image.BILINEAR)
            x, y = (W - pw) // 2, cy - ph // 2
            frame.alpha_composite(s, (x - 30, y - 30))
            frame.paste(p, (x, y))
            proc.stdin.write(frame.convert("RGB").tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg no pudo crear el video")
    return ruta_mp4
