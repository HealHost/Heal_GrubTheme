from pathlib import Path
from PIL import Image, ImageDraw

WIDTH = 1000
HEIGHT = 260

BACKGROUND = (0, 0, 0, 140)      # negro semitransparente
BORDER = (255, 255, 255, 35)     # borde muy suave
RADIUS = 18
BORDER_WIDTH = 2

root = Path(__file__).resolve().parent.parent
output = root / "theme" / "menu_box.png"

img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

draw.rounded_rectangle(
    (0, 0, WIDTH - 1, HEIGHT - 1),
    radius=RADIUS,
    fill=BACKGROUND,
    outline=BORDER,
    width=BORDER_WIDTH,
)

img.save(output, optimize=True)
print(f"Generated: {output}")