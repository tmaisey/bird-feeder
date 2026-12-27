"""Checks on the images, README and one-file HTML write-up."""

import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parent.parent
PAGE = ROOT / "docs" / "how-it-was-built.html"


def test_fn010_cad_snapshots():
    for name in ("cad-sheet", "cad-exploded"):
        assert min(Image.open(ROOT / "renders" / f"{name}.png").size) >= 1000


def test_fn011_garden_render():
    for name in ("garden-hero", "garden-detail"):
        im = Image.open(ROOT / "renders" / f"{name}.jpg")
        assert min(im.size) >= 1000


def test_fn012_html_is_one_self_contained_file():
    html = PAGE.read_text()
    sources = re.findall(r'<img[^>]*\ssrc="([^"]{0,30})', html)
    assert len(sources) >= 5
    assert all(s.startswith("data:image/") for s in sources)
    assert all('alt="' in tag for tag in re.findall(r"<img[^>]*>", html))
    assert not re.search(r'<link[^>]+href="http|<script[^>]+src=|@import|url\(["\']?http', html)
    assert "{{" not in html


def test_fn012_readme_links_resolve():
    text = (ROOT / "README.md").read_text()
    links = re.findall(r"\]\((?!http)([^)#]+)\)", text)
    assert len(links) >= 4
    for link in links:
        assert (ROOT / link).exists(), link
