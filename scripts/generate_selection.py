from pathlib import Path
from PIL import Image, ImageDraw


WIDTH = 24
HEIGHT = 48
GREEN = (0, 170, 0, 255)
TRANSPARENT = (0, 0, 0, 0)

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "theme" / "selection"

OUTPUT.mkdir(parents=True, exist_ok=True)

normal = Image.new("RGBA", (WIDTH, HEIGHT), TRANSPARENT)
normal.save(OUTPUT / "normal_w.png", optimize=True)

selected = Image.new("RGBA", (WIDTH, HEIGHT), TRANSPARENT)
draw = ImageDraw.Draw(selected)

pattern = [
    "10000",
    "11000",
    "01100",
    "00110",
    "01100",
    "11000",
    "10000",
]

PIXEL_SIZE = 3
OFFSET_X = 5
OFFSET_Y = 13

for y, row in enumerate(pattern):
    for x, pixel in enumerate(row):
        if pixel == "1":
            px = OFFSET_X + x * PIXEL_SIZE
            py = OFFSET_Y + y * PIXEL_SIZE

            draw.rectangle(
                (
                    px,
                    py,
                    px + PIXEL_SIZE - 1,
                    py + PIXEL_SIZE - 1,
                ),
                fill=GREEN,
            )

selected.save(OUTPUT / "selected_w.png", optimize=True)

print("Selection images generated successfully.")