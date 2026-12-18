"""Genera los iconos de la PWA: manzana con flor, en la paleta de Blancanieves."""

import math
from pathlib import Path

from PIL import Image, ImageDraw

DESTINO = Path(__file__).resolve().parent / "iconos"
DESTINO.mkdir(exist_ok=True)

ROSA = (255, 77, 121, 255)
DORADO = (252, 211, 77, 255)
MALVA = (132, 96, 112, 255)
NOCHE = (21, 26, 45, 255)
CREMA = (245, 230, 234, 255)
MENTA = (110, 231, 183, 255)

ESCALA = 1024
CENTRO = ESCALA / 2


def dibujar(margen: float) -> Image.Image:
    """Manzana de perfil suave, hoja menta y flor rosa, todo dentro del círculo."""
    imagen = Image.new("RGBA", (ESCALA, ESCALA), (0, 0, 0, 0))
    dibujo = ImageDraw.Draw(imagen, "RGBA")
    radio = ESCALA * (0.5 - margen)
    alto = radio * 1.02
    arriba = ESCALA * 0.56 - alto

    dibujo.ellipse((0, 0, ESCALA, ESCALA), fill=NOCHE)
    for capa in range(7, 0, -1):
        h = capa * 4
        dibujo.ellipse((CENTRO - radio - h, arriba - h, CENTRO - 2 + h, arriba + alto * 2 + h),
                       fill=CREMA)
        dibujo.ellipse((CENTRO + 2 - h, arriba - h, CENTRO + radio + h, arriba + alto * 2 + h),
                       fill=CREMA)
    dibujo.ellipse((CENTRO - radio * 0.72, arriba + alto * 0.35,
                    CENTRO - radio * 0.18, arriba + alto * 1.05), fill=(255, 255, 255, 55))

    dibujo.line((CENTRO, arriba + 6, CENTRO, arriba - radio * 0.22), fill=MALVA, width=int(radio * 0.08))
    dibujo.polygon([(CENTRO + 4, arriba - radio * 0.10),
                    (CENTRO + radio * 0.42, arriba - radio * 0.30),
                    (CENTRO + radio * 0.20, arriba + radio * 0.02)], fill=MENTA)

    flor = radio * 0.3
    for angulo in range(0, 360, 72):
        dx = math.cos(math.radians(angulo)) * flor * 0.6
        dy = math.sin(math.radians(angulo)) * flor * 0.6
        dibujo.ellipse((CENTRO + dx - flor * 0.47, arriba + alto + dy - flor * 0.47,
                        CENTRO + dx + flor * 0.47, arriba + alto + dy + flor * 0.47), fill=ROSA)
    dibujo.ellipse((CENTRO - flor * 0.32, arriba + alto - flor * 0.32,
                    CENTRO + flor * 0.32, arriba + alto + flor * 0.32), fill=DORADO)
    return imagen


def guardar(margen: float, nombre: str, tamano: int) -> None:
    dibujar(margen).resize((tamano, tamano), Image.LANCZOS).save(DESTINO / nombre, "PNG")


for medida in (192, 512):
    guardar(0.16, f"icono-{medida}.png", medida)
guardar(0.26, "icono-maskable-512.png", 512)
guardar(0.10, "apple-touch-icon.png", 180)
guardar(0.06, "favicon.png", 64)

marca = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
ImageDraw.Draw(marca).ellipse((4, 4, 28, 28), fill=ROSA)
marca.save(DESTINO / "favicon.ico", "ICO", sizes=[(32, 32), (16, 16)])

print("listo")
