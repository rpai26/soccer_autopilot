"""Instagram API calls. Needs an Instagram Professional (Business/Creator) account.

Two kinds of token work:
  * Instagram Login token (starts with "IG...") -> graph.instagram.com, no Facebook Page needed
  * Facebook Login token  (starts with "EAA...") -> graph.facebook.com, account linked to a Facebook Page
"""
import json
import time
from pathlib import Path

import requests

from . import config

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"


def _instagram_login() -> bool:
    return (config.IG_ACCESS_TOKEN or "").startswith("IG")


def _url(path: str) -> str:
    host = "graph.instagram.com" if _instagram_login() else "graph.facebook.com"
    return f"https://{host}/{config.GRAPH_API_VERSION}/{path.lstrip('/')}"


def _call(method: str, path: str, **params) -> dict:
    if not config.IG_ACCESS_TOKEN:
        raise RuntimeError("IG_ACCESS_TOKEN not set")
    params["access_token"] = config.IG_ACCESS_TOKEN
    resp = requests.request(method, _url(path), params=params, timeout=30)
    if resp.status_code >= 400:
        hint = ""
        if "Cannot parse access token" in resp.text:
            t = config.IG_ACCESS_TOKEN
            hint = (f"\nHint: the saved IG_ACCESS_TOKEN is {len(t)} characters, starts with {t[:2]!r}, "
                    f"has spaces: {' ' in t}. A real token is ~150-250 characters starting with 'IG' or 'EAA'.")
        raise RuntimeError(f"Instagram API {resp.status_code}: {resp.text[:400]}{hint}")
    return resp.json()


_USER_ID: str | None = None


def user_id() -> str:
    """The numeric Instagram account ID. If IG_USER_ID isn't a number (e.g. it's the
    @username), find it through the Facebook Pages the token can see."""
    global _USER_ID
    if _USER_ID:
        return _USER_ID
    given = (config.IG_USER_ID or "").lstrip("@")
    if given.isdigit():
        _USER_ID = given
        return _USER_ID
    want = (given or config.HANDLE.lstrip("@")).lower()
    if _instagram_login():  # the token belongs to exactly one Instagram account
        me = _call("GET", "me", fields="user_id,username")
        _USER_ID = str(me.get("user_id") or me["id"])
        print(f"Instagram @{me.get('username')} has user ID {_USER_ID}")
        if me.get("username", "").lower() != want:
            print(f"WARNING: token is for @{me.get('username')}, expected @{want}")
        return _USER_ID
    pages = _call("GET", "me/accounts", fields="name,instagram_business_account{id,username}").get("data", [])
    found = [p["instagram_business_account"] for p in pages if p.get("instagram_business_account")]
    for acct in found:
        if acct.get("username", "").lower() == want:
            _USER_ID = acct["id"]
            print(f"Instagram @{acct['username']} has user ID {_USER_ID}")
            return _USER_ID
    raise RuntimeError(
        f"No Instagram professional account @{want} is linked to a Facebook Page this token can see. "
        f"Pages found: {[p.get('name') for p in pages]}; Instagram accounts: {[a.get('username') for a in found]}"
    )


# --- Posting ---------------------------------------------------------------
def publish_image(image_url: str, caption: str) -> str:
    container = _call("POST", f"{user_id()}/media", image_url=image_url, caption=caption)["id"]
    for _ in range(12):  # wait up to ~60s for Instagram to fetch the image
        status = _call("GET", container, fields="status_code").get("status_code")
        if status == "FINISHED":
            break
        if status == "ERROR":
            raise RuntimeError(f"Instagram could not process {image_url}")
        time.sleep(5)
    return _call("POST", f"{user_id()}/media_publish", creation_id=container)["id"]


# --- Comments --------------------------------------------------------------
def own_username() -> str:
    if config.USE_SAMPLE_DATA:
        return config.HANDLE.lstrip("@")
    return _call("GET", user_id(), fields="username")["username"]


def recent_media(limit: int) -> list[dict]:
    if config.USE_SAMPLE_DATA:
        return [{"id": "sample_media_1", "caption": "FT: Arsenal 2–1 Chelsea"}]
    return _call("GET", f"{user_id()}/media", fields="id,caption,timestamp", limit=limit).get("data", [])


def comments(media_id: str) -> list[dict]:
    if config.USE_SAMPLE_DATA:
        return json.loads((SAMPLE_DIR / "comments.json").read_text())
    return _call("GET", f"{media_id}/comments", fields="id,text,username,timestamp", limit=50).get("data", [])


def reply(comment_id: str, message: str) -> str:
    return _call("POST", f"{comment_id}/replies", message=message)["id"]


def hide(comment_id: str) -> None:
    _call("POST", comment_id, hide="true")
