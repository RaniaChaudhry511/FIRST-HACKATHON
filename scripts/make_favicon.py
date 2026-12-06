from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


SIZE = 64
SCALE = 4
LARGE_SIZE = SIZE * SCALE


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    output_path = root / "assets" / "favicon.png"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    shield_points = [
        (128, 12),
        (218, 42),
        (208, 137),
        (128, 244),
        (48, 137),
        (38, 42),
    ]
    mask = Image.new("L", (LARGE_SIZE, LARGE_SIZE), 0)
    ImageDraw.Draw(mask).polygon(shield_points, fill=255)

    gradient = Image.new("RGBA", (LARGE_SIZE, LARGE_SIZE), (0, 0, 0, 0))
    pixels = gradient.load()
    for y in range(LARGE_SIZE):
        for x in range(LARGE_SIZE):
            ratio = (x + y) / (2 * (LARGE_SIZE - 1))
            pixels[x, y] = (
                round(249 + (124 - 249) * ratio),
                round(158 + (58 - 158) * ratio),
                round(195 + (237 - 195) * ratio),
                255,
            )

    icon = Image.new("RGBA", (LARGE_SIZE, LARGE_SIZE), (0, 0, 0, 0))
    icon.paste(gradient, (0, 0), mask)
    draw = ImageDraw.Draw(icon)
    draw.line(shield_points + [shield_points[0]], fill=(255, 255, 255, 180), width=5, joint="curve")
    font = ImageFont.truetype("arialbd.ttf", 136)
    draw.text((LARGE_SIZE // 2, LARGE_SIZE // 2 + 3), "S", font=font, fill="white", anchor="mm")

    icon.resize((SIZE, SIZE), Image.Resampling.LANCZOS).save(output_path)
    print(f"Generated {output_path}")


if __name__ == "__main__":
    main()
