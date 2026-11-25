"""Fetch and cache counts from GitHub's publicly visible contribution calendar."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TypedDict
from urllib.parse import urlencode
from urllib.request import Request, urlopen


CACHE = Path("data/activity.json")
HISTORY_CACHE = Path("data/history.json")
COUNT_LABEL = re.compile(r"^(No|[0-9][0-9,]*) contributions?\b")
USERNAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")
CACHE_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError)


class ContributionDay(TypedDict):
    date: str
    count: int


class Calendar(TypedDict):
    username: str
    start: str
    end: str
    total: int
    days: list[ContributionDay]


class HistoricalCalendar(Calendar):
    year: int


class CalendarHistory(TypedDict):
    username: str
    firstYear: int
    years: dict[str, HistoricalCalendar]


class ContributionPage(HTMLParser):
    """Join GitHub's date cells to their exact-count tooltips by ID."""

    def __init__(self) -> None:
        super().__init__()
        self.dates: dict[str, str] = {}
        self.counts: dict[str, int] = {}
        self.tooltip_id: str | None = None
        self.tooltip_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "td" and "ContributionCalendar-day" in (values.get("class") or "").split():
            cell_id = values.get("id")
            day = values.get("data-date")
            if cell_id and day:
                self.dates[cell_id] = day
        elif tag == "tool-tip":
            self.tooltip_id = values.get("for")
            self.tooltip_text = []

    def handle_data(self, data: str) -> None:
        if self.tooltip_id:
            self.tooltip_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag != "tool-tip" or not self.tooltip_id:
            return
        match = COUNT_LABEL.match("".join(self.tooltip_text).strip())
        if match:
            count = match[1]
            self.counts[self.tooltip_id] = 0 if count == "No" else int(count.replace(",", ""))
        self.tooltip_id = None


def normalize_calendar(username: str, days: list[ContributionDay], *, year: int | None = None) -> Calendar:
    ordered = sorted(days, key=lambda day: day["date"])
    # GitHub can include a few extra days to align the first week to Sunday.
    if not 365 <= len(ordered) <= 372:
        raise ValueError(f"expected a full year of contribution data, received {len(ordered)} days")

    if year is not None:
        if ordered[0]["date"] != f"{year}-01-01" or ordered[-1]["date"] != f"{year}-12-31":
            raise ValueError(f"GitHub did not provide the complete {year} calendar")

    start = date.fromisoformat(ordered[0]["date"])
    for offset, day in enumerate(ordered):
        expected = (start + timedelta(days=offset)).isoformat()
        if day["date"] != expected or type(day["count"]) is not int or day["count"] < 0:
            raise ValueError("contribution data contains invalid or missing days")

    return {
        "username": username,
        "start": ordered[0]["date"],
        "end": ordered[-1]["date"],
        "total": sum(day["count"] for day in ordered),
        "days": ordered,
    }


def parse_calendar(username: str, html: str, *, year: int | None = None) -> Calendar:
    parser = ContributionPage()
    parser.feed(html)
    parser.close()
    dates = {
        cell_id: day
        for cell_id, day in parser.dates.items()
        if year is None or day.startswith(f"{year}-")
    }
    if not dates.keys() <= parser.counts.keys():
        raise ValueError("GitHub did not provide an exact count for every date")
    calendar = normalize_calendar(
        username,
        [{"date": day, "count": parser.counts[cell_id]} for cell_id, day in dates.items()],
        year=year,
    )
    if year is not None:
        heading = re.search(rf"\b([0-9][0-9,]*)\s+contributions?\s+in\s+{year}\b", html)
        if heading and int(heading[1].replace(",", "")) != calendar["total"]:
            raise ValueError(f"daily counts disagree with GitHub's {year} total")
    return calendar


def load_activity(root: Path, username: str) -> Calendar | None:
    try:
        data = json.loads((root / CACHE).read_text(encoding="utf-8"))
        if data["username"].casefold() == username.casefold():
            return normalize_calendar(username, data["days"])
    except CACHE_ERRORS:
        return None
    return None


def _read_history(root: Path, username: str) -> CalendarHistory | None:
    try:
        data = json.loads((root / HISTORY_CACHE).read_text(encoding="utf-8"))
        if data["username"].casefold() != username.casefold():
            return None
        first_year = data["firstYear"]
        if type(first_year) is not int or not 2007 <= first_year <= date.max.year:
            return None
        entries = data["years"].items()
    except CACHE_ERRORS:
        return None

    years: dict[str, HistoricalCalendar] = {}
    for key, entry in entries:
        try:
            year = int(key)
            if str(year) != key or not first_year <= year <= date.max.year:
                continue
            calendar = normalize_calendar(username, entry["days"], year=year)
            years[key] = {**calendar, "year": year}
        except CACHE_ERRORS:
            continue
    return {"username": username, "firstYear": first_year, "years": years}


def load_history(root: Path, username: str) -> list[HistoricalCalendar]:
    history = _read_history(root, username)
    if history is None:
        return []
    return sorted(history["years"].values(), key=lambda calendar: calendar["year"], reverse=True)


def _save_json(path: Path, data: object) -> None:
    content = json.dumps(data, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8", errors="replace") == content:
        return
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
    ) as handle:
        handle.write(content)
        temporary_path = Path(handle.name)
    try:
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def save_activity(root: Path, calendar: Calendar) -> None:
    _save_json(root / CACHE, calendar)


def _get(url: str, *, accept: str) -> str:
    request = Request(
        url,
        headers={
            "Accept": accept,
            "Accept-Language": "en-US,en;q=0.9",
            "User-Agent": "GitHub-profile-calendar-renderer/1.0",
        },
    )
    with urlopen(request, timeout=20) as response:
        return response.read().decode("utf-8")


def _fetch_calendar(username: str, *, year: int | None = None) -> Calendar:
    url = f"https://github.com/users/{username}/contributions"
    if year is not None:
        url += "?" + urlencode({"from": f"{year}-01-01", "to": f"{year}-12-31"})
    return parse_calendar(username, _get(url, accept="text/html"), year=year)


def refresh_activity(root: Path, username: str) -> Calendar | None:
    if not USERNAME.fullmatch(username):
        raise ValueError("invalid GitHub username")
    cached = load_activity(root, username)
    try:
        fresh = _fetch_calendar(username)
        if cached and fresh["end"] < cached["end"]:
            raise ValueError("GitHub returned an older calendar than the cached one")
        save_activity(root, fresh)
        return fresh
    except (OSError, ValueError) as error:
        fallback = f"using cache through {cached['end']}" if cached else "no cache available"
        print(f"Activity refresh skipped ({error}), {fallback}.", file=sys.stderr)
        return cached


def refresh_history(
    root: Path, username: str, through_year: int, *, refresh_all: bool = False
) -> list[HistoricalCalendar]:
    if not USERNAME.fullmatch(username):
        raise ValueError("invalid GitHub username")
    history = _read_history(root, username)
    if history is None:
        if not refresh_all:
            return []
        try:
            profile = json.loads(_get(f"https://api.github.com/users/{username}", accept="application/vnd.github+json"))
            first_year = date.fromisoformat(profile["created_at"][:10]).year
        except CACHE_ERRORS as error:
            print(f"Activity history skipped (could not read GitHub account creation date: {error}).", file=sys.stderr)
            return []
        history = {"username": username, "firstYear": first_year, "years": {}}

    for year in range(history["firstYear"], through_year + 1):
        key = str(year)
        if key in history["years"] and not refresh_all:
            continue
        try:
            calendar = _fetch_calendar(username, year=year)
        except (OSError, ValueError) as error:
            fallback = "keeping the cached calendar" if key in history["years"] else "no cache available"
            print(f"{year} activity refresh skipped ({error}), {fallback}.", file=sys.stderr)
            continue
        history["years"][key] = {**calendar, "year": year}

    history["years"] = dict(sorted(history["years"].items(), reverse=True))
    _save_json(root / HISTORY_CACHE, history)
    return list(history["years"].values())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", help="Override the GitHub username from profile.json.")
    parser.add_argument("--history", action="store_true", help="Refresh all complete calendar years.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    username = args.username or json.loads((root / "profile.json").read_text(encoding="utf-8"))["username"]
    calendar = refresh_activity(root, username)
    if calendar:
        print(f"{calendar['total']} contributions from {calendar['start']} to {calendar['end']}.")
        through_year = date.fromisoformat(calendar["end"]).year - 1
        history = refresh_history(root, username, through_year, refresh_all=args.history)
        if args.history:
            for previous in history:
                print(f"{previous['year']}: {previous['total']} contributions.")


if __name__ == "__main__":
    main()
