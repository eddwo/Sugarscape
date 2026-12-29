"""Copies world.js into the island page, so the page stays one file that works anywhere.

    python update_island.py         run this after changing world.js

Change the rules in world.js, not in the page: whatever is between the two markers is replaced.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE, RULES = HERE / "island_look_test.html", HERE / "world.js"
START, END = "/* >>> world.js, copied in by update_island.py */\n", "/* <<< end of world.js */\n"


def parts():
    """The page before, between and after the markers."""
    page = PAGE.read_text(encoding="utf-8")
    if page.count(START) != 1 or page.count(END) != 1:
        raise SystemExit(f"Couldn't find the two world.js markers in {PAGE.name}, so nothing was changed.")
    before, rest = page.split(START)
    between, after = rest.split(END)
    return before, between, after


def up_to_date():
    return parts()[1] == RULES.read_text(encoding="utf-8")


if __name__ == "__main__":
    before, between, after = parts()
    rules = RULES.read_text(encoding="utf-8")
    if "</script" in rules:
        raise SystemExit("world.js contains a closing script tag, which would break the page. Nothing was changed.")
    if between == rules:
        print(f"{PAGE.name} already has the current world.js.")
    else:
        PAGE.write_text(before + START + rules + END + after, encoding="utf-8")
        print(f"Copied world.js into {PAGE.name}.")
