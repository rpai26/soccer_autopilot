"""Instagram Graph API calls (needs an Instagram Professional account linked to a Facebook Page)."""
import json
import time
from pathlib import Path

import requests

from . import config

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"


def _url(path: str) -> str:
    return f"https://graph.facebook.com/{config.GRAPH_API_VERSION}/{path.lstrip('/')}"


def _call(method: str, path: str, **params) -> dict:
    if not (config.IG_USER_ID and config.IG_ACCESS_TOKEN):
        raise RuntimeError("IG_USER_ID / IG_ACCESS_TOKEN not set")
    params["access_token"] = config.IG_ACCESS_TOKEN
    resp = requests.request(method, _url(path), params=params, timeout=30)
    if resp.status_code >= 400:
        raise RuntimeError(f"Instagram API {resp.status_code}: {resp.text[:400]}")
    return resp.json()


# --- Posting ---------------------------------------------------------------
def publish_image(image_url: str, caption: str) -> str:
    container = _call("POST", f"{config.IG_USER_ID}/media", image_url=image_url, caption=caption)["id"]
    for _ in range(12):  # wait up to ~60s for Instagram to fetch the image
        status = _call("GET", container, fields="status_code").get("status_code")
        if status == "FINISHED":
            break
        if status == "ERROR":
            raise RuntimeError(f"Instagram could not process {image_url}")
        time.sleep(5)
    return _call("POST", f"{config.IG_USER_ID}/media_publish", creation_id=container)["id"]


# --- Comments --------------------------------------------------------------
def own_username() -> str:
    if config.USE_SAMPLE_DATA:
        return config.HANDLE.lstrip("@")
    return _call("GET", config.IG_USER_ID, fields="username")["username"]


def recent_media(limit: int) -> list[dict]:
    if config.USE_SAMPLE_DATA:
        return [{"id": "sample_media_1", "caption": "FT: Arsenal 2–1 Chelsea"}]
    return _call("GET", f"{config.IG_USER_ID}/media", fields="id,caption,timestamp", limit=limit).get("data", [])


def comments(media_id: str) -> list[dict]:
    if config.USE_SAMPLE_DATA:
        return json.loads((SAMPLE_DIR / "comments.json").read_text())
    return _call("GET", f"{media_id}/comments", fields="id,text,username,timestamp", limit=50).get("data", [])


def reply(comment_id: str, message: str) -> str:
    return _call("POST", f"{comment_id}/replies", message=message)["id"]


def hide(comment_id: str) -> None:
    _call("POST", comment_id, hide="true")
