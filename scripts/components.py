"""The ruled worksheet sections and their internal layouts."""

from datetime import date
from math import ceil

from .illustrations import travel_map, workstation
from .svgkit import Tile, circle, data_uri, group, path, rect, star


def hero(c):
    tile = Tile(c, 204)
    t = c.t
    x = c.pad
    tile.board(top=True)
    tile.text(x, 57, c.profile["role"].upper(), c.tokens["type"]["label"], "mono",
              t["accent"], tracking=1.15)
    size = c.tokens["type"]["hero"]
    name = c.profile["name"]
    tile.text(x, 111, name, size, "display", tracking=-1)
    tile.text(x, 145, c.profile["intro"], c.tokens["type"]["body"] + 1, "mono", t["muted"])
    tile.defs["halftone"] = (
        '<pattern id="halftone" width="8" height="8" patternUnits="userSpaceOnUse">'
        + circle(2, 2, .8, t["dot"], opacity=.65) + "</pattern>"
    )
    art_w = 248
    art_x = c.width - x - art_w
    tile.add(rect(art_x, 20, art_w, 164, t["surface"], stroke=t["line"], stroke_width=1),
             rect(art_x + 1, 21, art_w - 2, 162, "url(#halftone)"))
    workstation(tile, art_x + 32, 26, .7)
    return tile.finish(name)


def website(c):
    tile = Tile(c.sized(218), 42)
    t = c.t
    tile.add(rect(1, 3, 199, 29, t["button"]),
             circle(16, 17.5, 5.5, "none", stroke=t["buttonInk"], stroke_width=1),
             path("M11 17.5h10M16 12c-3 4-3 7 0 11M16 12c3 4 3 7 0 11",
                  stroke=t["buttonInk"], stroke_width=.8))
    tile.text(27, 21.5, c.profile["website"]["label"], 11.5, "mono", t["buttonInk"])
    tile.add(path("M179 15h7v7M186 15l-7 7", stroke=t["buttonInk"], stroke_width=1.1,
                  stroke_linecap="round", stroke_linejoin="round"))
    return tile.finish(c.profile["website"]["label"])


def terminal(c):
    size = c.tokens["type"]["terminal"]
    leading = 19
    x, top = c.pad, 20
    left, right = x + 18, 364
    panel_w = c.width - 2 * x
    t = c.t["terminal"]
    user = c.profile["name"].split()[0].lower()
    mono = c.faces["mono"]
    bio = mono.wrap(c.profile["bio"], size, right - left - 28)
    prompt_w = mono.width("$ ", size)
    now = [
        mono.wrap(item, size, x + panel_w - 18 - right - prompt_w)
        for item in c.profile["now"]
    ]
    first_row = top + 56
    left_count = 3 + len(bio)
    right_count = 2 + sum(map(len, now))
    panel_bottom = first_row + (max(left_count, right_count) - 1) * leading + 20
    tile = Tile(c, panel_bottom + 20)
    tile.board()
    tile.add(rect(x, top, panel_w, panel_bottom - top, t["surface"],
                  stroke=t["line"], stroke_width=1),
             rect(x + 1, top + 1, panel_w - 2, 29, t["head"]),
             path(f"M{right-17} {top+45}V{panel_bottom-16}", stroke=t["line"], stroke_width=1))
    for index, color in enumerate(("#c37f63", "#dba773", "#afa18d")):
        tile.add(circle(left + index * 12 + 2, top + 15, 3, color))
    tile.text(c.width / 2, top + 19, f"{user}@workspace: ~", 11.5, "mono", t["text"], align="center")

    tile.text(left, first_row, "$", size, "mono", t["accent"])
    tile.text(left + prompt_w, first_row, "whoami", size, "mono", t["text"])
    tile.text(left, first_row + leading, f'{user} · {c.profile["role"].lower()}', size, "mono", t["muted"])
    for index, line in enumerate(bio):
        tile.text(left, first_row + (3 + index) * leading, line, size, "mono", t["muted"])

    tile.text(right, first_row, "$", size, "mono", t["accent"])
    tile.text(right + prompt_w, first_row, "cat now.txt", size, "mono", t["text"])
    y = first_row + leading
    for lines in now:
        tile.text(right, y, "›", size, "mono", t["accent"])
        for line in lines:
            tile.text(right + prompt_w, y, line, size, "mono", t["muted"])
            y += leading
    tile.text(right, y, "$", size, "mono", t["accent"])
    tile.add(rect(right + prompt_w, y - 10.5, 8, 13, t["accent"], class_="cursor"))
    return tile.finish("Developer terminal")


def current(c):
    tile = Tile(c, 184)
    x = c.pad
    t = c.t
    content = c.profile["current"]
    tile.board()
    tile.text(x, 50, "CURRENTLY BUILDING", c.tokens["type"]["label"], "mono",
              t["accent"], tracking=1)
    tile.text(x, 90, content["name"], c.tokens["type"]["heading"], "display", tracking=-.4)
    tile.lines(x, 121, content["description"], c.tokens["type"]["body"], 384, 21, fill=t["muted"])
    scale = .9
    travel_map(tile, c.width - x - 330 * scale, 20, scale)
    return tile.finish(content["name"])


def heading(c, title):
    tile = Tile(c, 64)
    x = c.pad
    tile.board()
    tile.text(x, 41, title, c.tokens["type"]["heading"], "display", tracking=-.44)
    return tile.finish(title)


def screenshot_file(c, slug):
    for extension in ("webp", "png", "jpg"):
        file = c.root / "assets" / "screenshots" / f"{slug}.{extension}"
        if file.is_file():
            return file
    return None


def chips(c, values, width, size):
    rows, row, remaining = [], [], width
    for label, slug in values:
        logo = slug if slug and (c.root / "assets" / "icons" / f"{slug}.svg").is_file() else None
        length = ceil(c.faces["body"].width(label, size)) + (29 if logo else 14)
        if row and length > remaining:
            rows.append(row)
            row, remaining = [], width
        row.append((label, logo, length))
        remaining -= length + 6
    if row:
        rows.append(row)
    return rows


def draw_chips(tile, rows, x, y, size, height=21, leading=27):
    t = tile.ctx.t
    for row in rows:
        cursor = x
        for label, logo, width in row:
            fill = "#f5ebd9" if logo else t["surface"]
            ink = "#31261d" if logo else t["ink"]
            tile.add(rect(cursor, y, width, height, fill, stroke=t["line"], stroke_width=.7))
            if logo:
                image = tile.ctx.root / "assets" / "icons" / f"{logo}.svg"
                tile.add(f'<image x="{cursor+6}" y="{y+(height-12)/2}" width="12" height="12" href="{data_uri(image)}"/>')
            tile.text(cursor + (21 if logo else 7), y + height / 2 + size * .32, label, size, fill=ink)
            cursor += width + 6
        y += leading


def project(c, p, index):
    t = c.t
    typography = c.tokens["type"]
    gap = c.tokens["spacing"]["gutter"]
    image_w, image_h = 365, round(365 * 1000 / 1440)
    x, image_x = (c.pad, c.pad + image_w + gap) if index == 0 else (c.pad + image_w + gap, c.pad)
    content_w = c.width - 2 * c.pad - image_w - gap
    image_y = 22
    body_size = typography["body"]
    description_lines = c.faces["body"].wrap(p["description"], body_size, content_w)
    title_rows = c.faces["display"].wrap(p["name"], 30, content_w)
    description_y = 65 + len(title_rows) * 32
    tags = chips(c, [(name, None) for name in p["technologies"]], content_w, 12)
    tag_y = description_y + (len(description_lines) - 1) * 20 + 14
    button_y = tag_y + len(tags) * 27 + 8
    tile = Tile(c, max(image_y + image_h + 40, button_y + 47))
    tile.board()
    tile.text(x, 34, p["category"].upper(), typography["label"], "mono", t["accent"], tracking=.25)
    tile.lines(x, 67, p["name"], 30, content_w, 32, "display")
    tile.lines(x, description_y, p["description"], body_size, content_w, 20, fill=t["muted"])
    draw_chips(tile, tags, x, tag_y, 12)
    tile.add(rect(x, button_y, 136, 28, t["button"]))
    tile.text(x + 68, button_y + 18.5, "Visit live project", 11, "mono", t["buttonInk"], align="center")

    tile.add(rect(image_x + 3, image_y + 4, image_w, image_h + 19, t["shadow"]),
             rect(image_x, image_y, image_w, image_h + 19, t["surface"],
                  stroke=t["line"], stroke_width=1.2))
    for i in range(3):
        tile.add(circle(image_x + 10 + i * 8, image_y + 9, 1.6, t["muted"]))
    file = screenshot_file(c, p["screenshot"])
    if file:
        tile.image(file, image_x + 1, image_y + 18, image_w - 2, image_h, 0)
    else:
        tile.text(image_x + image_w / 2, image_y + image_h / 2, "Screenshot pending", 13,
                  "mono", t["muted"], align="center")
    return tile.finish(p["name"])


def technology_stack(c):
    t = c.t
    x, y = c.pad, 59
    right = c.width - x
    chip_x = x + 233
    rows = [
        (category, chips(c, list(category["technologies"].items()), right - chip_x - 13, 12.8))
        for category in c.profile["stack"]
    ]
    heights = [max(42, len(chip_rows) * 27 + 13) for _, chip_rows in rows]
    tile = Tile(c, y + sum(heights) + 21)
    tile.board()
    tile.text(x, 37, "Tech stack", c.tokens["type"]["heading"], "display", tracking=-.44)
    tile.add(rect(x, y, right - x, sum(heights), t["surface"], stroke=t["line"], stroke_width=1),
             path(f"M{chip_x-13} {y}V{y+sum(heights)}", stroke=t["line"], stroke_width=1))
    for (category, chip_rows), height in zip(rows, heights):
        tile.text(x + 13, y + height / 2 + 5.5, category["name"], 15.5, "bold")
        draw_chips(tile, chip_rows, chip_x, y + (height - (len(chip_rows) - 1) * 27 - 21) / 2, 12.8)
        y += height
        tile.add(path(f"M{x} {y}H{right}", stroke=t["line"], stroke_width=1))
    return tile.finish("Tech stack")


def activity(c, data):
    t = c.t
    x = c.pad
    year = data.get("year") if data else None
    title = f"{year} contributions" if year else "GitHub activity"
    tile = Tile(c, 188 if data else 103)
    tile.board(top=year is not None)
    tile.text(x, 39, title, c.tokens["type"]["heading"], "display", tracking=-.44)
    if not data:
        tile.text(x, 70, "The public contribution calendar is currently unavailable.", 14, fill=t["muted"])
        return tile.finish("GitHub activity unavailable")
    right = c.width - x
    count = data["total"]
    label = "contribution" if count == 1 else "contributions"
    tile.text(right, 37, f"{count} {label}", 13, "mono", t["accent"], align="right")
    first = date.fromisoformat(data["start"])
    last = date.fromisoformat(data["end"])
    tile.add(rect(x, 54, right - x, 113, t["surface"], stroke=t["line"], stroke_width=1))
    inner_x = x + 12
    inner_right = right - 12
    tile.text(inner_x, 73, f"{first:%b} {first.day}, {first.year}", 11.5, "mono", t["muted"])
    tile.text(inner_right, 73, f"{last:%b} {last.day}, {last.year}", 11.5, "mono", t["muted"], align="right")
    middle = c.width / 2
    tile.text(middle - 31, 73, "Less", 10.5, "mono", t["muted"], align="right")
    for index, color in enumerate(t["levels"]):
        tile.add(rect(middle - 25 + 11 * index, 65, 8, 8, color))
    tile.text(middle + 33, 73, "More", 10.5, "mono", t["muted"])
    days = data["days"]
    day_offset = (first.weekday() + 1) % 7
    max_count = max(day["count"] for day in days)
    weeks = ceil((len(days) + day_offset) / 7)
    step = (inner_right - inner_x) / weeks
    for index, day in enumerate(days, day_offset):
        value = day["count"]
        level = min(4, ceil(4 * value / max_count)) if value else 0
        tile.add(rect(round(inner_x + (index // 7) * step, 2), 83 + (index % 7) * 11,
                      step - 3, 8, t["levels"][level]))
    return tile.finish(title)


def footer(c):
    tile = Tile(c, 69)
    t = c.t
    x = c.pad
    tile.board(top=True)
    tile.text(x, 43, "See you around.", 24, "display", tracking=-.35)
    tile.add(group(star(c.width - x - 8, 33, 8, t["accent"])
                   + star(c.width - x - 23, 40, 4, t["accent"]), class_="float"))
    return tile.finish("See you around.")
