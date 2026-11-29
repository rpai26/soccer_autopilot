"""Draws the square 1080x1080 post images. Only text and shapes we make ourselves —
no club logos, player photos or broadcast footage (those are copyrighted/trademarked)."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

from . import config
from .football import Match

SIZE = 1080
BG = (11, 46, 33)          # deep pitch green
PANEL = (20, 70, 50)
ACCENT = (190, 242, 100)   # lime
WHITE = (245, 247, 245)
MUTED = (160, 190, 175)

FONT_DIRS = [
    Path(__file__).resolve().parent.parent / "fonts",
    Path("/usr/share/fonts/truetype/dejavu"),
]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for d in FONT_DIRS:
        if (d / name).exists():
            return ImageFont.truetype(str(d / name), size)
    return ImageFont.load_default(size=size)


def _fit(draw, text, max_w, size, bold=True):
    """Shrink text until it fits the width."""
    while size > 18:
        f = font(size, bold)
        if draw.textlength(text, font=f) <= max_w:
            return f
        size -= 2
    return font(size, bold)


def _base(title: str, subtitle: str):
    img = Image.new("RGB", (SIZE, SIZE), BG)
    d = ImageDraw.Draw(img)
    # subtle pitch lines
    d.ellipse((SIZE / 2 - 260, SIZE / 2 - 260, SIZE / 2 + 260, SIZE / 2 + 260), outline=(18, 60, 43), width=6)
    d.line((0, SIZE / 2, SIZE, SIZE / 2), fill=(18, 60, 43), width=6)
    # header
    d.rectangle((0, 0, SIZE, 12), fill=ACCENT)
    d.text((70, 70), title.upper(), font=_fit(d, title.upper(), SIZE - 140, 64), fill=WHITE)
    d.text((70, 155), subtitle, font=font(34), fill=ACCENT)
    # footer
    d.text((70, SIZE - 90), f"{config.BRAND_NAME}  ·  {config.HANDLE}", font=font(28), fill=MUTED)
    return img, d


def _save(img: Image.Image, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)
    return out


def fixtures_card(matches: list[Match], day_label: str, out: Path) -> Path:
    img, d = _base(f"Today in the {config.COMPETITION_NAME}", day_label)
    tz = ZoneInfo(config.DISPLAY_TZ)
    shown = matches[:8]
    row_h = 92
    y = 250
    for m in shown:
        d.rounded_rectangle((60, y, SIZE - 60, y + row_h - 14), radius=18, fill=PANEL)
        t = m.kickoff.astimezone(tz).strftime("%-I:%M %p")
        d.text((90, y + 22), t, font=font(32, True), fill=ACCENT)
        teams = f"{m.home}  vs  {m.away}"
        d.text((300, y + 22), teams, font=_fit(d, teams, SIZE - 400, 34), fill=WHITE)
        y += row_h
    if len(matches) > len(shown):
        d.text((70, y + 10), f"+ {len(matches) - len(shown)} more", font=font(28), fill=MUTED)
    tzname = datetime.now(tz).strftime("%Z")
    d.text((SIZE - 70, SIZE - 90), f"Times {tzname}", font=font(28), fill=MUTED, anchor="ra")
    return _save(img, out)


def result_card(m: Match, out: Path) -> Path:
    img, d = _base("Full time", config.COMPETITION_NAME)
    cx = SIZE // 2
    d.rounded_rectangle((60, 300, SIZE - 60, 760), radius=30, fill=PANEL)
    home_f = _fit(d, m.home, 380, 52)
    away_f = _fit(d, m.away, 380, 52)
    d.text((cx - 250, 400), m.home, font=home_f, fill=WHITE, anchor="mm")
    d.text((cx + 250, 400), m.away, font=away_f, fill=WHITE, anchor="mm")
    d.text((cx - 250, 570), str(m.home_goals), font=font(190, True), fill=ACCENT, anchor="mm")
    d.rounded_rectangle((cx - 30, 562, cx + 30, 578), radius=6, fill=MUTED)  # dash as a shape: works with any font
    d.text((cx + 250, 570), str(m.away_goals), font=font(190, True), fill=ACCENT, anchor="mm")
    if m.home_goals > m.away_goals:
        verdict = f"{m.home} take the win"
    elif m.home_goals < m.away_goals:
        verdict = f"{m.away} win away"
    else:
        verdict = "Points shared"
    d.text((cx, 840), verdict, font=_fit(d, verdict, SIZE - 140, 40, bold=False), fill=WHITE, anchor="mm")
    return _save(img, out)


def table_card(rows: list[dict], out: Path) -> Path:
    img, d = _base(f"{config.COMPETITION_NAME} table", "Top 10 this week")
    y = 245
    hdr = font(26, True)
    for x, label in ((90, "#"), (160, "TEAM"), (720, "P"), (820, "GD"), (930, "PTS")):
        d.text((x, y), label, font=hdr, fill=MUTED)
    y += 50
    for r in rows:
        fill = PANEL if r["pos"] % 2 else BG
        d.rounded_rectangle((60, y - 8, SIZE - 60, y + 58), radius=12, fill=fill)
        d.text((90, y + 6), str(r["pos"]), font=font(32, True), fill=ACCENT if r["pos"] <= 4 else WHITE)
        d.text((160, y + 6), r["team"], font=_fit(d, r["team"], 520, 32, bold=False), fill=WHITE)
        d.text((720, y + 6), str(r["played"]), font=font(32), fill=WHITE)
        gd = f"{r['gd']:+d}" if r["gd"] else "0"
        d.text((820, y + 6), gd, font=font(32), fill=WHITE)
        d.text((930, y + 6), str(r["pts"]), font=font(32, True), fill=ACCENT)
        y += 66
    return _save(img, out)
