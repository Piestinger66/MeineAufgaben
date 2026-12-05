"""Erzeugt das Programmsymbol (einmalig): blaues abgerundetes Quadrat mit weißem Haken.

Aufruf aus dem Ordner backend:  uv run --with pillow python ../tools/make_icon.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

TARGET = Path(__file__).resolve().parents[1] / "backend" / "meineaufgaben" / "assets"
SIZE = 256


def draw_icon() -> Image.Image:
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((8, 8, SIZE - 8, SIZE - 8), radius=48, fill=(37, 99, 235, 255))
    draw.line([(64, 132), (110, 178), (194, 86)], fill="white", width=28, joint="curve")
    return image


if __name__ == "__main__":
    TARGET.mkdir(parents=True, exist_ok=True)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    draw_icon().save(TARGET / "meineaufgaben.ico", sizes=sizes)
    print(f"Symbol geschrieben: {TARGET / 'meineaufgaben.ico'}")
