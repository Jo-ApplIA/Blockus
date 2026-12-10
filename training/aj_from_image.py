"""aj_from_image.py — traduction d'une image en dessin .aj, 100 % local.

Deux usages (cf. docs/PLAN_ENTRAINEMENT_PIXELSMIND.md dans le dépôt Blockus) :

1. Runtime : une image jointe par l'élève (PixelsMind ou chat avec le moteur
   Blockus) est traduite en .aj AVANT l'appel — Blockus n'a pas de vision,
   il lit le TEXTE .aj (aucune image n'envoie de pixels au modèle).
2. Training : construction du dataset .aj à partir d'images libres de droits.

Pipeline : RGBA->RGB -> resize grille 32x32 -> quantification palette (24
couleurs) -> fond détecté (pourtour) et ignoré -> recadrage/réduction si le
budget de points est dépassé -> lignes relatives `[+dx x, +dy y] : [couleur]`
(compatibles aj_codec.py : curseur démarrant à (0,0), clamp géré côté codec).
"""
import base64
import binascii
import io
from collections import Counter

from PIL import Image

AJ_CANVAS_SIZE = 256
AJ_BLOCK_SIZE = 8
AJ_GRID = AJ_CANVAS_SIZE // AJ_BLOCK_SIZE  # 32
MAX_PALETTE = 24
FOND_TOLERANCE = 30  # somme des écarts RGB sous laquelle une cellule = fond


class AjImageError(ValueError):
    """Image illisible (corrompue, vide, ou aucun sujet détecté)."""


def _decode_rgb(image_bytes: bytes) -> Image.Image:
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.load()
    except Exception as e:
        raise AjImageError(f"Image illisible : {e}") from e
    img = img.convert("RGBA")
    fond = Image.new("RGBA", img.size, (255, 255, 255, 255))
    fond.alpha_composite(img)
    return fond.convert("RGB")


def _scan_cells(img: Image.Image, fond=None):
    """Renvoie ({(x, y): (r, g, b)} hors fond, couleur de fond détectée)."""
    w, h = img.size
    cells = {(x, y): img.getpixel((x, y)) for y in range(h) for x in range(w)}
    if fond is None:
        border = [c for (x, y), c in cells.items()
                  if x in (0, w - 1) or y in (0, h - 1)]
        fond = Counter(border).most_common(1)[0][0] if border else (255, 255, 255)

    def _d(c):
        return abs(c[0] - fond[0]) + abs(c[1] - fond[1]) + abs(c[2] - fond[2])

    return {p: c for p, c in cells.items() if _d(c) > FOND_TOLERANCE}, fond


def _emit(keep: dict) -> tuple:
    """Émet les lignes .aj relatives (curseur démarrant à (0,0))."""
    lines = []
    px = py = 0
    for (x, y) in sorted(keep, key=lambda p: (p[1], p[0])):
        r, g, b = keep[(x, y)][:3]
        col = r * 65536 + g * 256 + b
        dx = x * AJ_BLOCK_SIZE - px
        dy = y * AJ_BLOCK_SIZE - py
        px, py = x * AJ_BLOCK_SIZE, y * AJ_BLOCK_SIZE
        lines.append(f"[{'+' if dx >= 0 else ''}{dx}x, {'+' if dy >= 0 else ''}{dy}y] : [{col}]")
    return ("\n".join(lines) + "\n") if lines else "", len(lines)


def image_bytes_to_aj(image_bytes: bytes, max_points: int = 260) -> tuple:
    """Traduit une image (bytes) en texte .aj respectant max_points.

    Retourne (texte_aj, nombre_de_points). Lève AjImageError si l'image est
    illisible ou sans sujet détectable.
    """
    img = _decode_rgb(image_bytes)
    img = img.resize((AJ_GRID, AJ_GRID), Image.LANCZOS)
    img = img.quantize(colors=MAX_PALETTE, method=Image.Quantize.MEDIANCUT).convert("RGB")
    keep, _fond = _scan_cells(img)
    if not keep:
        raise AjImageError("Aucun sujet détecté (image unie ou vide ?).")
    if len(keep) > max_points:
        # Trop de points : recadrage sur le sujet + réduction progressive
        # jusqu'à tenir dans le budget (comme un dessin recentré dans le canvas).
        xs = [p[0] for p in keep]
        ys = [p[1] for p in keep]
        bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
        side = max(bx1 - bx0 + 1, by1 - by0 + 1)
        new_side = max(4, min(AJ_GRID, int(side * (max_points / len(keep)) ** 0.5)))
        keep2 = {}
        for _ in range(6):
            crop = img.crop((bx0, by0, bx1 + 1, by1 + 1))
            crop = crop.resize((new_side, new_side), Image.LANCZOS)
            keep2, _ = _scan_cells(crop)
            if keep2 and len(keep2) <= max_points:
                break
            if new_side <= 4:
                keep2 = {}
                break
            new_side = max(4, int(new_side * 0.85))
        if not keep2:
            raise AjImageError("Image trop dense pour le budget de points.")
        off = (AJ_GRID - new_side) // 2
        keep = {(x + off, y + off): c for (x, y), c in keep2.items()}
    return _emit(keep)


def image_b64_to_aj(image_base64: str, max_points: int = 260) -> tuple:
    """Traduit une image base64 (avec ou sans préfixe data:) en texte .aj."""
    raw = (image_base64 or "").strip()
    if raw.startswith("data:"):
        raw = raw.split(",", 1)[-1]
    try:
        image_bytes = base64.b64decode(raw, validate=False)
    except (binascii.Error, ValueError) as e:
        raise AjImageError(f"Base64 invalide : {e}") from e
    return image_bytes_to_aj(image_bytes, max_points=max_points)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage : python aj_from_image.py <image> [max_points]", file=sys.stderr)
        sys.exit(2)
    with open(sys.argv[1], "rb") as fh:
        _aj, _n = image_bytes_to_aj(fh.read(), max_points=int(sys.argv[2]) if len(sys.argv) > 2 else 260)
    print(_aj, end="")
    print(f"# {_n} points", file=sys.stderr)
