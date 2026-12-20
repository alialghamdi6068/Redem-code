# Redeem Format Lab

Discord bot for generating fictional Minecraft-style test strings. Every generated string starts with `TEST-` and is **not a real redeem code**.

## Commands
- `/generate amount:100` — generate 1–1000 unique fictional strings.
- `/mystats` — view your generation totals.
- `/about` — explain the bot's limitations.

The generated batch has buttons for displaying a copyable text block and downloading TXT or CSV files. Discord does not let bots silently write to a user's clipboard, so use Discord's copy-text action after pressing **Copy batch**.

## Run locally or on a Python host
1. Python 3.12 or newer.
2. Install dependencies: `python -m pip install -r requirements.txt`
3. Set the environment variable `DISCORD_TOKEN` to your bot token.
4. Start: `python bot.py`

On Linux:
```bash
export DISCORD_TOKEN="YOUR_BOT_TOKEN"
python bot.py
```

Keep the token private. Never put it in source code or commit it to GitHub.

## Discord Developer Portal
Create an application and bot, then invite it to your server with the `bot` and `applications.commands` scopes. The bot needs no privileged gateway intents.

## Safety and scope
- Local fictional data only; TEST-prefixed strings cannot be redeemed.
- No website crawling, key checking, Microsoft/Minecraft API calls, account access, or redemption attempts.
- SQLite stores generation counts in `redeem_lab.db`.
