# Renders and encodes the screenshots on the four theme pages (/themes/<theme>/).
#
# The landing page's gallery comes from the Play listing's renders (make_shots.py), but
# the listing only carries one board per theme. A theme page wants a handful of the same
# theme - its board, buying, the bank, a robbery - so this asks the game's own store-shot
# harness (CrazyPoly3/test/manual/preview_store_shot.tscn) for exactly those, bare, and
# re-encodes them the way make_shots.py does (_encode.py).
#
#     python tools/theme_shots.py            # render everything, then encode
#     python tools/theme_shots.py --encode   # encode what a previous run left in OUT
#
# then commit. Run from anywhere; the game repo is found beside this one (_paths.py).
#
# Some of the harness's shots do not fit Halloween, and are left out of its set on
# purpose: `card` and `deal` touch fixed cell numbers chosen on the classic layout, which
# on the Halloween board are Chance cells - the card comes out as the Chance help and the
# deal with a Chance popup over it. The online room and the hero picker stand in for them.
# Nor does `rob`: Trick or Treat stands where the bank robbery would.
import argparse
import json
import os
import sys
import tempfile

from _encode import save_shot
from _paths import GAME, SITE, require

# The full-size renders. Outside the site so they are never committed or served.
OUT = os.path.join(tempfile.gettempdir(), "neathippo_theme_shots")
DST = os.path.join(SITE, "assets", "themes")

# (file name, harness shot, reaction or None). The first of each is the theme's board:
# its card on the landing page and the big picture at the top of its page. The other four
# are the page's gallery - four, so the two-column grid is even. Halloween and Christmas have
# four more, their heroes' charged skills, for a gallery of their own, and Christmas one that
# stands alone, full width: a business the mice have gnawed.
THEMES = {
    "classic": [("board", "board", 3), ("buy", "buy", None), ("deal", "deal", None),
                ("rob", "rob", None), ("card", "card", None)],
    "halloween": [("board", "board", 2), ("heroes", "heroes", None),
                  ("lobby", "lobby", None), ("bank", "bank", None),
                  ("trick_or_treat", "trick_or_treat", None),
                  # The charged skills at work (the harness's hero_* shots).
                  ("skill_moon", "hero_fullmoon", None), ("skill_broom", "hero_broom", None),
                  ("skill_lantern", "hero_lantern", None),
                  ("skill_night", "hero_night", None)],
    "west": [("board", "board", 3), ("buy", "buy", None), ("deal", "deal", None),
             ("rob", "rob", None), ("card", "card", None)],
    # Christmas deals on Halloween's layout, so `card` and `deal` miss the same way, and
    # it has no bank robbery at all (the Fireplace stands there).
    "christmas": [("board", "board", 2), ("heroes", "heroes", None),
                  ("lobby", "lobby", None), ("bank", "bank", None), ("buy", "buy", None),
                  # The powers at work, and what the mice do (the harness's xmas_* shots).
                  ("skill_midnight", "xmas_midnight", None),
                  ("skill_freeze", "xmas_freeze", None),
                  ("skill_snowball", "xmas_snowball", None),
                  ("skill_escape", "xmas_escape", None), ("gnawed", "xmas_gnawed", None)],
}

# Seat 0's hero for each charged-skill shot (cp::Hero: 2 Pumpkin, 3 Witch, 5 Vampire;
# cp::ChristmasHero: 2 Snow Queen, 3 Snowman, 4 Elf, 5 Reindeer).
SKILL_HEROES = {"hero_fullmoon": 3, "hero_broom": 3, "hero_lantern": 2, "hero_night": 5,
                "xmas_midnight": 4, "xmas_freeze": 2, "xmas_snowball": 3, "xmas_escape": 5}


def render(only=()):
    tools = require(os.path.join(GAME, "tools"), "the game's tools folder")
    sys.path.insert(0, tools)
    import screenshots as ss  # noqa: E402 - the game's own job builder and Godot finder
    import run_godot
    from export import find_godot

    shots = [ss.Shot("%s_%s" % (theme, name), shot, theme, "", reaction)
             for theme, entries in THEMES.items() for name, shot, reaction in entries]
    if only:
        shots = [s for s in shots if s.name in only]
    batch = ss.build_jobs(shots, ["en"], ss.Path(OUT), "web", "1920x1080", 30,
                          caption=False)
    # The hero_* and xmas_* shots name the hero in seat 0, whose skill is on the board.
    for job in batch["shots"]:
        if job["shot"] in SKILL_HEROES:
            job["hero"] = SKILL_HEROES[job["shot"]]
    for job in batch["shots"]:
        os.makedirs(os.path.dirname(job["out"]), exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                     encoding="utf-8") as handle:
        json.dump(batch, handle, ensure_ascii=False)
    try:
        args = ["--path", str(ss.PROJECT_ROOT), ss.PREVIEW_SCENE, "--",
                "jobs=" + handle.name.replace("\\", "/")]
        # Off the desktop, muted: the harness has to run windowed to render at all.
        run_godot.run(find_godot(None), run_godot.muted(args), offscreen=True)
    finally:
        os.unlink(handle.name)


def encode():
    src_dir = os.path.join(OUT, "en", "web")
    total = 0
    for theme, entries in THEMES.items():
        os.makedirs(os.path.join(DST, theme), exist_ok=True)
        for name, _, _ in entries:
            src = require(os.path.join(src_dir, "%s_%s.png" % (theme, name)),
                          "the %s %s render" % (theme, name))
            page, full = save_shot(src, os.path.join(DST, theme, name))
            total += page
            print("%-10s %-13s %5.1f KB, full %5.1f KB" % (theme, name, page / 1024, full / 1024))
    print("\ntotal %.0f KB on the pages" % (total / 1024))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--encode", action="store_true",
                        help="only encode the renders a previous run left behind")
    parser.add_argument("--only", nargs="*", default=(),
                        help="render only these shots, e.g. halloween_skill_broom")
    args = parser.parse_args()
    if not args.encode:
        render(args.only)
    encode()
