"""Small primitives shared by the standalone SVG components."""

from base64 import b64encode
from functools import lru_cache
from html import escape
from math import ceil
from pathlib import Path
from urllib.parse import quote


def n(value):
    return f"{value:.6f}".rstrip("0").rstrip(".") or "0"


def at(**attributes):
    return "".join(
        f' {key.rstrip("_").replace("_", "-")}="{escape(str(value), quote=True)}"'
        for key, value in attributes.items() if value is not None
    )


def rect(x, y, w, h, fill, radius=0, **attrs):
    return f"<rect{at(x=x,y=y,width=w,height=h,rx=radius,fill=fill,**attrs)}/>"


def circle(x, y, r, fill, **attrs):
    return f"<circle{at(cx=x,cy=y,r=r,fill=fill,**attrs)}/>"


def path(d, fill="none", stroke=None, stroke_width=None, **attrs):
    return f"<path{at(d=d,fill=fill,stroke=stroke,stroke_width=stroke_width,**attrs)}/>"


def group(content, **attrs):
    return f"<g{at(**attrs)}>{content}</g>"


def star(x, y, size, fill):
    return path("M0 -10 Q2 -2 10 0 Q2 2 0 10 Q-2 2 -10 0 Q-2 -2 0 -10Z", fill,
                transform=f"translate({x} {y}) scale({size / 10})")


@lru_cache(maxsize=96)
def data_uri(file: Path):
    if file.suffix == ".svg":
        return "data:image/svg+xml," + quote(file.read_text(encoding="utf-8"), safe="")
    mime = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg"}[file.suffix]
    return f"data:{mime};base64," + b64encode(file.read_bytes()).decode("ascii")


class Tile:
    def __init__(self, ctx, height):
        self.ctx = ctx
        self.width = ctx.width
        self.height = ceil(height)
        self.parts = []
        self.defs = {}

    def add(self, *parts):
        self.parts.extend(parts)

    def text(self, x, y, value, size, face="body", fill=None, tracking=0, align="left"):
        if not value:
            return
        font = self.ctx.faces[face]
        scale = size / font.units
        width = font.width(value, size, tracking)
        offset = {"left": 0, "right": width, "center": width / 2}[align]
        cursor = x - offset
        glyphs = []
        for character in value:
            outline, advance = font.glyph(character)
            if outline:
                key = f"g-{face}-{ord(character):x}"
                self.defs.setdefault(key, path(outline, None, id=key))
                transform = f"translate({n(cursor)} 0) scale({n(scale)} {n(-scale)})"
                glyphs.append(f'<use href="#{key}" transform="{transform}"/>')
            cursor += advance * scale + tracking
        self.add(group("".join(glyphs), fill=fill or self.ctx.t["ink"],
                       transform=f"translate(0 {n(y)})"))

    def lines(self, x, y, value, size, width, leading, face="body", fill=None):
        lines = self.ctx.faces[face].wrap(value, size, width)
        for index, line in enumerate(lines):
            self.text(x, y + index * leading, line, size, face, fill)
        return y + len(lines) * leading

    def paper(self, color="paper", dotted=False, palette=None):
        t = self.ctx.t
        frame = palette or t
        radius = self.ctx.tokens["shape"]["card"]
        self.add(rect(1, 1, self.width - 2, self.height - 2, frame[color], radius,
                      stroke=frame["line"], stroke_width=self.ctx.tokens["shape"]["border"]))
        if dotted:
            self.defs["dots"] = ('<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">'
                                 + circle(2, 2, 1, frame["dot"], opacity=".35") + "</pattern>")
            self.add(rect(2, 2, self.width - 4, self.height - 4, "url(#dots)", radius))

    def image(self, file, x, y, width, height, radius):
        clip = f"clip-{len(self.defs)}"
        self.defs[clip] = f'<clipPath id="{clip}">' + rect(x, y, width, height, "white", radius) + "</clipPath>"
        self.add(f"<image{at(x=x,y=y,width=width,height=height,href=data_uri(file),clip_path=f'url(#{clip})',preserveAspectRatio='xMidYMid meet')}/>")

    def finish(self, title):
        body = "".join(self.parts)
        motion = self.ctx.tokens["motion"]
        animations = {
            "float": f"""
                svg:not(:target) .float {{ animation: float {motion['float']} ease-in-out infinite; }}
                @keyframes float {{ 50% {{ transform: translateY(-5px); }} }}
            """,
            "cursor": f"""
                svg:not(:target) .cursor {{ animation: blink {motion['blink']} step-end infinite; }}
                @keyframes blink {{ 50% {{ opacity: .18; }} }}
            """,
            "sweep": f"""
                svg:not(:target) .sweep {{ animation: sweep {motion['sweep']} linear infinite; }}
                @keyframes sweep {{
                    0%, 18% {{ opacity: 0; transform: translateY(0); }}
                    26%, 73% {{ opacity: .46; }}
                    82%, 100% {{ opacity: 0; transform: translateY(105px); }}
                }}
            """,
            "flight": f"""
                @supports (offset-path: path("M0 0L1 1")) {{
                    svg:not(:target) .flight {{
                        transform: none;
                        offset-path: var(--route);
                        offset-anchor: 0 0;
                        offset-rotate: auto 36deg;
                        animation: flight {motion['travel']} linear infinite;
                    }}
                }}
                @keyframes flight {{
                    0% {{ offset-distance: 0%; opacity: 0; }}
                    8%, 86% {{ opacity: 1; }}
                    96%, 100% {{ offset-distance: 100%; opacity: 0; }}
                }}
            """,
        }
        style = "\n".join(rule.strip() for name, rule in animations.items() if f'class="{name}"' in body)
        if style:
            style = "@media (prefers-reduced-motion: no-preference) {" + style + "}"
        definitions = "".join(self.defs.values())
        return (f'<svg xmlns="http://www.w3.org/2000/svg" id="still" role="img"'
                f' width="{self.width}" height="{self.height}" viewBox="0 0 {self.width} {self.height}">'
                f'<title>{escape(title)}</title><defs>{definitions}</defs>'
                + (f"<style>{style}</style>" if style else "") + body + "</svg>\n")
