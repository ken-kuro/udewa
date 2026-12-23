#!/usr/bin/env python3
"""Draws the shortcut icons as white PNGs for the face to tint.

Watch Face Format takes bitmap images, so the line glyphs are rendered here
with headless Chrome. Rerun after changing a glyph.
"""
import pathlib
import subprocess
import tempfile

from udewa_apps import APPS

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = pathlib.Path(__file__).resolve().parent.parent / "face" / "src" / "main" / "res" / "drawable-nodpi"
SIZE = 96
GLYPHS = {f'ic_{key}': shape for key, (_, _, shape) in APPS.items()}

with tempfile.TemporaryDirectory() as tmp:
    for name, glyph in GLYPHS.items():
        page = pathlib.Path(tmp) / f"{name}.html"
        page.write_text(
            f'<body style="margin:0;background:transparent"><svg width="{SIZE}" height="{SIZE}" viewBox="0 0 24 24" '
            f'fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{glyph}</svg>')
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                        f"--window-size={SIZE},{SIZE}", f"--screenshot={OUT / (name + '.png')}", page.as_uri()],
                       check=True, capture_output=True)
        print(OUT / f"{name}.png")
