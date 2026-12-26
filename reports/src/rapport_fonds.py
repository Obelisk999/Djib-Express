"""Fonds pleine page du rapport (couverture et pages de partie).

Photos de Djibouti déjà utilisées par le site (licences Creative Commons, crédits en fin de rapport),
recadrées en A4 et recolorées en violet nuit. À relancer seulement si l'on change la palette :
    python reports/src/rapport_fonds.py
"""
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

ROOT = Path(__file__).resolve().parents[2]
PHOTOS = ROOT / "backend" / "static" / "images" / "dj"
OUT = ROOT / "reports" / "assets" / "rapport"
W, H = 1240, 1754                       # A4 à 150 points par pouce
NUIT, VIOLET, CLAIR = (21, 17, 58), (91, 43, 224), (214, 205, 255)


def voile(haut, milieu, bas, debut, fin):
    """Masque vertical : opacité du violet nuit en haut, au milieu et en bas de la page."""
    m = Image.new("L", (1, H))
    for y in range(H):
        t = y / (H - 1)
        if t < debut:
            o = haut + (milieu - haut) * t / debut
        else:
            o = milieu + (bas - milieu) * min(1, (t - debut) / (fin - debut))
        m.putpixel((0, y), int(255 * o))
    return m.resize((W, H))


def fond(photo, sortie, centre, haut, milieu, bas, debut=0.4, fin=0.65):
    im = Image.open(PHOTOS / f"{photo}.webp").convert("L")
    im = ImageOps.fit(ImageOps.autocontrast(im), (W, H), Image.Resampling.LANCZOS, centering=centre)
    im = ImageOps.colorize(ImageEnhance.Contrast(im).enhance(1.1), NUIT, CLAIR, mid=VIOLET)
    im = Image.composite(Image.new("RGB", (W, H), NUIT), im, voile(haut, milieu, bas, debut, fin))
    im.save(OUT / f"{sortie}.jpg", quality=82, optimize=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fond("aerial", "couverture", (0.55, 0.5), 1.0, 0.1, 1.0, 0.27, 0.5)
    for nom, cx in (("palace", 0.3), ("assal", 0.5), ("abbe", 0.5), ("abbe_tukul", 0.5), ("aerial", 0.75), ("menelik", 0.35)):
        fond(nom, f"partie_{nom}", (cx, 0.5), 0.35, 0.30, 0.94)
