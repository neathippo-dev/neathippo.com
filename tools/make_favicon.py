# Builds the site's icons from the game's own launcher icon (CrazyPoly3/media/icons).
#
#     python tools/make_favicon.py
#
# then commit. Three files at the site root, which _layouts/default.html links:
#
#   favicon.ico           16/32/48 px. Browsers and crawlers ask for /favicon.ico on
#                         their own, whatever the page links, so it has to exist there.
#   favicon-32.png        the tab icon a modern browser picks from the <link>.
#   apple-touch-icon.png  180x180, for "Add to Home Screen" on iOS.
#
# The tab icons are icon_192.png - the game's legacy launcher icon, rounded corners and
# all, which is what the game shows as its window icon too (project.godot config/icon).
# iOS cannot use that one: it rounds the corners itself and fills anything transparent
# with black. So the touch icon is built from the Android adaptive layers instead -
# background under foreground, 432px - cropped to the middle 72 of their 108dp, which is
# the part a launcher shows and frames the robot exactly as icon_192 does. Square and
# opaque, as Apple wants it.
import os

from PIL import Image

from _paths import GAME, SITE, require

ICONS = os.path.join(GAME, "media", "icons")

legacy = Image.open(require(os.path.join(ICONS, "icon_192.png"), "the game's icon")
                    ).convert("RGBA")

legacy.save(os.path.join(SITE, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
legacy.resize((32, 32), Image.LANCZOS).save(os.path.join(SITE, "favicon-32.png"),
                                            optimize=True)

background = Image.open(require(os.path.join(ICONS, "icon_adaptive_background.png"),
                                "the adaptive icon's background")).convert("RGBA")
foreground = Image.open(require(os.path.join(ICONS, "icon_adaptive_foreground.png"),
                                "the adaptive icon's foreground")).convert("RGBA")
full = Image.alpha_composite(background, foreground)
inner = full.width * 72 // 108
edge = (full.width - inner) // 2
touch = full.crop((edge, edge, edge + inner, edge + inner)).convert("RGB")
touch.resize((180, 180), Image.LANCZOS).save(os.path.join(SITE, "apple-touch-icon.png"),
                                             optimize=True)

for name in ("favicon.ico", "favicon-32.png", "apple-touch-icon.png"):
    print("%-22s %5.1f KB" % (name, os.path.getsize(os.path.join(SITE, name)) / 1024))
