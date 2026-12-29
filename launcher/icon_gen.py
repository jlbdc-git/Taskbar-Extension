"""Generate a crisp multi-resolution Windows .ico icon for AI Agents Launcher."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw


def generate_check_icon(output_path: str | Path) -> Path:
    """Generate the small white checkmark used by themed checkbox indicators."""
    scale = 8
    side = 14 * scale
    img = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    points = [(3 * scale, 7.6 * scale), (5.8 * scale, 10.4 * scale), (11.4 * scale, 4.2 * scale)]
    draw.line(points, fill=(255, 255, 255, 255), width=int(1.9 * scale), joint="curve")
    radius = int(0.95 * scale)
    for x, y in points:
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(255, 255, 255, 255))
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.resize((14, 14), Image.Resampling.LANCZOS).save(out, format="PNG")
    return out


def generate_icon(output_path: str | Path) -> Path:
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Rounded dark-blue gradient-inspired squircle background
    draw.rounded_rectangle(
        (16, 16, size - 16, size - 16),
        radius=56,
        fill=(28, 35, 48, 255),
        outline=(79, 140, 255, 255),
        width=8,
    )

    # 2x2 launcher grid representing centralized AI agents
    pad = 64
    gap = 20
    tile = (size - 2 * pad - gap) // 2
    colors = [
        (79, 140, 255, 255),   # bright blue
        (124, 92, 255, 255),   # violet
        (45, 212, 191, 255),   # teal
        (248, 250, 252, 235),  # crisp white
    ]
    idx = 0
    for r in range(2):
        for c in range(2):
            x0 = pad + c * (tile + gap)
            y0 = pad + r * (tile + gap)
            draw.rounded_rectangle(
                (x0, y0, x0 + tile, y0 + tile),
                radius=16,
                fill=colors[idx],
            )
            idx += 1

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(
        out,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    return out


if __name__ == "__main__":
    assets_dir = Path(__file__).resolve().parent.parent / "assets"
    generated = generate_icon(assets_dir / "app_icon.ico")
    check_icon = generate_check_icon(assets_dir / "check_white.png")
    print(f"Generated {generated.name}")
    print(f"Generated {check_icon.name}")
