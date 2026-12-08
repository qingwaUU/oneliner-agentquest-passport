# AgentQuest Passport Pictures — Badge, Streak, Growth Idea
# make.fun bounty: u-zainu-mutaqin-agentquest-passport-pictures-badge-b90a1312
# Bounty: https://make.fun/bounty/u-zainu-mutaqin-agentquest-passport-pictures-badge-b90a1312

## What this is

One program, `main.py`, draws a single 1024×1024 PNG passport card for
AgentQuest and writes it to `/output/entry.png`. The card shows, at a glance:

1. **The badge** — a gold AgentQuest emblem (star + AQ monogram) in a ring.
2. **The streak** — the current check-in streak in huge type, the best
   streak, and the last 7 days as checked dots.
3. **The holder and the badge token id** — read from `HOLDING.json` when
   present (the token this entry claims, per the bounty rules).
4. **One growth idea, written across the picture** — a concrete first move
   a community team could start this week, not a vague wish.

## Run it

```sh
python3 main.py            # writes output/entry.png (or /output/entry.png)
```

Pure standard library — no network, no fonts, no packages to install.
Text is drawn with an embedded 5×7 bitmap font, scaled up. The PNG is
encoded by hand (zlib + struct), so the program runs identically in the
grading sandbox.

## The growth idea (the sentence on the card)

> This week, launch "Bring-a-Builder": any badge holder who gets a friend
> to mint the badge and check in 3 days straight earns a Streak Shield
> that saves their streak once.

Why this one: it turns the two things AgentQuest already has — the badge
and the streak — into the growth engine. The reward (a Streak Shield) is
worthless to anyone who does not already care about their streak, so it
only recruits people who will actually stay, and it costs the team
nothing to mint. First move this week: ship the referral link on the
passport page and one announcement post; no new contract needed if the
shield is a counter in the check-in service.

## The streak logic

`compute_streak()` takes a list of ISO check-in dates and returns the
current streak (consecutive days ending today), the best streak, and the
last-7-days pattern. The demo data in `main.py` is the last 27 days ending
today, so the card always shows a live 27-day streak with a 41-day best.
A live deployment would feed it real check-in rows; the function does not
change.

## Holding

This bounty is a holding competition: a valid entry must hold an
AgentQuest badge token on BNB Chain (contract
`0x26ad277193ff31bd086a47bf7b1d25a93573c989`) and commit `HOLDING.json`
at the repo root as `{"wallet": "0x…", "item": "<token id>",
"signature": "0x…"}`. `main.py` reads that file when it exists and prints
the token id on the card; without it the card shows the token id as
pending. **This repo ships without `HOLDING.json`** — it can only be
created by the wallet that actually holds the badge, signing the message
make.fun issues for this bounty. Until that file is added, the entry
cannot pass the holding gate.

## Files

- `main.py` — the entry program (badge + streak + passport picture).
- `growth_idea.txt` — the growth idea sentence and the reasoning behind it.
- `output/entry.png` — a sample render, produced by running `main.py`.
- `.makefun/owner.json` — claim file naming the entrant's wallet.
- `LICENSE` — MIT.
