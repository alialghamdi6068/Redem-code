import csv
import io
import os
import secrets
import sqlite3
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
    raise RuntimeError(
        "DISCORD_TOKEN is missing. Add your Discord bot token as an environment variable."
    )


def connect_db():
    connection = sqlite3.connect(DB_PATH)
    connection.execute(
        """CREATE TABLE IF NOT EXISTS batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            amount INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )"""
    )
    return connection


def make_test_code():
    groups = [
        "".join(secrets.choice(ALPHABET) for _ in range(5))
        for _ in range(5)
    ]
    return "TEST-" + "-".join(groups)


def save_batch(user_id: int, amount: int):
    with connect_db() as connection:
        connection.execute(
            "INSERT INTO batches(user_id, amount, created_at) VALUES (?, ?, ?)",
            (str(user_id), amount, datetime.now(timezone.utc).isoformat()),
        )


def user_stats(user_id: int):
    with connect_db() as connection:
        return connection.execute(
            "SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM batches WHERE user_id=?",
            (str(user_id),),
        ).fetchone()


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

    @discord.ui.button(
        label="Copy batch",
        style=discord.ButtonStyle.primary,
        emoji="📋",
    )
    async def copy_batch(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        content = "\n".join(self.codes)
        if len(content) > 1800:
            content = content[:1750] + "\n... استخدم زر Download TXT لباقي الدفعة."
        await interaction.response.send_message(
            "**TEST DATA ONLY — NOT REDEEMABLE**\n"
            f"```text\n{content}\n```",
            ephemeral=True,
        )

    @discord.ui.button(
        label="Download TXT",
        style=discord.ButtonStyle.success,
        emoji="📄",
    )
    async def download_txt(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        data = "\n".join(self.codes).encode("utf-8")
        file = discord.File(
            io.BytesIO(data), filename="fictional-test-codes.txt"
        )
        await interaction.response.send_message(
            "ملف نصوص تجريبية فقط:", file=file, ephemeral=True
        )

    @discord.ui.button(
        label="Download CSV",
        style=discord.ButtonStyle.secondary,
        emoji="📊",
    )
    async def download_csv(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        stream = io.StringIO()
        writer = csv.writer(stream)
        writer.writerow(["test_string", "status"])
        writer.writerows(
            (code, "FICTIONAL_NOT_REDEEMABLE") for code in self.codes
        )
        file = discord.File(
            io.BytesIO(stream.getvalue().encode("utf-8-sig")),
            filename="fictional-test-codes.csv",
        )
        await interaction.response.send_message(
            "ملف CSV تجريبي فقط:", file=file, ephemeral=True
        )


class RedeemLab(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix="!",
            intents=discord.Intents.default(),
        )
        self.last_used: dict[int, float] = {}

    async def setup_hook(self):
        try:
            synced = await self.tree.sync()
            print(f"Synced {len(synced)} slash commands.")
        except discord.HTTPException as error:
            print(f"Slash command sync failed: {error}")
            raise


bot = RedeemLab()


@bot.event
async def on_ready():
    print(f"Redeem Format Lab online as {bot.user} (ID: {bot.user.id})")


@bot.tree.command(
    name="generate",
    description="Generate fictional Minecraft-style test strings",
)
@app_commands.describe(amount="Number of fictional strings (1–1000)")
async def generate(
    interaction: discord.Interaction,
    amount: app_commands.Range[int, 1, MAX_BATCH],
):
    now = time.monotonic()
    previous = bot.last_used.get(interaction.user.id, 0.0)
    if now - previous < COOLDOWN_SECONDS:
        wait = int(COOLDOWN_SECONDS - (now - previous)) + 1
        await interaction.response.send_message(
            f"انتظر {wait} ثواني قبل الدفعة الجاية.",
            ephemeral=True,
        )
        return

    bot.last_used[interaction.user.id] = now

    codes = []
    seen = set()
    while len(codes) < amount:
        candidate = make_test_code()
        if candidate not in seen:
            seen.add(candidate)
            codes.append(candidate)

    try:
        save_batch(interaction.user.id, amount)
    except sqlite3.Error:
        bot.last_used.pop(interaction.user.id, None)
        await interaction.response.send_message(
            "صار خطأ بحفظ الإحصائيات. تأكد من صلاحية الكتابة بمجلد البوت.",
            ephemeral=True,
        )
        raise

    embed = discord.Embed(
        title="🧪 Fictional test batch",
        description=(
            f"Generated **{amount:,}** local test strings.\n"
            "**These are not real keys and cannot be redeemed.**"
        ),
        color=discord.Color.blurple(),
    )
    embed.add_field(
        name="Format",
        value="TEST-XXXXX-XXXXX-XXXXX-XXXXX-XXXXX",
        inline=False,
    )
    embed.set_footer(
        text="No external websites or Microsoft services are contacted."
    )
    await interaction.response.send_message(
        embed=embed,
        view=BatchView(codes, interaction.user.id),
        ephemeral=True,
    )


@bot.tree.command(name="mystats", description="Show your generation statistics")
async def mystats(interaction: discord.Interaction):
    try:
        batches, total = user_stats(interaction.user.id)
    except sqlite3.Error:
        await interaction.response.send_message(
            "تعذر قراءة قاعدة البيانات.", ephemeral=True
        )
        raise

    embed = discord.Embed(title="Your stats", color=discord.Color.blurple())
    embed.add_field(name="Batches", value=str(batches))
    embed.add_field(name="Test strings generated", value=f"{total:,}")
    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name="about", description="Explain what this bot does")
async def about(interaction: discord.Interaction):
    await interaction.response.send_message(
        "Generates fictional TEST-prefixed strings for UI/testing only. "
        "It does not search for, validate, or redeem real product codes.",
        ephemeral=True,
    )


bot.run(TOKEN)
