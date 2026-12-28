#!/usr/bin/env python3
"""Weaves visitors into the shared rug. Standard library only.

A visitor opens an issue titled "weave: <colour>". The workflow then runs:
    weave.py            add a tile for every open weave issue and redraw the rug
    weave.py --reply    after the push, answer and close those issues
    weave.py --draw     only redraw (needs no token)
"""
import hashlib
import json
import os
import pathlib
import re
import sys
import urllib.request

from build import (FRINGE, INDIGO, INDIGO2, IVORY, LEAF, LEAF2, LOGIN, MADDER, MADDER2, MUSTARD, OUT, ROOT, RUG,
                   THEMES, W, Cloth, document, fringe, text)

REPO = os.environ.get("GITHUB_REPOSITORY", f"{LOGIN}/{LOGIN}")
STORE = ROOT / "scripts/visitors.json"
REPLIES = pathlib.Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "weave-replies.json"
TITLE = re.compile(r"\s*weave:\s*(.{0,40}?)\s*$", re.I)

# ground, two motif colours, lettering
DYES = {
    "red": (MADDER, IVORY, MUSTARD, IVORY),
    "blue": (INDIGO, IVORY, "#6386cb", IVORY),
    "green": (LEAF, IVORY, MUSTARD, IVORY),
    "yellow": (MUSTARD, INDIGO, MADDER, "#1b2450"),
    "purple": ("#5c2a5e", IVORY, "#d08bb0", IVORY),
    "white": (IVORY, MADDER, INDIGO, "#1b2450"),
}
PER_ROW, TILE_W, TILE_H, SIZE = 8, 18, 16, 8     # a tile is 18 x 16 threads
SHOWN = 48                                       # the newest six rows; everyone is still counted


def motif(cloth, x, y, name, first, second):
    """A mirrored pattern that belongs to one username."""
    bits = int.from_bytes(hashlib.sha256(name.lower().encode()).digest(), "big")
    for j in range(5):
        for i in range(6):
            pick, bits = bits & 3, bits >> 2
            # A solid centre keeps sparse patterns from looking empty.
            colour = first if (i == 5 and j == 4) or pick == 1 else second if pick == 2 else None
            if colour:
                for cx in (x + i, x + 11 - i):
                    for cy in (y + j, y + 9 - j):
                        cloth.set(cx, cy, colour)


def draw(visitors, theme):
    top, pad = 48, 2
    shown = visitors[-SHOWN:]
    # Always leave at least one bare spot for the next visitor.
    rows = min(len(shown) // PER_ROW + 1, SHOWN // PER_ROW)
    h = (rows * TILE_H + 2 * pad) * SIZE
    cols = RUG // SIZE
    body = text(FRINGE, 27, f"{len(visitors):,} visitor{'' if len(visitors) == 1 else 's'} woven in so far",
                23, theme["ink"], 600)
    if len(visitors) > SHOWN:
        body += text(W - FRINGE, 26, f"Showing the newest {SHOWN}", 19, theme["muted"], anchor="end")
    body += fringe(top, h, theme["warp"])
    warp = "".join(f"M{FRINGE} {y}h{RUG}" for y in range(top + 4, top + h, 8))
    body += f'<path d="{warp}" stroke="{theme["warp"]}" stroke-width="1.5" stroke-opacity=".55"/>'

    rug = Cloth(cols, h // SIZE, None)
    for y in (0, rug.rows - 1):
        rug.box(0, y, cols, 1, MADDER)
    for y in (1, rug.rows - 2):
        rug.box(0, y, cols, 1, IVORY)
    names = ""
    for n, visitor in enumerate(shown):
        ground, first, second, ink = DYES[visitor["colour"]]
        x, y = n % PER_ROW * TILE_W, pad + n // PER_ROW * TILE_H
        rug.box(x, y, TILE_W, TILE_H, ground)
        motif(rug, x + 3, y + 1, visitor["name"], first, second)
        name = visitor["name"]
        name = name if len(name) <= 13 else name[:12] + "…"
        names += text(FRINGE + (x + TILE_W / 2) * SIZE, top + (y + TILE_H) * SIZE - 14, name, 17, ink, 600, "middle")
    if len(shown) < rows * PER_ROW:
        x, y = len(shown) % PER_ROW * TILE_W, pad + len(shown) // PER_ROW * TILE_H
        cx, cy = FRINGE + (x + TILE_W / 2) * SIZE, top + (y + TILE_H / 2) * SIZE
        body += (f'<rect x="{cx - 64:g}" y="{cy - 56:g}" width="128" height="112" fill="{theme["paper"]}" '
                 f'stroke="{theme["muted"]}" stroke-width="2" stroke-dasharray="7 6"/>')
        body += text(cx, cy - 2, "Your tile", 19, theme["ink"], 600, "middle")
        body += text(cx, cy + 22, "goes here", 19, theme["ink"], 600, "middle")
    # Weave texture only where there is cloth.
    cloth = "".join(f"M{FRINGE + n % PER_ROW * TILE_W * SIZE} {top + (pad + n // PER_ROW * TILE_H) * SIZE}"
                    f"h{TILE_W * SIZE}v{TILE_H * SIZE}h-{TILE_W * SIZE}z" for n in range(len(shown)))
    cloth += "".join(f"M{FRINGE} {y}h{RUG}v{pad * SIZE}h-{RUG}z" for y in (top, top + h - pad * SIZE))
    body += rug.svg(SIZE, FRINGE, top) + f'<path d="{cloth}" fill="url(#weave)"/>' + names
    return document(W, top + h, "Rug woven by visitors", body)


def swatch(name):
    """A colour button. The empty strip below keeps wrapped rows apart on phones."""
    ground, first, second, ink = DYES[name]
    cloth = Cloth(27, 11, ground)
    for x in (0, 26):
        cloth.box(x, 0, 1, 11, first)
    for x in (1, 25):
        cloth.box(x, 0, 1, 11, second)
    body = (f'{cloth.svg(4)}<rect width="108" height="44" fill="url(#weave)"/>'
            f'<rect x=".5" y=".5" width="107" height="43" fill="none" stroke="#8d836f"/>'
            + text(54, 28, name.capitalize(), 17, ink, 600, "middle"))
    return document(108, 52, f"Weave a {name} tile", body)


def render(visitors):
    for name, theme in THEMES.items():
        theme = {**theme, "paper": {"light": "#ffffff", "dark": "#0d1117"}[name]}
        (OUT / f"visitors-{name}.svg").write_text(draw(visitors, theme))
    for name in DYES:
        (OUT / f"dye-{name}.svg").write_text(swatch(name))


def apply(issues, visitors):
    """Add or recolour one tile per user. Returns the replies to post."""
    replies = []
    for issue in issues:
        match = TITLE.match(issue["title"])
        if not match or "pull_request" in issue:
            continue
        name, colour = issue["user"]["login"], match[1].lower()
        reply = {"number": issue["number"], "ok": colour in DYES}
        if not reply["ok"]:
            reply["body"] = ("That colour isn't on the loom yet. Please open a new issue titled `weave: ` plus one of: "
                             + ", ".join(DYES) + ".")
        else:
            mine = next((v for v in visitors if v["name"].lower() == name.lower()), None)
            if mine:
                mine["colour"] = colour
                reply["body"] = f"Your tile is now {colour}. Thanks for coming back!"
            else:
                visitors.append({"name": name, "colour": colour})
                reply["body"] = f"Your {colour} tile is woven in. You are visitor number {len(visitors):,}. Thank you!"
            reply["body"] += f"\n\nSee it on [the rug](https://github.com/{LOGIN}). It can take a few minutes to show up."
        replies.append(reply)
    return replies


def api(method, path, payload=None):
    request = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/{path}", json.dumps(payload).encode() if payload else None,
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json",
         "User-Agent": "profile-readme"}, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    if "--reply" in sys.argv:
        for reply in json.loads(REPLIES.read_text()):
            api("POST", f"issues/{reply['number']}/comments", {"body": reply["body"]})
            api("PATCH", f"issues/{reply['number']}",
                {"state": "closed", "state_reason": "completed" if reply["ok"] else "not_planned"})
        return
    visitors = json.loads(STORE.read_text())
    if "--draw" not in sys.argv:
        # Every open issue, not just the newest, so none is lost when runs overlap.
        issues = api("GET", "issues?state=open&sort=created&direction=asc&per_page=100")
        REPLIES.write_text(json.dumps(apply(issues, visitors)))
        STORE.write_text(json.dumps(visitors, indent=1) + "\n")
    render(visitors)


if __name__ == "__main__":
    main()
