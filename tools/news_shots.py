# Renders and encodes the screenshots of the news articles (/news/<article>/), in every
# language the article is written in - a reader of the Ukrainian page sees a Ukrainian game.
#
# Like theme_shots.py, it asks the game's store-shot harness
# (CrazyPoly3/test/manual/preview_store_shot.tscn) for bare shots and encodes them the way
# every other picture here is (_encode.py).
#
#     python tools/news_shots.py teams            # render the article's shots, then encode
#     python tools/news_shots.py teams --encode   # encode what a previous run left in OUT
#
# then commit. An article keeps the pictures of the version it is about, so there is no
# need to run this for an old one when the game's look changes.
import argparse
import json
import os
import sys
import tempfile

from _encode import save_shot
from _paths import GAME, SITE, require

# The full-size renders. Outside the site so they are never committed or served.
OUT = os.path.join(tempfile.gettempdir(), "neathippo_news_shots")
DST = os.path.join(SITE, "assets", "news")

# `shots`: file name -> what its job asks of the harness. `board` is the big picture at the
# top of the page and on its card; the rest are the gallery - an even count, so the
# two-column grid has no gap.
ARTICLES = {
    "teams": {
        "langs": ["en", "uk"],
        "shots": {
            "board": {"shot": "board", "teams": True, "reaction": 3},
            "lobby": {"shot": "lobby", "teams": True},
            "buy": {"shot": "buy", "teams": True},
            "partner_deal": {"shot": "partner_deal", "teams": True},
            "partner_out": {"shot": "partner_out", "teams": True},
        },
    },
}


def render_path(article, lang, name):
    return os.path.join(OUT, article, lang, name + ".png")


def render(article):
    sys.path.insert(0, require(os.path.join(GAME, "tools"), "the game's tools folder"))
    import screenshots as ss  # noqa: E402 - the game's own Godot finder and player names
    import run_godot
    from export import find_godot

    jobs = []
    for lang in ARTICLES[article]["langs"]:
        for name, wants in ARTICLES[article]["shots"].items():
            out = render_path(article, lang, name)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            jobs.append({"name": name, "theme": "classic", "lang": lang, "label": article,
                         "names": ss.NAMES[lang], "out": out.replace("\\", "/"), **wants})
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                     encoding="utf-8") as handle:
        json.dump({"size": "1920x1080", "wait": 30, "shots": jobs}, handle,
                  ensure_ascii=False)
    try:
        args = ["--path", str(ss.PROJECT_ROOT), ss.PREVIEW_SCENE, "--",
                "jobs=" + handle.name.replace("\\", "/")]
        # Off the desktop, muted: the harness has to run windowed to render at all.
        run_godot.run(find_godot(None), run_godot.muted(args), offscreen=True)
    finally:
        os.unlink(handle.name)


def encode(article):
    for lang in ARTICLES[article]["langs"]:
        dst = os.path.join(DST, article, lang)
        os.makedirs(dst, exist_ok=True)
        for name in ARTICLES[article]["shots"]:
            src = require(render_path(article, lang, name), "the %s %s render" % (lang, name))
            page, full = save_shot(src, os.path.join(dst, name))
            print("%s %-13s %5.1f KB, full %5.1f KB" % (lang, name, page / 1024, full / 1024))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("article", choices=sorted(ARTICLES))
    parser.add_argument("--encode", action="store_true",
                        help="only encode the renders a previous run left behind")
    options = parser.parse_args()
    # Godot's log passes through here with the players' names in it, and a piped stdout on
    # Windows cannot write Cyrillic.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not options.encode:
        render(options.article)
    encode(options.article)
