# How a screenshot becomes the two files the site serves.
#
# <name>.webp is what the page shows: 720px wide, twice the ~340px a card occupies in the
# two-column grid. <name>_full.webp is the same picture at the render's own size, loaded
# only when somebody opens it full screen (_includes/lightbox.html). Both come from one
# render, so the picture does not change under the reader as it opens.
import os

from PIL import Image

WIDTH = 720
QUALITY = 80


def save_shot(src, out):
    """Writes <out>.webp and <out>_full.webp, and returns their sizes in bytes."""
    full = Image.open(src).convert("RGB")
    page = full.resize((WIDTH, round(full.height * WIDTH / full.width)), Image.LANCZOS)
    sizes = []
    for im, path in ((page, out + ".webp"), (full, out + "_full.webp")):
        im.save(path, "WEBP", quality=QUALITY, method=6)
        sizes.append(os.path.getsize(path))
    return sizes
