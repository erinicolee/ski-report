"""Post today's files to Instagram: carousel (cover + one card per mountain), Story, Reel.

    python publish.py out/2026-12-20 https://raw.githubusercontent.com/<you>/<repo>/main/out/2026-12-20
Set DRY_RUN=1 to print what would be posted without posting.
"""
import os
import sys
from pathlib import Path

from skireport import instagram


def main(folder, base_url):
    folder = Path(folder)
    cap = (folder / "caption.txt").read_text()
    base, _, stamp = base_url.partition("|")
    base = base.rstrip("/")
    q = f"?v={stamp}" if stamp else ""   # unique address per run, so no cache can serve an older file
    cards = sorted(folder.glob("card-*.jpg"), key=lambda p: int(p.stem.split("-")[1]))
    card_urls = [f"{base}/{p.name}{q}" for p in cards]
    if os.environ.get("DRY_RUN", "1") != "0":
        print("DRY RUN (set DRY_RUN=0 to post). Would post:")
        print("  carousel " + "\n           ".join(card_urls))
        print(f"  story    {base}/story.jpg\n  reel     {base}/reel.mp4\n---\n{cap}")
        return
    if card_urls:
        print("carousel", instagram.post_carousel(card_urls, cap))
    else:
        print("feed", instagram.post_feed(f"{base}/post.jpg{q}", cap))
    print("story", instagram.post_story(f"{base}/story.jpg{q}"))
    print("reel", instagram.post_reel(f"{base}/reel.mp4{q}", cap))


if __name__ == "__main__":
    main(*sys.argv[1:3])
