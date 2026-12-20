"""Post today's files to Instagram: feed post, Story, Reel.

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
    base = base_url.rstrip("/")
    if os.environ.get("DRY_RUN", "1") != "0":
        print("DRY RUN (set DRY_RUN=0 to post). Would post:")
        print(f"  feed  {base}/post.jpg\n  story {base}/story.jpg\n  reel  {base}/reel.mp4\n---\n{cap}")
        return
    print("feed", instagram.post_feed(f"{base}/post.jpg", cap))
    print("story", instagram.post_story(f"{base}/story.jpg"))
    print("reel", instagram.post_reel(f"{base}/reel.mp4", cap))


if __name__ == "__main__":
    main(*sys.argv[1:3])
