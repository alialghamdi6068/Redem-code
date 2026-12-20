# Redeem Format Lab

A Discord bot that generates **fictional test strings** in a Minecraft-style 5x5 format. Generated strings are deliberately prefixed with `TEST-` and are not real redeem codes.

## Features
- `/generate amount:` Generate 1–1000 fictional test strings.
- SQLite history and per-user generation statistics.
- Buttons to reveal a batch and download it as TXT or CSV.
- Admin-only configuration is not required; generation is rate-limited per user.
- No web crawling, Microsoft/Minecraft requests, code validation, account access, or redemption attempts.

> Discord bots cannot write to a user's clipboard. The **Show batch** button displays a copyable code block; use Discord's Copy Text action.

## Setup
1. Use Python 3.12 or newer.
2. Install dependencies: `pip install -r requirements.txt`
3. Set `DISCORD_TOKEN` in your environment.
4. Run: `python bot.py`

Never commit your bot token.
