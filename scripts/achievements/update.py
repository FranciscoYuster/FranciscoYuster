"""Rebuild the achievement cards of the profile README when a tier changes.

Reads the tiers and badge images from the public achievements tab (no auth),
compares them with tiers.json and, only when they differ, rewrites
assets/blue-achievement-<slug>-<theme>.gif, assets/achievements/<slug>.png,
the card alt texts in README.md and tiers.json.

There are no fallback tiers: when the page cannot be fetched or parsed,
nothing is written. Everything is built in a temporary directory first.

Usage: python3 scripts/achievements/update.py
Exit status: 0 updated, unchanged or page unreachable (warning); 1 the page
was read but cannot be trusted (layout changed, achievement missing, tier
going down) or the README no longer has the expected alt text.
"""
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from cards import ACHIEVEMENTS, render  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
STATE = os.path.join(HERE, "tiers.json")
README = os.path.join(ROOT, "README.md")
PAGE = "https://github.com/FranciscoYuster?tab=achievements"
THEMES = ("light", "dark")
MAX_TIER = 4
MAX_BYTES = 5_000_000
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class PageError(Exception):
    """The achievements page was read but its content cannot be trusted."""


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (readme-gifs)"})
    with urllib.request.urlopen(req, timeout=20) as res:
        body = res.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise OSError(f"{url}: response larger than {MAX_BYTES} bytes")
    return body


def parse(page):
    """{name: (tier, badge url)} for every card in ACHIEVEMENTS."""
    marks = list(re.finditer(r'<img\b[^>]*?\balt="Achievement: ([^"]+)"[^>]*>', page))
    found = {}
    for k, m in enumerate(marks):
        end = marks[k + 1].start() if k + 1 < len(marks) else len(page)
        label = re.search(r'achievement-tier-label--\w+[^>]*>x(\d+)<', page[m.end():end])
        src = re.search(r'\bsrc="(https://github\.githubassets\.com/assets/[\w.-]+\.png)"', m.group(0))
        if src:
            found.setdefault(m.group(1), (int(label.group(1)) if label else 1, src.group(1)))
    missing = [name for _, name, _ in ACHIEVEMENTS if name not in found]
    if missing:
        raise PageError(f"not found on the page: {', '.join(missing)}")
    return {name: found[name] for _, name, _ in ACHIEVEMENTS}


def check(tiers, previous):
    """Tiers only go up: a lower one means the tier labels were not read."""
    for name, tier in tiers.items():
        if not 1 <= tier <= MAX_TIER:
            raise PageError(f"{name}: tier x{tier} out of range")
        if tier < previous.get(name, 1):
            raise PageError(f"{name}: tier went down from x{previous[name]} to x{tier}; "
                            "edit tiers.json by hand if this is real")


def with_alt_texts(readme, tiers):
    for name, tier in tiers.items():
        pattern = rf'(alt="Logro de GitHub {re.escape(name)})(?: x\d+)?(?=: )'
        label = f" x{tier}" if tier > 1 else ""
        readme, n = re.subn(pattern, lambda m: m.group(1) + label, readme)
        if n != 1:
            raise PageError(f"{name}: expected one card alt text in README.md, found {n}")
    return readme


def build(tmp, found):
    """Write badges and GIFs into tmp; returns [(tmp path, repo path)]."""
    outputs = []
    for index, (slug, name, meaning) in enumerate(ACHIEVEMENTS):
        tier, url = found[name]
        data = fetch(url)
        if not data.startswith(PNG_MAGIC):
            raise OSError(f"{url}: not a PNG")
        badge = os.path.join(tmp, f"{slug}.png")
        with open(badge, "wb") as fh:
            fh.write(data)
        outputs.append((badge, os.path.join(ROOT, "assets", "achievements", f"{slug}.png")))
        for theme in THEMES:
            filename = f"blue-achievement-{slug}-{theme}.gif"
            path = os.path.join(tmp, filename)
            with open(path, "wb") as fh:
                fh.write(render(theme, name, meaning, tier, badge, index))
            outputs.append((path, os.path.join(ROOT, "assets", filename)))
    return outputs


def main():
    with open(STATE, encoding="utf-8") as fh:
        previous = json.load(fh)
    try:
        page = fetch(PAGE).decode("utf-8", "replace")
        found = parse(page)
        tiers = {name: tier for name, (tier, _) in found.items()}
        check(tiers, previous)
        if tiers == previous:
            print(f"tiers unchanged: {tiers}")
            return 0
        print(f"tiers changed: {previous} -> {tiers}")
        with open(README, encoding="utf-8", newline="") as fh:
            readme = with_alt_texts(fh.read(), tiers)
        with tempfile.TemporaryDirectory() as tmp:
            for source, target in build(tmp, found):
                shutil.copyfile(source, target)
        with open(README, "w", encoding="utf-8", newline="") as fh:
            fh.write(readme)
        with open(STATE, "w", encoding="utf-8") as fh:
            json.dump(tiers, fh, indent=2)
            fh.write("\n")
    except OSError as err:
        print(f"::warning::achievements not updated, fetch failed: {err}")
        return 0
    except PageError as err:
        print(f"::error::achievements not updated: {err}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
