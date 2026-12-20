import csv
import io
import os
import random
import sqlite3
import string
import time
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

TOKEN = os.getenv("DISCORD_TOKEN")
DB_PATH = os.getenv("DATABASE_PATH", "redeem_lab.db")
MAX_BATCH = 1000
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ2346789"
COOLDOWN_SECONDS = 8

if not TOKEN:
    raise RuntimeError("Set the DISCORD_TOKEN environment variable before starting the bot.")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS batches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        amount INTEGER NOT NULL,
        created_at TEXT NOT NULL
    )""")
    conn.commit()
    return conn

def make_test_code():
    # Explicit TEST marker prevents confusion with redeemable product keys.
    groups = ["".join(random.choices(ALPHABET, k=5)) for _ in range(5)]
    return "TEST-" + "-".join(groups)

def save_batch(user_id: int, amount: int):
    with db() as conn:
        conn.execute(
            "INSERT INTO batches(user_id, amount, created_at) VALUES (?, ?, ?)",
            (str(user_id), amount, datetime.now(timezone.utc).isoformat())
        )

def user_stats(user_id: int):
    with db() as conn:
        row = conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM batches WHERE user_id=?",
            (str(user_id),)
        ).fetchone()
    return row

class BatchView(discord.ui.View):
    def __init__(self, codes: list[str], owner_id: int):
        super().__init__(timeout=300)
        self.codes = codes
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "هذي الدفعة مو لك.", ephemeral=True
            )
            return False
        return True

    @discord.ui.button(label="Copy batch", style=discord.ButtonStyle.primary, emoji="📋")
    async def show_batch(self, interaction: discord.Interaction, button: discord.ui.Button):
        text = "\n".join(self.codes)
        # Keep the response under Discord's message limit.
        if len(text) > 1850:
            text = text[:1800] + "\n... باقي الأكواد موجودة بملف TXT."
        await interaction.response.send_message(
            f"**TEST DATA ONLY — NOT REDEEMABLE**\n```text\n{text}\n```",
            ephemeral=True
        )

    @discord.ui.button(label="Download TXT", style=discord.ButtonStyle.success, emoji="📄")
    async def download_txt(self, interaction: discord.Interaction, button: discord.ui.Button):
        data = "\n".join(self.codes).encode("utf-8")
        file = discord.File(io.BytesIO(data), filename="fictional-test-codes.txt")
        await interaction.response.send_message(
            "ملف نصوص تجريبية فقط:", file=file, ephemeral=True
        )

    @discord.ui.button(label="Download CSV", style=discord.ButtonStyle.secondary, emoji="📊")
    async def download_csv(self, interaction: discord.Interaction, button: discord.ui.Button):
        stream = io.StringIO()
        writer = csv.writer(stream)
        writer.writerow(["test_string", "status"])
        writer.writerows((code, "FICTIONAL_NOT_REDEEMABLE") for code in self.codes)
        file = discord.File(
            io.BytesIO(stream.getvalue().encode("utf-8-sig")),
            filename="fictional-test-codes.csv"
        )
        await interaction.response.send_message(
            "ملف CSV تجريبي فقط:", file=file, ephemeral=True
        )

class RedeemLab(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)
        self.last_used = {}

    async def setup_hook(self):
        await self.tree.sync()

bot = RedeemLab()

@bot.event
async def on_ready():
    print(f"Redeem Format Lab online as {bot.user}")

@bot.tree.command(name="generate", description="Generate fictional Minecraft-style test strings")
@app_commands.describe(amount="Number of fictional strings (1–1000)")
async def generate(interaction: discord.Interaction, amount: app_commands.Range[int, 1, MAX_BATCH]):
    now = time.monotonic()
    previous = bot.last_used.get(interaction.user.id, 0)
    if now - previous < COOLDOWN_SECONDS:
        wait = int(COOLDOWN_SECONDS - (now - previous)) + 1
        await interaction.response.send_message(
            f"انتظر {wait} ثواني قبل الدفعة الجاية.", ephemeral=True
        )
        return

    bot.last_used[interaction.user.id] = now
    codes = []\n    seen = set()\n    while len(codes) < amount:\n        candidate = make_test_code()\n        if candidate not in seen:\n            seen.add(candidate)\n            codes.append(candidate)
    save_batch(interaction.user.id, amount)

    embed = discord.Embed(
        title="🧪 Fictional test batch",
        description=(
            f"Generated **{amount:,}** local test strings.\n"
            "**These are not real keys and cannot be redeemed.**"
        ),
        color=discord.Color.blurple()
    )
    embed.add_field(name="Format", value="TEST-XXXXX-XXXXX-XXXXX-XXXXX-XXXXX", inline=False)
    embed.set_footer(text="No external websites or Microsoft services are contacted.")
    await interaction.response.send_message(
        embed=embed,
        view=BatchView(codes, interaction.user.id),
        ephemeral=True
    )

@bot.tree.command(name="mystats", description="Show your generation statistics")
async def mystats(interaction: discord.Interaction):
    batches, total = user_stats(interaction.user.id)
    embed = discord.Embed(title="Your stats", color=discord.Color.blurple())
    embed.add_field(name="Batches", value=str(batches))
    embed.add_field(name="Test strings generated", value=f"{total:,}")
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="about", description="Explain what this bot does")
async def about(interaction: discord.Interaction):
    await interaction.response.send_message(
        "This bot generates fictional TEST-prefixed strings for UI/testing only. "
        "It does not search for, validate, or redeem real product codes.",
        ephemeral=True
    )

bot.run(TOKEN)
