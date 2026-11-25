"""Profile cards. All sizes are in SVG user units at the selected artboard width."""

from datetime import date
from math import ceil

from .illustrations import travel_map, workstation
from .svgkit import Tile, circle, data_uri, group, path, rect, star


def hero(c):
    palette = c.t["hero"]
    x = c.pad + 8
    y = 46 if c.mobile else 52
    size = c.tokens["type"]["heroMobile" if c.mobile else "hero"]
    names = c.faces["display"].wrap(c.profile["name"], size, 315 if c.mobile else 480, -1.5)
    last = y + size + (len(names) - 1) * size * .89
    intro_size = 20 if c.mobile else 21
    intro_width = 304 if c.mobile else 414
    intro = c.faces["body"].wrap(c.profile["intro"], intro_size, intro_width)
    intro_bottom = last + 51 + (len(intro) - 1) * 27
    computer_top = max(257, intro_bottom + 18)
    height = computer_top + 209 if c.mobile else max(248, intro_bottom + 34)
    tile = Tile(c, height)
    tile.paper("surface", dotted=True, palette=palette)
    tile.text(x, y, "HEY, I'M", 14, "mono", palette["accent"], tracking=1.7)
    for index, line in enumerate(names):
        tile.text(x, y + size + index * size * .89, line, size, "display", palette["ink"], tracking=-1.5)
    tile.add(path(f"M{x+3} {last+14}q48 -9 100 -3t63 -4", stroke=palette["accent"], stroke_width=2,
                  stroke_linecap="round"))
    tile.lines(x, last + 51, c.profile["intro"], intro_size, intro_width, 27, fill=palette["muted"])
    workstation(tile, 69 if c.mobile else 535, computer_top if c.mobile else (height - 214) / 2,
                .82 if c.mobile else .94)
    return tile.finish(c.profile["name"])


def website(c):
    c = c.sized(233)
    tile = Tile(c, 39)
    t = c.t["hero"]
    tile.add(rect(3, 4, 228, 33, t["shadow"], 8),
             rect(1, 1, 228, 33, t["sticker"], 8, stroke=t["line"], stroke_width=1),
             circle(19, 17, 7, "none", stroke=t["accent"], stroke_width=1.2),
             path("M12 17h14M19 10c-5 5-5 9 0 14M19 10c5 5 5 9 0 14", stroke=t["accent"], stroke_width=1.1))
    tile.text(32, 22, c.profile["website"]["label"], 14, "mono", t["ink"])
    tile.add(path("M207 13h9v9M216 13l-9 9", stroke=t["accent"], stroke_width=1.4,
                  stroke_linecap="round", stroke_linejoin="round"))
    return tile.finish(c.profile["website"]["label"])


def terminal(c):
    size = c.tokens["type"]["terminal"] + (1 if c.mobile else 0)
    leading = 23 if c.mobile else 22
    x = c.pad
    y = 74
    indent = c.faces["mono"].width("$ ", size)
    width = c.width - 2 * x
    user = c.profile["name"].split()[0].lower()
    logs = [
        ("$ ", "whoami"),
        ("", f'{user} · {c.profile["role"].lower()}'),
        ("", ""),
        ("", c.profile["bio"]),
        ("", ""),
        ("$ ", "cat now.txt"),
        *[("› ", item) for item in c.profile["now"]],
        ("$ ", ""),
    ]
    rows = []
    for prompt, text in logs:
        for index, line in enumerate(c.faces["mono"].wrap(text or " ", size, width - (indent if prompt else 0))):
            rows.append((prompt if index == 0 else "", line, bool(prompt)))
    tile = Tile(c, y + (len(rows) - 1) * leading + 22)
    t = c.t["terminal"]
    tile.add(rect(1, 1, c.width - 2, tile.height - 2, t["surface"], 19,
                  stroke=t["line"], stroke_width=1.4),
             rect(2, 2, c.width - 4, 43, t["head"], 18),
             rect(2, 27, c.width - 4, 18, t["head"]))
    for index, color in enumerate(("#f1a28c", "#eccb83", "#a4d4df")):
        tile.add(circle(x + index * 15 + 4, 22, 4.1, color))
    tile.text(c.width / 2, 27, f"{user}@workspace: ~", 13, "mono", t["text"], align="center")
    for prompt, line, indented in rows:
        tile.text(x, y, prompt, size, "mono", t["accent"])
        tile.text(x + (indent if indented else 0), y, line, size, "mono",
                  t["text"] if prompt == "$ " else t["muted"])
        y += leading
    tile.add(rect(x + indent, y - leading - 12, 9, 15, t["accent"], 1, class_="cursor"))
    return tile.finish("Developer terminal")


def current(c):
    x = c.pad + 5
    t = c.t["planner"]
    title = c.profile["current"]["name"]
    description = c.profile["current"]["description"]
    title_size = 41 if c.mobile else 37
    title_width = 278 if c.mobile else 410
    title_leading = 44 if c.mobile else 42
    description_width = 302 if c.mobile else 404
    title_rows = c.faces["display"].wrap(title, title_size, title_width)
    description_rows = c.faces["body"].wrap(description, 18, description_width)
    description_y = 91 + len(title_rows) * title_leading + 1
    map_y = description_y + len(description_rows) * 23 + 5 if c.mobile else 27
    scale = .97 if c.mobile else 1.075
    desc_bottom = description_y + (len(description_rows) - 1) * 23
    tile = Tile(c, map_y + 158 * scale + 21 if c.mobile else max(224, desc_bottom + 34))
    tile.paper("surface", palette=t)
    tile.add(circle(x + 4, 34, 4, t["accent"]))
    tile.text(x + 16, 39, "CURRENTLY BUILDING", 13, "mono", t["accent"], tracking=1.2)
    tile.lines(x, 91, title, title_size, title_width, title_leading, "display", t["ink"])
    tile.lines(x, description_y, description, 18, description_width, 23, fill=t["muted"])
    travel_map(tile, x if c.mobile else 459, map_y, scale)
    return tile.finish(title)


def heading(c, title):
    tile = Tile(c, 60 if c.mobile else 70)
    x = c.pad
    typography = c.tokens["type"]
    y = 41 if c.mobile else 46
    tile.text(x, y, title, typography["headingMobile" if c.mobile else "heading"],
              "display", tracking=-.6)
    edge = c.width - x
    tile.add(star(edge - 6, y - 10, 7, c.t["green"]),
             star(edge - 23, y - 4, 3, c.t["green"]),
             path(f"M{x} {y+13}H{edge}", stroke=c.t["line"], stroke_width=1.2,
                  stroke_linecap="round"))
    return tile.finish(title)


def screenshot_file(c, slug):
    for extension in ("webp", "png", "jpg"):
        file = c.root / "assets" / "screenshots" / f"{slug}.{extension}"
        if file.is_file():
            return file
    return None


def chips(c, values, width, size, icon=False):
    rows, row, remaining = [], [], width
    for label, slug in values:
        has_icon = icon and (c.root / "assets" / "icons" / f"{slug}.svg").is_file()
        length = ceil(c.faces["body"].width(label, size)) + (34 if has_icon else 18)
        if row and length > remaining:
            rows.append(row)
            row, remaining = [], width
        row.append((label, slug if has_icon else None, length))
        remaining -= length + 6
    if row:
        rows.append(row)
    return rows


def draw_chips(tile, rows, x, y, size, height, line):
    t = tile.ctx.t
    for row in rows:
        cursor = x
        for label, logo, width in row:
            tile.add(rect(cursor, y, width, height, "#faf8ee" if logo else t["white"],
                          tile.ctx.tokens["shape"]["sticker"],
                          stroke=t["line"], stroke_width=.8))
            if logo:
                image = tile.ctx.root / "assets" / "icons" / f"{logo}.svg"
                tile.add(f'<image x="{cursor+7}" y="{y+(height-14)/2}" width="14" height="14" href="{data_uri(image)}"/>')
            tile.text(cursor + (24 if logo else 9), y + height / 2 + size * .32, label, size,
                      fill="#263333" if logo else t["ink"])
            cursor += width + 6
        y += line
    return y


def project(c, p, index):
    t = c.t
    color = ("peach", "blue")[index]
    x, image_x = (c.pad, c.pad) if c.mobile else ((c.pad + 7, 435) if index == 0 else (435, c.pad))
    content_w = c.width - x * 2 if c.mobile else 382
    image_w = c.width - 2 * c.pad if c.mobile else 381
    image_h = round(image_w * 1000 / 1440)
    title_size = 34 if c.mobile else 41
    title_lines = c.faces["display"].wrap(p["name"], title_size, content_w)
    body_size = c.tokens["type"]["body"]
    desc_lines = c.faces["body"].wrap(p["description"], body_size, content_w)
    tech_size = 14.5 if c.mobile else 13.5
    tech_rows = chips(c, [(item, None) for item in p["technologies"]], content_w, tech_size)
    image_y = 24 if not c.mobile else 54 + len(title_lines) * (title_size + 2)
    text_y = 67 + len(title_lines) * (title_size + 2)
    if c.mobile:
        text_y = image_y + image_h + 67
    tag_y = text_y + len(desc_lines) * 22 - 3
    height = max(image_y + image_h + 56, tag_y + len(tech_rows) * 29 + 54)
    tile = Tile(c, height)
    tile.paper(color)
    tile.text(x, 32, p["category"].upper(), 12.5, "mono", t["muted"], tracking=.5)
    tile.lines(x, 73, p["name"], title_size, content_w, title_size + 2, "display")
    tile.add(rect(image_x + 4, image_y + 5, image_w, image_h + 25, t["shadow"], 12),
             rect(image_x, image_y, image_w, image_h + 24, t["white"], 12,
                  stroke=t["line"], stroke_width=1))
    for i in range(3):
        tile.add(circle(image_x + 12 + i * 10, image_y + 12, 2.4, t["line"]))
    file = screenshot_file(c, p["screenshot"])
    if file:
        tile.image(file, image_x + 2, image_y + 22, image_w - 4, image_h, 9)
    else:
        tile.text(image_x + image_w / 2, image_y + image_h / 2, "Screenshot pending", 15,
                  "mono", t["muted"], align="center")
    tile.lines(x, text_y, p["description"], body_size, content_w, 22)
    draw_chips(tile, tech_rows, x, tag_y, tech_size, 23, 29)
    link_y = tag_y + len(tech_rows) * 29 + 22
    link_label = "Visit live project"
    link_color = t["green"] if index == 0 else t["violet"]
    tile.text(x, link_y, link_label, 15, "bold", link_color)
    link_w = round(c.faces["bold"].width(link_label, 15), 2)
    tile.add(path(f"M{x} {link_y+5}h{link_w}", stroke=link_color, stroke_width=.8))
    return tile.finish(p["name"])


def technology_stack(c):
    categories = c.profile["stack"]
    tile = Tile(c, 1)
    x, y = c.pad, 70 if c.mobile else 79
    gutter = c.tokens["spacing"]["gutter"]
    content_w = c.width - 2 * x
    columns = 1 if c.mobile else 2
    chip_size = 15 if c.mobile else 14
    for start in range(0, len(categories), columns):
        row = categories[start:start + columns]
        first_width = round((content_w - gutter) * .44)
        widths = (first_width, content_w - gutter - first_width) if len(row) == 2 else (content_w,)
        boxes = []
        for category, box_w in zip(row, widths):
            rows = chips(c, list(category["technologies"].items()), box_w - 32, chip_size, icon=True)
            boxes.append((category, rows, 53 + len(rows) * 34))
        box_h = max(item[-1] for item in boxes)
        left = x
        for (category, rows, height), box_w in zip(boxes, widths):
            tile.add(rect(left, y, box_w, height, c.t[category["tone"]], c.tokens["shape"]["small"],
                          stroke=c.t["line"], stroke_width=1))
            tile.text(left + 16, y + 34, category["name"], 23, "display")
            draw_chips(tile, rows, left + 16, y + 44, chip_size, 27, 34)
            left += box_w + gutter
        y += box_h + gutter
    tile.height = ceil(y - gutter + c.pad)
    existing = tile.parts
    tile.parts = []
    tile.paper("paper", dotted=True)
    tile.text(x, 49 if c.mobile else 55, "Tech stack", 34 if c.mobile else 42, "display")
    tile.add(*existing)
    return tile.finish("Tech stack")


def calendar_cells(tile, days, x, y, weeks, max_count):
    step = (tile.width - 2 * x) / weeks
    cell = min(step - 2.3, 11)
    levels = tile.ctx.t["levels"]
    for index, day in enumerate(days):
        if day is None:
            continue
        count = day["count"]
        level = min(4, ceil(4 * count / max_count)) if count else 0
        tile.add(rect(round(x + (index // 7) * step, 2), y + (index % 7) * 13,
                      cell, 10, levels[level], 2))


def calendar_dates(tile, first, last, x, y):
    for value, position, alignment in ((first, x, "left"), (last, tile.width - x, "right")):
        day = date.fromisoformat(value)
        tile.text(position, y, f"{day:%b} {day.day}, {day.year}", 12, "mono", tile.ctx.t["muted"], align=alignment)


def calendar_legend(tile, x, y):
    t = tile.ctx.t
    tile.text(x, y, "Public GitHub contribution calendar", tile.ctx.tokens["type"]["caption"], "body", t["muted"])
    for index, color in enumerate(t["levels"]):
        tile.add(rect(tile.width - x - 66 + index * 14, y - 11, 10, 10, color, 2))


def activity(c, data):
    tile = Tile(c, 231 if c.mobile else 236)
    tile.paper("sage")
    x = c.pad
    tile.text(x, 43, "GitHub activity", 30 if c.mobile else 38, "display")
    t = c.t
    if not data:
        tile.lines(x, 92, "The public contribution calendar is currently unavailable.", 17,
                   c.width - x * 2, 23, fill=t["muted"])
        return tile.finish("GitHub activity unavailable")
    weeks_total = ceil(len(data["days"]) / 7)
    weeks_visible = min(26, weeks_total) if c.mobile else weeks_total
    days = data["days"][(weeks_total - weeks_visible) * 7:]
    max_count = max(day["count"] for day in data["days"])
    calendar_cells(tile, days, x, 105, weeks_visible, max_count)
    total = sum(item["count"] for item in days)
    tile.text(x, 72, f"{total} contributions shown", 15, "mono", t["muted"])
    calendar_dates(tile, days[0]["date"], days[-1]["date"], x, 96)
    calendar_legend(tile, x, 216)
    return tile.finish("GitHub contribution calendar")


def activity_year(c, data):
    year = data["year"]
    title = f"{year} contributions"
    x = c.pad
    tile = Tile(c, 343 if c.mobile else 225)
    tile.paper("sage")
    tile.text(x, 43, title, 30 if c.mobile else 36, "display")
    label = "contribution" if data["total"] == 1 else "contributions"
    tile.text(x, 72, f'{data["total"]} {label}', 15, "mono", c.t["muted"])
    first_day = date.fromisoformat(data["days"][0]["date"])
    padding = (first_day.weekday() + 1) % 7
    days = [None] * padding + data["days"]
    weeks = ceil(len(days) / 7)
    band_width = ceil(weeks / 2) if c.mobile else weeks
    max_count = max(day["count"] for day in data["days"])
    for index, start in enumerate(range(0, len(days), band_width * 7)):
        band = days[start:start + band_width * 7]
        y = 104 + index * 118
        calendar_cells(tile, band, x, y, band_width, max_count)
        calendar_dates(tile, band[padding if start == 0 else 0]["date"], band[-1]["date"], x, y - 9)
    calendar_legend(tile, x, tile.height - 17)
    return tile.finish(title)


def footer(c):
    tile = Tile(c, 86 if c.mobile else 100)
    tile.paper("yellow", dotted=True)
    x, y = c.pad + 4, 51 if c.mobile else 61
    tile.text(x, y, "See you around.", 30 if c.mobile else 40, "display", tracking=-.65)
    tile.add(group(star(c.width - x - 19, y - 11, 14, c.t["green"])
                   + star(c.width - x - 41, y + 5, 6, c.t["green"]), class_="float"))
    return tile.finish("See you around.")
