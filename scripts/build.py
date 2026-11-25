"""Generate the complete profile without fetching live data or changing project images."""

import argparse
import json
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path

from . import components, readme
from .fetch import load_activity, load_history
from .typography import load_faces


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets" / "generated"


@dataclass(frozen=True)
class Context:
    root: Path
    profile: dict
    tokens: dict
    faces: dict
    t: dict
    width: int
    mobile: bool

    @property
    def pad(self):
        return self.tokens["spacing"]["mobileInset" if self.mobile else "inset"]

    def sized(self, width):
        return replace(self, width=width)


def entry(key, alt, renderer, url=None, mobile=True):
    return key, alt, renderer, url, mobile


def generate():
    profile = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
    tokens = json.loads((ROOT / "tokens.json").read_text(encoding="utf-8"))
    fonts = load_faces(ROOT)
    username = profile["username"]
    data = load_activity(ROOT, username)
    history = load_history(ROOT, username)
    name = profile["name"]
    current = profile["current"]
    entries = [
        entry("website", profile["website"]["label"], components.website, mobile=False),
        entry("hero", f'{name}. {profile["intro"]}', components.hero),
        entry("terminal", f'Terminal. {profile["role"]}. {"; ".join(profile["now"])}.', components.terminal),
        entry("current", f'Currently building. {current["name"]}. {current["description"]}', components.current),
        entry("projects", "Featured projects", partial(components.heading, title="Featured projects")),
        *[entry(p["id"], f'{p["name"]}. {p["description"]} Open live project.',
                partial(components.project, p=p, index=index), p["url"])
          for index, p in enumerate(profile["projects"])],
        entry("tech-stack", "Tech stack. Languages, frameworks, data platforms, cloud services, and tools. See the text version for the full list.",
              components.technology_stack),
        entry("activity", (
            f'GitHub public contribution calendar. {data["total"]} contributions from {data["start"]} to {data["end"]}.'
            if data else "GitHub public contribution calendar is currently unavailable."
        ), partial(components.activity, data=data)),
        entry("footer", "See you around.", components.footer),
    ]
    history_entries = [
        entry(f'activity-{year["year"]}', f'Public GitHub calendar for {year["year"]}. {year["total"]} contributions.',
              partial(components.activity_year, data=year))
        for year in history
    ]
    files = {}
    for theme, palette in tokens["themes"].items():
        for key, _, render, _, mobile in entries + history_entries:
            for layout in ("desktop", "mobile") if mobile else ("desktop",):
                suffix = "-phone" if layout == "mobile" else ""
                context = Context(ROOT, profile, tokens, fonts, palette, tokens["dimensions"][layout], layout == "mobile")
                files[OUTPUT / f"{key}{suffix}-{theme}.svg"] = render(context)
    readable = [(key, alt, url) for key, alt, _, url, _ in entries if key != "website"]
    historical = [(key, alt) for key, alt, _, _, _ in history_entries]
    files[ROOT / "README.md"] = readme.render(profile, readable, historical, tokens["dimensions"]["breakpoint"])
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check that the existing output matches a clean build.")
    args = parser.parse_args()
    files = generate()
    stale = set(OUTPUT.glob("*.svg")) - files.keys()
    if args.check:
        changed = [file for file, contents in files.items() if not file.is_file() or file.read_bytes() != contents.encode("utf-8")]
        for file in sorted([*changed, *stale]):
            print(f"Out of date: {file.relative_to(ROOT)}")
        if changed or stale:
            return 1
    else:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        for file in stale:
            file.unlink()
        for file, contents in files.items():
            file.write_bytes(contents.encode("utf-8"))
    print(f"{'Checked' if args.check else 'Generated'} {len(files) - 1} SVG assets and README.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
