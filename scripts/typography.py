"""Measure and render the bundled OFL typefaces as vector glyph outlines."""

from functools import lru_cache
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont


class Face:
    def __init__(self, path: Path, **location):
        font = TTFont(path)
        self.glyphs = font.getGlyphSet(location=location or None)
        self.characters = font.getBestCmap()
        self.units = font["head"].unitsPerEm

    @lru_cache(maxsize=256)
    def glyph(self, character):
        name = self.characters.get(ord(character), self.characters[ord("?")])
        glyph = self.glyphs[name]
        pen = SVGPathPen(self.glyphs)
        glyph.draw(pen)
        return pen.getCommands(), glyph.width

    def width(self, text, size, tracking=0):
        return sum(self.glyph(c)[1] for c in text) * size / self.units + max(0, len(text) - 1) * tracking

    def wrap(self, text, size, width, tracking=0):
        lines = []
        for paragraph in text.splitlines():
            line = ""
            for word in paragraph.split():
                if line and self.width(f"{line} {word}", size, tracking) > width:
                    lines.append(line)
                    line = ""
                line = f"{line} {word}" if line else word
            lines.append(line)
        return lines


def load_faces(root):
    fonts = root / "assets" / "fonts"
    sans = fonts / "BricolageGrotesque.ttf"
    return {
        "display": Face(sans, opsz=48, wdth=100, wght=800),
        "bold": Face(sans, opsz=18, wdth=100, wght=710),
        "body": Face(sans, opsz=14, wdth=100, wght=485),
        "mono": Face(fonts / "DMMono.ttf"),
    }
