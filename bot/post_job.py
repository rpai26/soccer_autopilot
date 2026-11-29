"""Makes and publishes posts.

  python -m bot.post_job render --mode fixtures|results|table
  python -m bot.post_job publish

'render' draws images into docs/cards/ and queues them. GitHub Actions then pushes
the images so they have a public URL, and 'publish' hands that URL to Instagram.
"""
import argparse
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import captions, cards, config, football, instagram, state as st

CARDS_DIR = Path(__file__).resolve().parent.parent / "docs" / "cards"


def _slug(key: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", key)


def _queue(s: dict, key: str, image: Path, caption: str) -> None:
    s["pending_posts"].append({"key": key, "image": image.name, "caption": caption})
    print(f"queued {key} -> {image.name}")


def render(mode: str) -> None:
    s = st.load()
    taken = set(s["posted"]) | {p["key"] for p in s["pending_posts"]}
    tz = ZoneInfo(config.DISPLAY_TZ)
    now_local = datetime.now(tz)

    if mode == "fixtures":
        key = f"fixtures:{config.COMPETITION}:{now_local.date()}"
        if key not in taken:
            start = now_local.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
            todays = [m for m in football.matches_between(start, start + timedelta(days=1))
                      if m.status in ("SCHEDULED", "TIMED")]
            todays.sort(key=lambda m: m.kickoff)
            if todays:
                label = now_local.strftime("%A, %B %-d")
                img = cards.fixtures_card(todays, label, CARDS_DIR / f"{_slug(key)}.png")
                _queue(s, key, img, captions.fixtures(todays, label))
            else:
                print("no fixtures today")

    elif mode == "results":
        added = 0
        for m in football.recent_results():
            key = f"result:{m.id}"
            if key in taken:
                continue
            if added >= config.MAX_RESULT_POSTS_PER_RUN:
                break  # don't flood followers; the rest go out next run
            img = cards.result_card(m, CARDS_DIR / f"{_slug(key)}.png")
            _queue(s, key, img, captions.result(m))
            added += 1
        if not added:
            print("no new results")

    elif mode == "table":
        year, week, _ = now_local.isocalendar()
        key = f"table:{config.COMPETITION}:{year}-W{week}"
        if key not in taken:
            rows = football.standings()
            if rows:
                img = cards.table_card(rows, CARDS_DIR / f"{_slug(key)}.png")
                _queue(s, key, img, captions.table(rows))
    else:
        raise SystemExit(f"unknown mode {mode}")

    st.save(s)


def publish() -> None:
    s = st.load()
    for p in list(s["pending_posts"]):
        if config.DRY_RUN:
            print(f"[dry-run] would post {p['image']}:\n{p['caption']}\n")
            continue
        if not config.PUBLIC_IMAGE_BASE_URL:
            raise SystemExit("PUBLIC_IMAGE_BASE_URL is not set")
        url = f"{config.PUBLIC_IMAGE_BASE_URL.rstrip('/')}/{p['image']}"
        try:
            media_id = instagram.publish_image(url, p["caption"])
        except Exception as exc:  # stays queued; tried again next run
            print(f"FAILED {p['key']}: {exc}")
            continue
        s["posted"].append(p["key"])
        s["pending_posts"].remove(p)
        st.save(s)  # save after every post so a crash never double-posts
        print(f"posted {p['key']} as {media_id}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["render", "publish"])
    ap.add_argument("--mode", choices=["fixtures", "results", "table"])
    args = ap.parse_args()
    if args.action == "render":
        if not args.mode:
            ap.error("render needs --mode")
        render(args.mode)
    else:
        publish()


if __name__ == "__main__":
    main()
