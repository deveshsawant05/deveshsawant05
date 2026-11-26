"""Original vector drawings for the workstation and the trip-planner map."""

from .svgkit import circle, group, path, rect, star


def workstation(tile, x, y, scale):
    theme = tile.ctx.t
    t = tile.ctx.tokens["computer"]
    ink = t["outline"]
    pale = t["phosphor"]
    tile.defs["screen-clip"] = '<clipPath id="screen-clip">' + rect(71, 44, 118, 89, "white", 12) + '</clipPath>'
    tile.defs["screen-beam"] = (
        '<linearGradient id="screen-beam" x2="0" y2="100%">'
        f'<stop stop-color="{pale}" stop-opacity="0"/>'
        f'<stop offset=".72" stop-color="{pale}" stop-opacity=".4"/>'
        f'<stop offset="1" stop-color="{pale}" stop-opacity="0"/></linearGradient>'
    )
    parts = [
        path("M9 201 C45 195 214 189 255 208S222 229 110 226 5 217 9 201Z", theme["shadow"]),
        path("M77 152 H193 L201 187 H66Z", t["side"], ink, 2),
        path("M68 22 Q71 13 84 13 H203 Q223 17 231 33 L239 135 Q240 151 226 160 L203 169H69Z",
             t["side"], ink, 2),
        rect(48, 20, 167, 149, t["case"], 20, stroke=ink, stroke_width=2),
        rect(56, 28, 151, 127, t["light"], 15),
        rect(64, 37, 132, 103, t["bezel"], 15, stroke=ink, stroke_width=1.5),
        rect(71, 44, 118, 89, t["screen"], 12),
        path("M83 57H175 M83 61H175 M83 65H175 M83 69H175 M83 73H175 M83 77H175"
             " M83 81H175 M83 85H175 M83 89H175 M83 93H175 M83 97H175 M83 101H175"
             " M83 105H175 M83 109H175 M83 113H175 M83 117H175", stroke=pale, stroke_width=.45, opacity=".30"),
        group(rect(71, 29, 118, 23, "url(#screen-beam)", class_="sweep", opacity=0),
              clip_path="url(#screen-clip)"),
        path("M103 73L88 87L103 101 M154 73L169 87L154 101 M135 69L122 105",
             stroke=pale, stroke_width=4, stroke_linejoin="round", stroke_linecap="round"),
        circle(184, 151, 3.5, t["detail"]),
        path("M75 151h20 M102 151h12 M221 96l9-3 M221 102l9-3 M221 108l9-3 M221 114l9-3",
             stroke=t["detail"], stroke_width=1.7, stroke_linecap="round"),
        path("M77 177H186Q191 177 193 181L211 204Q213 211 203 215H52Q42 214 44 207L59 183Q65 177 77 177Z",
             t["side"], ink, 2),
        path("M68 179H185Q189 180 192 184L207 202Q209 207 201 207H54Q46 207 49 202L62 183Q64 180 68 179Z",
             t["light"], ink, 1.6),
        path("M71 186H185 M66 192H188 M61 199H193 M79 185l-5 14 M94 185l-4 14 M110 185l-3 7"
             " M126 185v7 M143 185l2 7 M160 185l3 14 M177 185l4 14",
             stroke=t["detail"], stroke_width=1.4, stroke_linecap="round"),
        group(star(245, 28, 13, theme["accent"]) + star(260, 56, 6, theme["accent"]), class_="float"),
        star(31, 57, 9, theme["accent"]),
        path("M9 146q18-8 25 3t-13 10q-12-4 16-25", stroke=theme["accent"], stroke_width=1.5,
             stroke_linecap="round", opacity=".7"),
        group(rect(0, 0, 48, 25, t["note"], 4, stroke=ink, stroke_width=1.5)
              + path("M9 8H36 M9 12H31 M9 16H25", stroke=t["noteInk"], stroke_width=1.5,
                     stroke_linecap="round"),
              transform="translate(199 146) rotate(9)"),
    ]
    tile.add(group("".join(parts), transform=f"translate({x} {y}) scale({scale})"))


def travel_map(tile, x, y, scale):
    theme = tile.ctx.t
    t = theme["map"]
    route = "M31 124q32-31 73-26t54-27q20-39 48-25t50 14q19-3 39-33"
    plane_ink = tile.ctx.tokens["computer"]["noteInk"]
    tile.defs["map-clip"] = '<clipPath id="map-clip">' + rect(0, 0, 330, 158, "white") + '</clipPath>'
    elements = [
        rect(0, 0, 330, 158, t["ground"]),
        path("M1 88C32 62 66 75 93 58S129 13 165 9s45 21 75 22 45-14 89-13V1H14Q1 1 1 14Z", t["land"]),
        path("M329 93c-32-17-56-14-88 9s-48 19-75 36c-11 7-23 15-31 19h179q15 0 15-15Z", t["water"]),
        path("M8 60C39 41 61 55 88 41S123 3 151 3 M17 66c32-12 61-8 84-24s37-27 71-30"
             " M174 150c24-17 51-18 76-36s46-24 73-13 M211 150c27-9 45-26 67-32s38-4 45-1",
             stroke=theme["line"], stroke_width=1, opacity=".65"),
        path(route, stroke=theme["accent"],
             stroke_width=2.6, stroke_dasharray="2 7", stroke_linecap="round"),
        circle(32, 123, 7, t["ground"], stroke=theme["accent"], stroke_width=2),
        circle(32, 123, 2.5, theme["accent"]),
        path("M288 27a9 9 0 1 1 18 0q0 5-9 13-9-8-9-13Z", theme["accent"]),
        circle(297, 27, 2.7, t["ground"]),
        group(path("M-14 4L15 -11L6 12L1 3Z", t["plane"], plane_ink, 1.3, stroke_linejoin="round")
              + path("M1 3l14-14", stroke=plane_ink, stroke_width=1.2), class_="flight",
              transform="translate(166 62)", style=f"--route: path('{route}')"),
    ]
    art = group("".join(elements), clip_path="url(#map-clip)")
    tile.add(group(art + rect(0, 0, 330, 158, "none", stroke=theme["line"], stroke_width=1),
                   transform=f"translate({x} {y}) scale({scale})"))
