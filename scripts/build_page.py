"""Builds the one-file HTML write-up by embedding every image into the template.

Usage: uv run python scripts/build_page.py
"""

import base64
import io
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
WIDE = {"garden-wide": 2200, "cad-sheet": 2000}


def embed(match):
    """Returns an image from renders/ as a compact JPEG data URI."""
    name = match[1]
    path = next((ROOT / "renders").glob(f"{name}.*"))
    image = Image.open(path).convert("RGB")
    width = min(image.width, WIDE.get(name, 1300))
    image = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
    data = io.BytesIO()
    image.save(data, "JPEG", quality=84, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(data.getvalue()).decode()


def main():
    """Writes docs/how-it-was-built.html."""
    html = (ROOT / "docs" / "page.template.html").read_text()
    out = ROOT / "docs" / "how-it-was-built.html"
    out.write_text(re.sub(r"\{\{img:([\w-]+)\}\}", embed, html))
    print(f"{out}: {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
