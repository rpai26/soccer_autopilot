# Soccer Autopilot ⚽

A robot sports reporter for Instagram. It:

1. **Posts by itself.** Today's fixtures each morning, a full-time card after every match, and the league table every Monday.
2. **Reads comments.** Spam gets hidden, trolls get ignored, and questions and friendly comments get a short AI reply.
3. **Asks you first.** In `draft` mode every reply is sent to your phone on Telegram. You answer `ok 12`, `skip 12` or `edit 12 your text`.

It all runs free on GitHub Actions. You don't need a server.

```
football-data.org ──► card images + captions ──► Instagram post
Instagram comments ──► sort (spam / troll / question / friendly) ──► AI draft ──► Telegram ──► you approve ──► reply
```

## Try it on your computer first (no accounts needed)

```bash
pip install -r requirements.txt
export USE_SAMPLE_DATA=1 DRY_RUN=1
python -m bot.post_job render --mode results   # draws cards into docs/cards/
python -m bot.post_job publish                  # prints what it WOULD post
python -m bot.comments_job                      # shows how comments get sorted
```

Run `echo '{}' > state/state.json` to reset the bot's memory after testing.

## Going live: setup checklist

| # | What | Where |
|---|------|-------|
| 1 | Free API key for soccer data | football-data.org → register |
| 2 | Instagram **Professional** (Business/Creator) account. No Facebook Page needed | Instagram app settings |
| 3 | Meta developer app with the **Instagram** product → "API setup with Instagram login". Generate a token (starts with `IG`). `IG_USER_ID` can just be your @username, because the bot looks up the number | developers.facebook.com |
| 4 | Anthropic API key (for sorting comments and writing replies) | console.anthropic.com |
| 5 | Telegram bot via **@BotFather**, then message your bot once and get your chat ID | Telegram |
| 6 | **Public** GitHub repo with this code. Instagram downloads the card images from it | github.com |
| 7 | Add the secrets below under Settings → Secrets and variables → Actions | GitHub |

**Secrets:** `FOOTBALL_DATA_API_KEY`, `IG_USER_ID`, `IG_ACCESS_TOKEN`, `ANTHROPIC_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`

**Variables (optional):** `COMPETITION` (PL, PD, SA, BL1, FL1, CL), `COMPETITION_NAME`, `BRAND_NAME`, `HANDLE`, `REPLY_MODE` (`draft` / `auto` / `off`), `DRY_RUN` (`1` = practice mode)

The workflows start in practice mode (`DRY_RUN` defaults to `1`). Run each workflow by hand from the Actions tab and read the logs. Once the output looks right, add the variable `DRY_RUN=0` to go live.

## Brakes built in

- **Score guardrail.** A result is only posted if the match is FINISHED and both scores look sane.
- **No repeats.** `state/state.json` remembers everything it posted or replied to.
- **Flood limits.** At most 3 result posts and 5 replies per run.
- **Doesn't answer everything.** It replies to only about 60% of friendly comments, which looks more human.
- **Reply safety filter.** Replies with no betting, links, injury or transfer claims, and nothing over 220 characters. Uncertain classification means no reply.
- **Never replies to itself, and never replies to trolls.**
- **Your-own-graphics only.** No club logos, player photos or match footage.

## Things to check (they change over time)

- **Instagram token expiry.** Long-lived tokens expire, typically after about 60 days. Put a renewal reminder on your calendar or the bot goes quiet.
- **Instagram publishing limits and API permissions.** Check Meta's current docs.
- **football-data.org free tier.** Which leagues are included and the rate limits.
- **Platform automation rules.** Only reply on your own posts. Never DM people or comment on other accounts automatically.

## Files

```
bot/config.py        settings (env vars)
bot/football.py      fixtures, results, table + score guardrail
bot/cards.py         draws the 1080x1080 images
bot/captions.py      caption templates
bot/instagram.py     post, read comments, reply, hide
bot/ai.py            sort comments, write safe replies
bot/telegram.py      send drafts to your phone, read ok/skip/edit
bot/post_job.py      render + publish posts
bot/comments_job.py  the comment loop
.github/workflows/   the schedules
state/state.json     the bot's memory
```
