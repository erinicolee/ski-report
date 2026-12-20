"""Publish to Instagram with the Instagram API (Instagram Login).

Needs an Instagram professional account in a Meta business portfolio, plus:
  IG_USER_ID       the Instagram account id shown in Business settings (17841...)
  IG_ACCESS_TOKEN  a system-user token with instagram_basic + instagram_content_publish
                   (or an Instagram-login token; set IG_API_HOST=graph.instagram.com)
Instagram fetches media from a public URL, so post.jpg / story.jpg / reel.mp4
must already be online (the GitHub workflow commits them to the repo first).
"""
import os
import time

import requests

API = f"https://{os.environ.get('IG_API_HOST', 'graph.facebook.com')}/v23.0"


def _call(method, path, **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    r = requests.request(method, f"{API}/{path}", data=params if method == "POST" else None,
                         params=None if method == "POST" else params, timeout=60)
    if not r.ok:
        raise RuntimeError(f"Instagram {path}: {r.status_code} {r.text[:300]}")
    return r.json()


def _wait(container, timeout_s=300):
    end = time.time() + timeout_s
    while time.time() < end:
        st = _call("GET", container, fields="status_code,status")
        if st.get("status_code") == "FINISHED":
            return
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process media: {st}")
        time.sleep(10)
    raise TimeoutError("Instagram took too long to process the media")


def _publish(**params):
    user = os.environ["IG_USER_ID"]
    container = _call("POST", f"{user}/media", **params)["id"]
    _wait(container)
    return _call("POST", f"{user}/media_publish", creation_id=container)["id"]


def post_feed(image_url, caption):
    return _publish(image_url=image_url, caption=caption)


def post_story(image_url):
    return _publish(image_url=image_url, media_type="STORIES")


def post_reel(video_url, caption, share_to_feed=False):
    return _publish(video_url=video_url, media_type="REELS", caption=caption,
                    share_to_feed="true" if share_to_feed else "false")


def post_carousel(image_urls, caption):
    """Up to 10 images swiped left to right; the first is the cover."""
    user = os.environ["IG_USER_ID"]
    children = []
    for url in image_urls[:10]:
        cid = _call("POST", f"{user}/media", image_url=url, is_carousel_item="true")["id"]
        _wait(cid)
        children.append(cid)
    return _publish(media_type="CAROUSEL", children=",".join(children), caption=caption)
