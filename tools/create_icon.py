"""Create the multi-resolution Windows icon from the supplied RTAI logo."""

from __future__ import annotations

from pathlib import Path

from PIL import Image


def main() -> int:
    source = Path("assets/branding/rtai.png")
    destination = Path("assets/branding/rtai.ico")
    image = Image.open(source).convert("RGBA")
    side = max(image.width, image.height)
    margin = max(20, side // 18)
    canvas = Image.new("RGBA", (side + margin * 2, side + margin * 2), "white")
    x = (canvas.width - image.width) // 2
    y = (canvas.height - image.height) // 2
    canvas.alpha_composite(image, (x, y))
    canvas.save(
        destination,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print(destination.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

