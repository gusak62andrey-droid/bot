# -*- coding: utf-8 -*-
"""
Server Setup — Discord bot for «Империум Майнкрафтус»
Python: 3.11+ recommended; discord.py 2.x
The bot creates/uses imperium.db in this folder and never deletes it.
Set DISCORD_TOKEN in the environment, or enter the token when prompted.
"""

import os
import re
import sqlite3
import asyncio
import inspect
import getpass
import traceback
import shutil
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Optional

import discord
from discord.ext import commands, tasks

# -------------------------- IMPERIUM DESIGN SYSTEM ---------------------
# One visual language for every embed across the bot.
IMPERIUM_GOLD = discord.Color.from_rgb(202, 169, 92)
IMPERIUM_FOOTER = "⚔️ ИМПЕРИУМ МАЙНКРАФТУС  •  СЛУЖБА СЕРВЕРА"


def imperium_embed(*, title=None, description=None, color=None, **kwargs):
    """Create a consistently branded embed; status colors remain meaningful."""
    embed = discord.Embed(
        title=title,
        description=description,
        color=color if color is not None else IMPERIUM_GOLD,
        **kwargs,
    )
    embed.set_footer(text=IMPERIUM_FOOTER)
    return embed


# ----------------------------- CONFIG ---------------------------------

DB_PATH = "imperium.db"
PREFIX = "!"
SPAM_INTERVAL = 60
XP_COOLDOWN = 60
NEWCOMER_XP_ONLY = True

WELCOME_CHANNEL_ID = 1576576038274863274
WELCOME_BANNER_FILENAME = "imperium_welcome.jpg"  # Отдельный баннер только для приветствия
FAREWELL_CHANNEL_ID = 1577555388847628298
APPLICATION_CHANNEL_ID = 1576561166707331205
COMPLAINTS_CHANNEL_ID = 1576561224269824021
TICKETS_CATEGORY_ID = 1576561190782378056
INTERVIEW_HISTORY_CHANNEL_ID = 1576561174961586306
ACCEPTED_APPLICATIONS_CHANNEL_ID = 1576561176974729419
REJECTED_APPLICATIONS_CHANNEL_ID = 1576561178577207408
NEWCOMER_CATEGORY_ID = 1576560963383992380
NEWCOMER_ROLE_ID = 1576560858019135669
MEMBER_ROLE_ID = 1576560852738379917

LOG_ROLE_CHANGES_ID = 1576561205428879472
LOG_DELETED_MESSAGES_ID = 1576561207207526593
LOG_EDITED_MESSAGES_ID = 1576561208423616574
LOG_MOD_ACTIONS_ID = 1576561210122309843
LOG_WARNINGS_ID = 1576561211431063773
LOG_VOICE_ID = 1576561212744011879
LOG_SERVER_CHANGES_ID = 1576561214086058014
LOG_STAFF_ACTIONS_ID = 1576561215449206924
LOG_CHANNEL_IDS = (
    LOG_ROLE_CHANGES_ID, LOG_DELETED_MESSAGES_ID, LOG_EDITED_MESSAGES_ID,
    LOG_MOD_ACTIONS_ID, LOG_WARNINGS_ID, LOG_VOICE_ID,
    LOG_SERVER_CHANGES_ID, LOG_STAFF_ACTIONS_ID,
)
LOG_RETENTION_DAYS = 30
NEWCOMER_TOP_CHANNEL_ID = 1576560998268149900
REP_TOP_CHANNEL_ID = 1576561254263427114
MY_REP_CHANNEL_ID = 1576561252635906180
THANKS_CHANNEL_ID = 1576561256083755169
REP_HISTORY_CHANNEL_ID = 1576561257866072145
SCHEDULE_CHANNEL_ID = 1576561137372106772
TOURNAMENTS_CHANNEL_ID = 1576561142422184066
SUGGESTIONS_CHANNEL_ID = 1576561225909801020
POLLS_CHANNEL_ID = 1576561096657997915
CHRONICLE_CHANNEL_ID = 1576561093877170319
GALLERY_CHANNEL_IDS = (1576561265567076447, 1576561267127099573)
XP_PER_5_MESSAGES = 10
DAILY_QUESTS = ((5, 15, "Напишите 5 сообщений"), (10, 30, "Напишите 10 сообщений"), (20, 60, "Напишите 20 сообщений"))
TEMP_VOICE_TRIGGER_ID = 1576561199645196348  # Триггер временных комнат соклановцев
NEWCOMER_TEMP_VOICE_TRIGGER_ID = 1578422230109397022  # Отдельный триггер зоны новичков
TEMP_VOICE_TRIGGER_IDS = (TEMP_VOICE_TRIGGER_ID, NEWCOMER_TEMP_VOICE_TRIGGER_ID)
INTERVIEW_CREATE_ROLE_ID = 1576560844785975306
INTERVIEW_ADMIN_ROLE_ID = 1576560846937530411
INTERVIEW_REVIEWER_ROLE_ID = 1576560849781522515

# Имперская иерархия. Скрытая роль используется только для проверки прав и
# никогда не выводится в профилях, журналах или публичных сообщениях.
HIDDEN_AUTH_ROLE_ID = 1576560844785975306
IMPERIAL_ROLE_ID = 1577706621109539058
PRIMARCH_ROLE_ID = 1577714300246560769
REGENT_ROLE_ID = 1577714664815599666
MY_LEVEL_CHANNEL_ID = 1576561031801602208

RANK_ROLES = [
    (1, "Новобранец", 1577675386874109963),
    (2, "Десятник", 1577675372588175484),
    (3, "Сотник", 1577674315284095167),
    (4, "Рядовой", 1577674391674949813),
    (5, "Ратник", 1577675241465839776),
    (6, "Цитис", 1576560944799027341),
    (7, "Ефратор", 1576560942236303490),
    (8, "Капралит", 1576560936960008295),
    (9, "Мл. Сержант", 1576560933847826525),
    (10, "Сержант", 1576560931016671273),
    (11, "Ст. Сержант", 1576560928068083937),
    (12, "Старшинник", 1576560925098512464),
    (13, "Прапорщик", 1576560921718034512),
    (14, "Ст. Прапорщик", 1576560918857392348),
    (15, "Мл. Лейтенант", 1576560916403593359),
    (16, "Лейтенант", 1576560913538879659),
    (17, "Адъютант", 1576560910971965440),
    (18, "Ст. Лейтенант", 1576560907889410139),
    (19, "Ст. Адъютант", 1576560904416272656),
    (20, "Воитель", 1576560901371207780),
    (21, "Капитан", 1576560898267553853),
    (22, "Майор", 1576560895428133026),
    (23, "Подполковник", 1576560892705771691),
    (24, "Полковник", 1576560890197704705),
    (25, "Генерал I ранга", 1576560886963769576),
    (26, "Генерал II ранга", 1576560884137074858),
    (27, "Генерал III ранга", 1576560881066578012),
    (28, "Маршал", 1576560878294270023),
    (29, "Эльд-Маршал", 1576560875190362204),
    (30, "Дэльт-Маршал", 1576560871881179200),
    (31, "Хранитель", 1576560869058281593),
    (32, "Советник", 1576560866189377789),
    (33, "Триарх", 1576560863853289493),
    (34, "Сенатор", 1577712143296495777),
    (35, "Иерарх", 1576560860510425181),
    (36, "Примарх", 1577714300246560769),
    (37, "Регент", 1577714664815599666),
    (38, "Император", 1577706621109539058),
]
RANK_BY_NAME = {name.casefold(): (level, name, role_id) for level, name, role_id in RANK_ROLES}
RANK_BY_ID = {role_id: (level, name) for level, name, role_id in RANK_ROLES}

intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.messages = True
intents.message_content = True
intents.voice_states = True
intents.moderation = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)
db = sqlite3.connect(DB_PATH, timeout=15)
db.row_factory = sqlite3.Row
db.execute("PRAGMA journal_mode=WAL")
db.execute("PRAGMA foreign_keys=ON")
db.execute("PRAGMA busy_timeout=15000")
db.execute("PRAGMA synchronous=NORMAL")
db.execute("PRAGMA cache_size=-16000")       # приблизительно 16 MiB page cache
db.execute("PRAGMA temp_store=MEMORY")
db.execute("PRAGMA mmap_size=268435456")    # до 256 MiB memory-mapped reads
db.execute("PRAGMA wal_autocheckpoint=1000")

# Message XP is written in batches instead of performing several SQLite writes
# for every single Discord message.
XP_QUEUE_MAXSIZE = 20000
XP_BATCH_MAXSIZE = 500
xp_message_queue = asyncio.Queue(maxsize=XP_QUEUE_MAXSIZE)
xp_top_pending_guilds = set()
xp_worker_task = None
startup_reconciled = False
application_creation_semaphore = asyncio.Semaphore(3)
pending_application_users = set()


def init_db():
    db.executescript("""
    CREATE TABLE IF NOT EXISTS bot_settings(
        key TEXT PRIMARY KEY, value TEXT
    );
    CREATE TABLE IF NOT EXISTS moderation_events(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, user_id INTEGER,
        moderator_id INTEGER, action TEXT, event_type TEXT NOT NULL DEFAULT 'moderation', reason TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS applications(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, user_id INTEGER,
        channel_id INTEGER, status TEXT DEFAULT 'pending', answers TEXT,
        reviewer_id INTEGER, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS complaints(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL, accused TEXT NOT NULL, reason TEXT NOT NULL,
        details TEXT NOT NULL, evidence TEXT, channel_id INTEGER,
        status TEXT DEFAULT 'pending', reviewer_id INTEGER, created_at TEXT,
        updated_at TEXT
    );
    CREATE TABLE IF NOT EXISTS warnings(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, user_id INTEGER,
        moderator_id INTEGER, reason TEXT, active INTEGER DEFAULT 1, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS xp(
        guild_id INTEGER, user_id INTEGER, points INTEGER DEFAULT 0,
        level INTEGER DEFAULT 0, updated_at TEXT, PRIMARY KEY(guild_id,user_id)
    );
    CREATE TABLE IF NOT EXISTS reputation(
        guild_id INTEGER, user_id INTEGER, points INTEGER DEFAULT 0,
        PRIMARY KEY(guild_id,user_id)
    );
    CREATE TABLE IF NOT EXISTS rep_given(
        guild_id INTEGER, giver_id INTEGER, receiver_id INTEGER, day TEXT,
        PRIMARY KEY(guild_id,giver_id,day)
    );
    CREATE TABLE IF NOT EXISTS temp_rooms(
        guild_id INTEGER, owner_id INTEGER, channel_id INTEGER,
        PRIMARY KEY(guild_id,channel_id)
    );
    CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, creator_id INTEGER,
        title TEXT, event_time TEXT, message_id INTEGER, status TEXT DEFAULT 'open'
    );
    CREATE TABLE IF NOT EXISTS tournaments(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, creator_id INTEGER,
        title TEXT, winner_id INTEGER, status TEXT DEFAULT 'open'
    );
    CREATE TABLE IF NOT EXISTS suggestions(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, user_id INTEGER,
        text TEXT, status TEXT DEFAULT 'pending'
    );
    CREATE TABLE IF NOT EXISTS polls(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, creator_id INTEGER,
        question TEXT, options TEXT, status TEXT DEFAULT 'open'
    );
    CREATE TABLE IF NOT EXISTS chronicle(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, author_id INTEGER,
        title TEXT, body TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS gallery(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, author_id INTEGER,
        description TEXT, image_url TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS rep_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, user_id INTEGER,
        actor_id INTEGER, delta INTEGER, reason TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS xp_daily(
        guild_id INTEGER, user_id INTEGER, day TEXT, messages INTEGER DEFAULT 0,
        quests_claimed TEXT DEFAULT '', PRIMARY KEY(guild_id,user_id,day)
    );
    CREATE TABLE IF NOT EXISTS schedules(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, creator_id INTEGER,
        schedule_date TEXT, body TEXT, message_id INTEGER
    );
    CREATE TABLE IF NOT EXISTS event_participants(
        event_id INTEGER, guild_id INTEGER, user_id INTEGER, status TEXT DEFAULT 'registered',
        attended INTEGER DEFAULT 0, created_at TEXT,
        PRIMARY KEY(event_id,user_id)
    );
    CREATE TABLE IF NOT EXISTS member_stats(
        guild_id INTEGER, user_id INTEGER, joined_at TEXT, message_count INTEGER DEFAULT 0,
        PRIMARY KEY(guild_id,user_id)
    );
    CREATE TABLE IF NOT EXISTS staff_tasks(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, staff_id INTEGER,
        description TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS staff_interviews(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, staff_id INTEGER,
        application_id INTEGER, voice_channel_id INTEGER, created_at TEXT
    );
    -- Reserved configuration table for optional future level-to-role rewards.
    -- No roles are assigned by this version; the rank feature remains disabled.
    CREATE TABLE IF NOT EXISTS level_role_rewards(
        guild_id INTEGER, level INTEGER, role_id INTEGER,
        PRIMARY KEY(guild_id,level), UNIQUE(guild_id,role_id)
    );
    CREATE TABLE IF NOT EXISTS anniversary_sent(
        guild_id INTEGER, user_id INTEGER, year INTEGER,
        PRIMARY KEY(guild_id,user_id,year)
    );
    CREATE TABLE IF NOT EXISTS member_departures(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, user_id INTEGER,
        username TEXT, joined_at TEXT, left_at TEXT
    );
    CREATE TABLE IF NOT EXISTS event_reminders(
        event_id INTEGER PRIMARY KEY, sent_at TEXT
    );
    CREATE TABLE IF NOT EXISTS rank_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL, rank_name TEXT NOT NULL, rank_level INTEGER NOT NULL,
        actor_id INTEGER NOT NULL, actor_title TEXT NOT NULL, reason TEXT,
        action TEXT NOT NULL DEFAULT 'assigned', created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS member_ranks(
        guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
        rank_name TEXT NOT NULL, rank_level INTEGER NOT NULL, role_id INTEGER NOT NULL,
        updated_at TEXT NOT NULL, PRIMARY KEY(guild_id,user_id)
    );
    CREATE TABLE IF NOT EXISTS award_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL, award_id INTEGER NOT NULL, award_name TEXT NOT NULL,
        emoji TEXT NOT NULL, degree INTEGER NOT NULL, actor_id INTEGER NOT NULL,
        actor_title TEXT NOT NULL, reason TEXT, action TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS member_awards(
        guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, award_id INTEGER NOT NULL,
        award_name TEXT NOT NULL, emoji TEXT NOT NULL, degree INTEGER NOT NULL,
        updated_at TEXT NOT NULL, PRIMARY KEY(guild_id,user_id,award_id)
    );
    CREATE INDEX IF NOT EXISTS idx_applications_guild_user_status
        ON applications(guild_id, user_id, status);
    CREATE INDEX IF NOT EXISTS idx_complaints_guild_user_status
        ON complaints(guild_id, user_id, status);
    CREATE INDEX IF NOT EXISTS idx_complaints_channel
        ON complaints(guild_id, channel_id);
    CREATE UNIQUE INDEX IF NOT EXISTS idx_complaints_one_active_per_user
        ON complaints(guild_id, user_id)
        WHERE status IN ('pending','in_progress');
    CREATE INDEX IF NOT EXISTS idx_events_status_time
        ON events(status, event_time);
    CREATE INDEX IF NOT EXISTS idx_event_participants_event_status
        ON event_participants(event_id, status);
    CREATE INDEX IF NOT EXISTS idx_xp_guild_points
        ON xp(guild_id, points DESC);
    CREATE INDEX IF NOT EXISTS idx_warnings_guild_user_active
        ON warnings(guild_id, user_id, active);
    CREATE INDEX IF NOT EXISTS idx_moderation_guild_created
        ON moderation_events(guild_id, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_xp_daily_user_day
        ON xp_daily(guild_id, user_id, day);
    CREATE INDEX IF NOT EXISTS idx_rep_history_guild_user_created
        ON rep_history(guild_id, user_id, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_gallery_guild_author
        ON gallery(guild_id, author_id, id DESC);
    CREATE INDEX IF NOT EXISTS idx_chronicle_guild_created
        ON chronicle(guild_id, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_staff_tasks_guild_staff
        ON staff_tasks(guild_id, staff_id, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_staff_interviews_guild_staff
        ON staff_interviews(guild_id, staff_id, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_member_stats_guild_user
        ON member_stats(guild_id, user_id);
    CREATE INDEX IF NOT EXISTS idx_temp_rooms_guild_channel
        ON temp_rooms(guild_id, channel_id);
    """)
    # Migrate legacy bot_settings(setting, value) without losing the old table.
    settings_columns = {
        row["name"] for row in db.execute("PRAGMA table_info(bot_settings)").fetchall()
    }
    if "key" not in settings_columns:
        if {"setting", "value"}.issubset(settings_columns):
            db.execute("BEGIN IMMEDIATE")
            try:
                backup_table = "bot_settings_legacy_backup"
                suffix = 1
                existing_tables = {
                    row[0] for row in db.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    ).fetchall()
                }
                while backup_table in existing_tables:
                    suffix += 1
                    backup_table = f"bot_settings_legacy_backup_{suffix}"

                old_count = db.execute(
                    "SELECT COUNT(*) FROM bot_settings"
                ).fetchone()[0]
                db.execute(
                    f'ALTER TABLE bot_settings RENAME TO "{backup_table}"'
                )
                db.execute(
                    "CREATE TABLE bot_settings(key TEXT PRIMARY KEY, value TEXT)"
                )
                db.execute(
                    f'INSERT INTO bot_settings(key, value) '
                    f'SELECT setting, value FROM "{backup_table}"'
                )
                new_count = db.execute(
                    "SELECT COUNT(*) FROM bot_settings"
                ).fetchone()[0]
                if new_count != old_count:
                    raise RuntimeError(
                        "Миграция bot_settings прервана: количество записей не совпало."
                    )
                db.commit()
            except Exception:
                db.rollback()
                raise
        else:
            raise RuntimeError(
                "Неизвестная структура bot_settings. Автоматическая миграция остановлена, "
                "чтобы не повредить данные."
            )
    elif "value" not in settings_columns:
        raise RuntimeError(
            "В таблице bot_settings отсутствует столбец value; автоматическая миграция остановлена."
        )

    # Safe migrations for databases created by older bot versions.
    migrations = {
        "moderation_events": {"moderator_id": "INTEGER", "user_id": "INTEGER", "guild_id": "INTEGER", "action": "TEXT", "event_type": "TEXT NOT NULL DEFAULT 'moderation'", "reason": "TEXT", "created_at": "TEXT"},
        "applications": {"answers": "TEXT"},
        "temp_rooms": {"control_message_id": "INTEGER"},
        "tournaments": {"public_number": "INTEGER", "message_id": "INTEGER"},
        "events": {"public_number": "INTEGER"},
        "suggestions": {"message_id": "INTEGER"},
        "polls": {"message_id": "INTEGER"},
        "gallery": {"public_number": "INTEGER"},
        # Legacy award tables existed before award names / public issuer titles
        # were stored. Defaults make ALTER TABLE safe for populated databases.
        "award_history": {
            "award_name": "TEXT NOT NULL DEFAULT 'Награда'",
            "emoji": "TEXT NOT NULL DEFAULT '🏅'",
            "degree": "INTEGER NOT NULL DEFAULT 1",
            "actor_id": "INTEGER NOT NULL DEFAULT 0",
            "actor_title": "TEXT NOT NULL DEFAULT 'Не указано'",
            "reason": "TEXT",
            "action": "TEXT NOT NULL DEFAULT 'issued'",
            "created_at": "TEXT NOT NULL DEFAULT ''",
        },
        "member_awards": {
            "award_name": "TEXT NOT NULL DEFAULT 'Награда'",
            "emoji": "TEXT NOT NULL DEFAULT '🏅'",
            "degree": "INTEGER NOT NULL DEFAULT 1",
            "updated_at": "TEXT NOT NULL DEFAULT ''",
            "awarded_at": "TEXT NOT NULL DEFAULT ''",
        },
    }
    for table, wanted in migrations.items():
        existing = {row["name"] for row in db.execute(f"PRAGMA table_info({table})").fetchall()}
        for column, sql_type in wanted.items():
            if column not in existing:
                db.execute(f'ALTER TABLE "{table}" ADD COLUMN "{column}" {sql_type}')

    # Backfill readable names in legacy rows without touching award IDs,
    # degrees, timestamps, issuers, or any other historical data.
    award_catalog = globals().get("AWARD_BY_ID", {})
    for award_id, definition in award_catalog.items():
        award_name = definition[1]
        db.execute(
            "UPDATE member_awards SET award_name=? "
            "WHERE award_id=? AND (award_name IS NULL OR award_name='' OR award_name='Награда')",
            (award_name, award_id),
        )
        db.execute(
            "UPDATE award_history SET award_name=? "
            "WHERE award_id=? AND (award_name IS NULL OR award_name='' OR award_name='Награда')",
            (award_name, award_id),
        )

    columns = [row["name"] for row in db.execute(
        "PRAGMA table_info(applications)"
    ).fetchall()]

    if "answers" not in columns:
        db.execute(
            "ALTER TABLE applications ADD COLUMN answers TEXT"
        )

    db.commit()


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def create_database_backup(target):
    """Create a consistent SQLite backup using a separate thread-owned connection."""
    with sqlite3.connect(DB_PATH, timeout=15) as source:
        source.execute("PRAGMA busy_timeout=15000")
        with sqlite3.connect(target, timeout=15) as destination:
            source.backup(destination, pages=256, sleep=0.05)


def log_channel(guild: discord.Guild, channel_id: int):
    return guild.get_channel(channel_id)


async def send_log(guild, channel_id, text):
    """Send a log and report missing channels/permissions instead of silently dropping it."""
    if guild is None:
        print(f"[LOG] guild отсутствует; канал {channel_id}; запись: {text[:160]!r}")
        return False
    channel = guild.get_channel(channel_id)
    if channel is None:
        try:
            channel = await guild.fetch_channel(channel_id)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
            print(f"[LOG] Не удалось получить канал {channel_id}: {type(exc).__name__}: {exc}")
            return False
    if not isinstance(channel, (discord.TextChannel, discord.Thread)):
        print(f"[LOG] ID {channel_id} найден, но это не текстовый канал ({type(channel).__name__}).")
        return False
    try:
        me = guild.me or guild.get_member(bot.user.id)
        perms = channel.permissions_for(me) if me else None
        if perms and (not perms.view_channel or not perms.send_messages or not perms.embed_links):
            print(f"[LOG] Нет прав в #{channel.name} ({channel_id}): view={perms.view_channel}, send={perms.send_messages}, embeds={perms.embed_links}")
            return False
        embed = imperium_embed(description=text[:4000], color=IMPERIUM_GOLD, timestamp=datetime.now(timezone.utc))
        embed.set_footer(text="Империум Майнкрафтус • Журнал событий")
        await channel.send(embed=embed)
        return True
    except (discord.Forbidden, discord.HTTPException) as exc:
        print(f"[LOG] Ошибка отправки в {channel_id}: {type(exc).__name__}: {exc}")
        return False


async def cleanup_old_logs(guild):
    """Delete only this bot's unpinned log messages older than the retention period."""
    if bot.user is None:
        return 0, 0

    cutoff = datetime.now(timezone.utc) - timedelta(days=LOG_RETENTION_DAYS)
    deleted_count = 0
    failed_count = 0

    for channel_id in LOG_CHANNEL_IDS:
        channel = guild.get_channel(channel_id)
        if not isinstance(channel, discord.TextChannel):
            continue
        try:
            async for message in channel.history(limit=None, before=cutoff, oldest_first=True):
                if message.author.id != bot.user.id or message.pinned:
                    continue
                try:
                    await message.delete()
                    deleted_count += 1
                except (discord.Forbidden, discord.HTTPException):
                    failed_count += 1
        except (discord.Forbidden, discord.HTTPException):
            failed_count += 1

    return deleted_count, failed_count


def is_admin():
    async def predicate(ctx):
        return ctx.guild is not None and (
            ctx.author.guild_permissions.manage_guild or
            ctx.author.guild_permissions.administrator or
            any(role.id == INTERVIEW_ADMIN_ROLE_ID for role in ctx.author.roles)
        )
    return commands.check(predicate)


def is_staff():
    async def predicate(ctx):
        if ctx.guild is None:
            return False
        allowed_ids = {INTERVIEW_CREATE_ROLE_ID, INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID}
        return ctx.author.guild_permissions.manage_messages or any(
            role.id in allowed_ids for role in ctx.author.roles
        )
    return commands.check(predicate)


def newcomer_only(member):
    if not NEWCOMER_XP_ONLY:
        return True
    return any(r.id == NEWCOMER_ROLE_ID for r in member.roles)


def is_reputation_staff(member):
    allowed = {INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID, INTERVIEW_CREATE_ROLE_ID}
    return member.guild_permissions.administrator or any(role.id in allowed for role in member.roles)


def change_reputation(guild_id, user_id, actor_id, delta, reason):
    if delta < 0:
        db.execute("INSERT OR IGNORE INTO reputation(guild_id,user_id,points) VALUES(?,?,0)", (guild_id,user_id))
        db.execute("UPDATE reputation SET points=MAX(0,points+?) WHERE guild_id=? AND user_id=?", (delta,guild_id,user_id))
    else:
        db.execute("INSERT INTO reputation(guild_id,user_id,points) VALUES(?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET points=points+excluded.points", (guild_id,user_id,delta))
    actual = db.execute("SELECT points FROM reputation WHERE guild_id=? AND user_id=?", (guild_id,user_id)).fetchone()["points"]
    db.execute("INSERT INTO rep_history(guild_id,user_id,actor_id,delta,reason,created_at) VALUES(?,?,?,?,?,?)", (guild_id,user_id,actor_id,delta,reason,now_iso()))
    db.commit()
    return actual


async def publish_xp_top(guild):
    channel = guild.get_channel(NEWCOMER_TOP_CHANNEL_ID)
    if not channel: return
    rows = db.execute("SELECT user_id,points,level FROM xp WHERE guild_id=? ORDER BY points DESC LIMIT 10", (guild.id,)).fetchall()
    lines = [f"**{i}.** <@{r['user_id']}> — уровень **{r['level']}** · **{r['points']} XP**" for i,r in enumerate(rows,1)] or ["Пока нет участников в рейтинге."]
    embed=imperium_embed(title="🏆 Рейтинг новичков", description="\n".join(lines), color=IMPERIUM_GOLD)
    embed.set_footer(text="Империум Майнкрафтус • Рейтинг обновляется автоматически")
    try:
        async for old in channel.history(limit=10):
            if old.author == bot.user and old.embeds and old.embeds[0].title == "🏆 Рейтинг новичков":
                await old.edit(embed=embed); return
        await channel.send(embed=embed)
    except discord.HTTPException: pass


async def publish_rep_top(guild):
    channel = guild.get_channel(REP_TOP_CHANNEL_ID)
    if not channel: return
    rows=db.execute("SELECT user_id,points FROM reputation WHERE guild_id=? ORDER BY points DESC LIMIT 10",(guild.id,)).fetchall()
    lines=[f"**{i}.** <@{r['user_id']}> — **{r['points']} ⭐**" for i,r in enumerate(rows,1)] or ["Репутация ещё не начислялась."]
    embed=imperium_embed(title="⭐ Рейтинг репутации",description="\n".join(lines),color=IMPERIUM_GOLD)
    embed.set_footer(text="Империум Майнкрафтус • Честь заслуживается поступками")
    try:
        async for old in channel.history(limit=10):
            if old.author==bot.user and old.embeds and old.embeds[0].title=="⭐ Рейтинг репутации":
                await old.edit(embed=embed); return
        await channel.send(embed=embed)
    except discord.HTTPException: pass


async def publish_rep_history(guild, user, actor, delta, reason, total):
    channel=guild.get_channel(REP_HISTORY_CHANNEL_ID)
    if channel:
        sign="+" if delta>0 else ""
        embed=imperium_embed(title="📜 История репутации",description=f"Участник: {user.mention}\nИзменение: **{sign}{delta}** ⭐\nПричина: {reason}\nИтог: **{total}** ⭐",color=IMPERIUM_GOLD)
        embed.set_footer(text=f"Изменение от {actor}")
        try: await channel.send(embed=embed)
        except discord.HTTPException: pass




def get_setting(key, default=""):
    row = db.execute("SELECT value FROM bot_settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(key, value):
    db.execute("INSERT INTO bot_settings(key,value) VALUES(?,?) "
               "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
    db.commit()


# ----------------------------- APPLICATIONS ---------------------------

def can_create_interview_voice(member):
    role_ids = {INTERVIEW_CREATE_ROLE_ID, INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID}
    return member.guild_permissions.administrator or any(role.id in role_ids for role in member.roles)


class TicketInterviewView(discord.ui.View):
    """Persistent button shown inside application tickets to create interview voice rooms."""
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Создать собеседование", emoji="🎙️", style=discord.ButtonStyle.primary,
                       custom_id="imperium:ticket:create_interview_voice")
    async def create_interview_voice(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        ticket = interaction.channel
        if guild is None or ticket is None:
            return await interaction.response.send_message("Эта кнопка доступна только на сервере.", ephemeral=True)
        if not can_create_interview_voice(interaction.user):
            return await interaction.response.send_message("У вас нет роли для создания собеседования.", ephemeral=True)
        row = db.execute("SELECT id,user_id,status FROM applications WHERE guild_id=? AND channel_id=?",
                         (guild.id, ticket.id)).fetchone()
        if not row or row["status"] != "pending":
            return await interaction.response.send_message("Эта заявка уже закрыта или не найдена.", ephemeral=True)

        # Avoid creating duplicate interview rooms for the same ticket while one is still active.
        existing = [ch for ch in guild.voice_channels if ch.name.endswith(f"-{row['user_id']}") and ch.category_id == ticket.category_id]
        if existing:
            return await interaction.response.send_message(f"Собеседование уже существует: {existing[0].mention}", ephemeral=True)

        candidate = guild.get_member(row["user_id"])
        if candidate is None:
            try:
                candidate = await guild.fetch_member(row["user_id"])
            except (discord.NotFound, discord.HTTPException):
                candidate = None
        display = re.sub(r"[^a-z0-9а-яё_-]", "-", (candidate.display_name if candidate else str(row["user_id"]).lower()).lower())[:45].strip("-") or str(row["user_id"])
        category = ticket.category
        if category is None:
            return await interaction.response.send_message("У тикета нет категории, в которой можно создать собеседование.", ephemeral=True)
        bot_member = guild.me or await guild.fetch_member(bot.user.id)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False, connect=False),
            bot_member: discord.PermissionOverwrite(view_channel=True, connect=True, send_messages=True, read_message_history=True, manage_channels=True, move_members=True),
            interaction.user: discord.PermissionOverwrite(view_channel=True, connect=True, send_messages=True, read_message_history=True, manage_channels=True, move_members=True),
        }
        if candidate:
            overwrites[candidate] = discord.PermissionOverwrite(view_channel=True, connect=True)
        for role_id in (INTERVIEW_CREATE_ROLE_ID, INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID):
            role = guild.get_role(role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, connect=True)
        try:
            voice = await guild.create_voice_channel(
                f"╭・🎙️ Собеседование-{display}-{row['user_id']}"[:95],
                category=category, overwrites=overwrites,
                reason=f"Временное собеседование по заявке #{row['id']}"
            )
            db.execute("INSERT OR REPLACE INTO temp_rooms(guild_id,owner_id,channel_id) VALUES(?,?,?)",
                       (guild.id, interaction.user.id, voice.id))
            db.execute("INSERT INTO staff_interviews(guild_id,staff_id,application_id,voice_channel_id,created_at) VALUES(?,?,?,?,?)",
                       (guild.id, interaction.user.id, row["id"], voice.id, now_iso()))
            db.commit()
            await post_temp_room_panel(voice)
            await interaction.response.send_message(f"Собеседование создано: {voice.mention}\nОно автоматически удалится, когда станет пустым. Также его можно завершить кнопкой ниже.", ephemeral=True)
        except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
            print(f"Interview voice creation error: {exc!r}")
            await interaction.response.send_message("Не удалось создать голосовую комнату. Проверьте права бота и настройки категории.", ephemeral=True)

    @discord.ui.button(label="Завершить собеседование", emoji="🗑️", style=discord.ButtonStyle.danger,
                       custom_id="imperium:ticket:close_interview_voice")
    async def close_interview_voice(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        ticket = interaction.channel
        if guild is None or ticket is None:
            return await interaction.response.send_message("Эта кнопка доступна только на сервере.", ephemeral=True)
        if not can_create_interview_voice(interaction.user):
            return await interaction.response.send_message("У вас нет роли для завершения собеседования.", ephemeral=True)
        row = db.execute("SELECT id,user_id,status FROM applications WHERE guild_id=? AND channel_id=?",
                         (guild.id, ticket.id)).fetchone()
        if not row:
            return await interaction.response.send_message("Заявка не найдена.", ephemeral=True)
        interview_rows = db.execute(
            "SELECT voice_channel_id FROM staff_interviews WHERE guild_id=? AND application_id=? ORDER BY id DESC",
            (guild.id, row["id"])
        ).fetchall()
        rooms = [guild.get_channel(item["voice_channel_id"]) for item in interview_rows if item["voice_channel_id"]]
        rooms = [room for room in rooms if isinstance(room, discord.VoiceChannel)]
        if not rooms:
            return await interaction.response.send_message("Активная комната собеседования не найдена по сохранённому ID.", ephemeral=True)
        try:
            for room in rooms:
                await room.delete(reason=f"Собеседование завершено сотрудником {interaction.user}")
                db.execute("DELETE FROM temp_rooms WHERE guild_id=? AND channel_id=?", (guild.id, room.id))
            db.commit()
            await interaction.response.send_message("🗑️ Собеседование завершено, временная комната удалена.", ephemeral=True)
        except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
            print(f"Interview voice close error: {exc!r}")
            await interaction.response.send_message("Не удалось удалить комнату. Проверьте права бота.", ephemeral=True)


class ApplicationModal(discord.ui.Modal, title="Заявка в состав — 1/2"):
    age = discord.ui.TextInput(label="1. Ваш возраст?", max_length=3)
    name = discord.ui.TextInput(label="2. Ваше имя?", max_length=80)
    location = discord.ui.TextInput(label="3. Откуда вы? (страна, город)", max_length=150)
    interest = discord.ui.TextInput(label="4. Что вас заинтересовало?", style=discord.TextStyle.paragraph, max_length=700)
    reason = discord.ui.TextInput(label="5. Почему хотите вступить именно к нам?", style=discord.TextStyle.paragraph, max_length=700)

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.guild is None:
            return await interaction.response.send_message("Заявку можно отправить только на сервере.", ephemeral=True)
        first_answers = {
            "Возраст": self.age.value,
            "Имя": self.name.value,
            "Откуда": self.location.value,
            "Что заинтересовало": self.interest.value,
            "Почему к нам": self.reason.value,
        }
        # Discord не позволяет ответить на отправку Modal другим Modal напрямую.
        # Поэтому сначала показываем ephemeral-кнопку, а уже её interaction открывает второй Modal.
        await interaction.response.send_message(
            "Первая часть заполнена. Нажмите кнопку ниже, чтобы продолжить и ответить на последние 2 вопроса.",
            ephemeral=True,
            view=ApplicationSecondStepView(first_answers)
        )


class ApplicationSecondStepView(discord.ui.View):
    def __init__(self, first_answers):
        super().__init__(timeout=300)
        self.first_answers = first_answers

    @discord.ui.button(label="Продолжить заявку", style=discord.ButtonStyle.primary)
    async def continue_application(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ApplicationModalSecond(self.first_answers))


class ApplicationModalSecond(discord.ui.Modal, title="Заявка в состав — 2/2"):
    laws = discord.ui.TextInput(label="6. Сможете ли соблюдать наши законы?", style=discord.TextStyle.paragraph, max_length=500)
    source = discord.ui.TextInput(label="7. Откуда вы узнали о нас?", style=discord.TextStyle.paragraph, max_length=500)
    telegram = discord.ui.TextInput(label="8. Укажите свой Telegram для связи", placeholder="Например: @username", max_length=100)
    roleplay = discord.ui.TextInput(label="9. Был ли у вас опыт в RolePlay?", style=discord.TextStyle.paragraph, max_length=500)

    def __init__(self, first_answers):
        super().__init__()
        self.first_answers = first_answers

    async def on_submit(self, interaction: discord.Interaction):
        try:
            await interaction.response.defer(ephemeral=True, thinking=True)
        except discord.HTTPException as exc:
            print(f"Application interaction acknowledgement error: {exc!r}")
            return

        channel = None
        app_id = None
        pending_key = None
        pending_acquired = False
        try:
            guild = interaction.guild
            if guild is None:
                return await interaction.followup.send("Заявку можно отправить только на сервере.", ephemeral=True)

            pending_key = (guild.id, interaction.user.id)
            if pending_key in pending_application_users:
                return await interaction.followup.send("Ваша заявка уже обрабатывается. Подождите немного.", ephemeral=True)
            pending_application_users.add(pending_key)
            pending_acquired = True

            existing = db.execute(
                "SELECT id FROM applications WHERE guild_id=? AND user_id=? AND status='pending'",
                (guild.id, interaction.user.id)
            ).fetchone()
            if existing:
                return await interaction.followup.send("У вас уже есть активная заявка.", ephemeral=True)

            category = guild.get_channel(TICKETS_CATEGORY_ID)
            if category is None:
                try:
                    category = await guild.fetch_channel(TICKETS_CATEGORY_ID)
                except discord.HTTPException as exc:
                    print(f"Ticket category lookup failed: {exc!r}")
                    return await interaction.followup.send("Категория заявок не найдена или бот не может её получить. Проверьте ID категории.", ephemeral=True)
            if not isinstance(category, discord.CategoryChannel):
                return await interaction.followup.send("Указанный ID не принадлежит категории Discord. Проверьте ID категории.", ephemeral=True)

            bot_member = guild.me
            if bot_member is None:
                bot_member = await guild.fetch_member(bot.user.id)
            permissions = category.permissions_for(bot_member)
            if not permissions.manage_channels or not permissions.view_channel:
                return await interaction.followup.send("У бота нет прав Manage Channels и/или View Channel в категории тикетов. Проверьте права и наследование категории.", ephemeral=True)

            overwrites = {
                guild.default_role: discord.PermissionOverwrite(view_channel=False),
                interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True, embed_links=True),
                bot_member: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True),
            }
            staff_role_ids = {INTERVIEW_CREATE_ROLE_ID, INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID}
            for role in guild.roles:
                if role.id in staff_role_ids:
                    overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

            safe_name = re.sub(r"[^a-z0-9а-яё_-]", "-", interaction.user.name.lower())[:70].strip("-") or str(interaction.user.id)
            async with application_creation_semaphore:
                channel = await guild.create_text_channel(
                    f"╭・📩 заявка-{safe_name}"[:90], category=category, overwrites=overwrites,
                    reason=f"Заявка от {interaction.user}"
                )
            final_answers = dict(self.first_answers)
            final_answers["Соблюдение законов"] = self.laws.value
            final_answers["Откуда узнали"] = self.source.value
            final_answers["Telegram для связи"] = self.telegram.value
            final_answers["Опыт в RolePlay"] = self.roleplay.value
            answers = "\n".join(f"{question}: {answer}" for question, answer in final_answers.items())

            app_values = {
                "guild_id": guild.id, "user_id": interaction.user.id,
                "applicant_id": interaction.user.id, "applicant_name": str(interaction.user),
                "username": interaction.user.name, "channel_id": channel.id,
                "status": "pending", "answers": answers, "reviewer_id": None,
                "created_at": now_iso(), "created_at_timestamp": now_iso(),
            }
            app_columns = db.execute("PRAGMA table_info(applications)").fetchall()
            insert_columns, insert_values = [], []
            for col in app_columns:
                name = col["name"]
                if name in app_values:
                    insert_columns.append(name)
                    insert_values.append(app_values[name])
                elif col["notnull"] and col["dflt_value"] is None and name != "id":
                    insert_columns.append(name)
                    insert_values.append("")
            placeholders = ",".join("?" for _ in insert_columns)
            sql = f"INSERT INTO applications ({','.join(insert_columns)}) VALUES ({placeholders})"
            cur = db.execute(sql, insert_values)
            app_id = cur.lastrowid
            db.commit()
            embed = imperium_embed(title=f"Заявка #{app_id}", description=answers[:4000], color=discord.Color.blurple())
            embed.set_footer(text=f"Автор: {interaction.user} • ID: {interaction.user.id}")
            await channel.send(embed=embed, view=ApplicationReviewView(app_id))
            await channel.send("📎 Вы можете прикреплять сюда изображения и файлы — они будут видны проверяющим.")
            await channel.send(embed=imperium_embed(title="🎙️ Собеседование", description="Уполномоченный проверяющий может создать временную голосовую комнату кнопкой ниже. Пустая комната удаляется автоматически.", color=IMPERIUM_GOLD), view=TicketInterviewView())
            await interaction.followup.send(f"Заявка создана: {channel.mention}", ephemeral=True)
        except Exception as exc:
            print("\n--- TICKET CREATION ERROR ---")
            traceback.print_exc()
            print(f"Application creation error: {exc!r}")
            print("--- END TICKET ERROR ---\n")
            if app_id is not None:
                try:
                    db.execute("DELETE FROM applications WHERE id=?", (app_id,))
                    db.commit()
                except sqlite3.Error as db_exc:
                    print(f"Application rollback DB error: {db_exc!r}")
            if channel is not None:
                try:
                    await channel.delete(reason="Откат неудачного создания заявки")
                except discord.HTTPException as delete_exc:
                    print(f"Application rollback channel error: {delete_exc!r}")
            try:
                await interaction.followup.send("Не удалось создать заявку. Проверьте права бота, настройки категории и консоль.", ephemeral=True)
            except discord.HTTPException as followup_exc:
                print(f"Application error reply failed: {followup_exc!r}")
        finally:
            if pending_acquired and pending_key is not None:
                pending_application_users.discard(pending_key)


class ApplyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Подать заявку", style=discord.ButtonStyle.success, custom_id="imperium:apply")
    async def apply(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ApplicationModal())


def format_application_archive(app_id, member, answers_text, reviewer, decision, created_at=None, candidate_id=None):
    """Build a consistently styled, readable application archive embed."""
    parsed = {}
    for line in (answers_text or "").splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            parsed[key.strip()] = value.strip()

    def pick(*keys, fallback="—"):
        for key in keys:
            value = parsed.get(key)
            if value:
                return value
        return fallback

    candidate_id = candidate_id or getattr(member, "id", None)
    candidate_text = member.mention if member else (f"<@{candidate_id}>" if candidate_id else "Неизвестен")
    stamp = datetime.now(timezone.utc)
    if created_at:
        try:
            stamp = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=timezone.utc)
        except (ValueError, TypeError):
            pass

    decision_colors = {
        "Принята": discord.Color.green(),
        "Отклонена": discord.Color.red(),
        "Закрыта": discord.Color.dark_grey(),
    }
    decision_icons = {"Принята": "✅", "Отклонена": "❌", "Закрыта": "🔒"}
    embed = imperium_embed(
        title=f"📜 Архив собеседования • Заявка №{app_id:03d}",
        description=(f"**Кандидат:** {candidate_text}\n"
                     f"**ID участника:** `{candidate_id or 'неизвестен'}`\n"
                     f"**Итог:** {decision_icons.get(decision, '📌')} **{decision}**"),
        color=decision_colors.get(decision, IMPERIUM_GOLD),
        timestamp=stamp,
    )
    fields = [
        ("👤 Имя", pick("Имя")),
        ("🎂 Возраст", pick("Возраст")),
        ("🌍 Страна и город", pick("Откуда", "Страна и город")),
        ("✨ Что заинтересовало", pick("Что заинтересовало")),
        ("⚔️ Почему хочет вступить", pick("Почему к нам")),
        ("📜 Готовность соблюдать законы", pick("Соблюдение законов")),
        ("🔎 Откуда узнал о нас", pick("Откуда узнали")),
        ("📱 Telegram для связи", pick("Telegram для связи")),
        ("🎭 Опыт в RolePlay", pick("Опыт в RolePlay")),
    ]
    for name, value in fields:
        embed.add_field(name=name, value=(value[:1024] if value else "—"), inline=False)
    embed.add_field(name="🛡️ Проверяющий", value=reviewer.mention if reviewer else "—", inline=True)
    embed.add_field(name="🆔 Номер заявки", value=f"`#{app_id:03d}`", inline=True)
    embed.set_footer(text="Империум Майнкрафтус • Архив заявок")
    return embed


class ApplicationReviewView(discord.ui.View):
    def __init__(self, app_id: int):
        super().__init__(timeout=None)
        self.app_id = app_id
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                child.custom_id = f"imperium:application:{app_id}:{child.label.lower()}"

    async def interaction_check(self, interaction):
        allowed = interaction.guild is not None and can_create_interview_voice(interaction.user)
        if not allowed:
            await interaction.response.send_message("У вас нет прав проверять заявки.", ephemeral=True)
        return allowed

    @discord.ui.button(label="Принять", style=discord.ButtonStyle.success)
    async def accept(self, interaction, button):
        await self.finish(interaction, "accepted")

    @discord.ui.button(label="Отклонить", style=discord.ButtonStyle.danger)
    async def reject(self, interaction, button):
        await self.finish(interaction, "rejected")

    @discord.ui.button(label="Закрыть", style=discord.ButtonStyle.secondary)
    async def close(self, interaction, button):
        row = db.execute(
            "SELECT guild_id,channel_id,status,user_id,answers,created_at FROM applications WHERE id=?",
            (self.app_id,)
        ).fetchone()
        if not row or row["status"] not in ("pending", "accepted", "rejected"):
            return await interaction.response.send_message(
                "Эта заявка уже закрыта или обработана.", ephemeral=True
            )

        guild = interaction.guild
        if guild is None:
            return await interaction.response.send_message(
                "Действие доступно только на сервере.", ephemeral=True
            )
        if row["guild_id"] != guild.id:
            return await interaction.response.send_message(
                "Эта заявка относится к другому серверу.", ephemeral=True
            )

        await interaction.response.defer(ephemeral=True, thinking=True)

        # Сначала удаляем комнату. Статус решения (accepted/rejected) не мешает закрытию.
        channel = guild.get_channel(row["channel_id"])
        if channel is None:
            try:
                channel = await guild.fetch_channel(row["channel_id"])
            except discord.NotFound:
                channel = None  # Комната уже удалена — считаем закрытие успешным.
            except discord.HTTPException as exc:
                print(f"Application channel lookup error: {exc!r}")
                return await interaction.followup.send(
                    "Не удалось проверить комнату тикета. Попробуйте ещё раз.", ephemeral=True
                )

        if channel is not None:
            try:
                await channel.delete(
                    reason=f"Заявка #{self.app_id} закрыта проверяющим {interaction.user}"
                )
            except (discord.Forbidden, discord.HTTPException) as exc:
                print(f"Application channel deletion error: {exc!r}")
                return await interaction.followup.send(
                    "Не удалось удалить комнату тикета. Проверьте право бота «Управлять каналами» "
                    "и положение его роли. Статус заявки не изменён — можно попробовать снова.",
                    ephemeral=True
                )

        # Не перезаписываем итог рассмотрения: accepted/rejected остаются в базе.
        if row["status"] == "pending":
            db.execute(
                "UPDATE applications SET status='closed', reviewer_id=? "
                "WHERE id=? AND status='pending'",
                (interaction.user.id, self.app_id)
            )
            db.commit()

            # Для обычного закрытия без решения создаём архивную запись.
            try:
                candidate = guild.get_member(row["user_id"])
                history = guild.get_channel(INTERVIEW_HISTORY_CHANNEL_ID)
                if history is None:
                    try:
                        history = await guild.fetch_channel(INTERVIEW_HISTORY_CHANNEL_ID)
                    except discord.HTTPException:
                        history = None
                if history:
                    archive_embed = format_application_archive(
                        self.app_id, candidate, row["answers"], interaction.user,
                        "Закрыта", row["created_at"], row["user_id"]
                    )
                    await history.send(embed=archive_embed)
                else:
                    print("Application archive write error: history channel not found")
            except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
                print(f"Application archive write error: {exc!r}")
                return await interaction.followup.send(
                    "🔒 Комната удалена, заявка закрыта, но запись в историю отправить не удалось.",
                    ephemeral=True
                )

        await interaction.followup.send("🔒 Тикет успешно закрыт, комната удалена.", ephemeral=True)

    async def finish(self, interaction, status):
        row = db.execute("SELECT * FROM applications WHERE id=?", (self.app_id,)).fetchone()
        if not row or row["status"] != "pending":
            return await interaction.response.send_message("Эта заявка уже обработана.", ephemeral=True)
        guild = interaction.guild
        if guild is None:
            return await interaction.response.send_message("Действие доступно только на сервере.", ephemeral=True)

        # Acknowledge early so Discord does not time out during role/channel operations.
        await interaction.response.defer(ephemeral=True)
        member = guild.get_member(row["user_id"])
        if member is None:
            try:
                member = await guild.fetch_member(row["user_id"])
            except (discord.NotFound, discord.HTTPException):
                member = None

        try:
            if status == "accepted" and member:
                role = guild.get_role(MEMBER_ROLE_ID)
                newcomer = guild.get_role(NEWCOMER_ROLE_ID)
                if role:
                    await member.add_roles(role, reason="Заявка принята")
                if newcomer and newcomer in member.roles:
                    await member.remove_roles(newcomer, reason="Заявка принята")

            db.execute("UPDATE applications SET status=?, reviewer_id=? WHERE id=? AND status='pending'", (status, interaction.user.id, self.app_id))
            db.commit()
            if status == "accepted":
                dest = guild.get_channel(ACCEPTED_APPLICATIONS_CHANNEL_ID)
                text = f"✅ Заявка #{self.app_id} принята: {member.mention}" if member else f"✅ Заявка #{self.app_id} принята (пользователь покинул сервер; ID: {row['user_id']})"
            else:
                dest = guild.get_channel(REJECTED_APPLICATIONS_CHANNEL_ID)
                text = f"❌ Заявка #{self.app_id} отклонена (ID пользователя: {row['user_id']})"
            status_label = "Принята" if status == "accepted" else "Отклонена"
            status_color = discord.Color.green() if status == "accepted" else discord.Color.red()
            review_embed = imperium_embed(title=f"{'✅' if status == 'accepted' else '❌'} Заявка {status_label.lower()}", color=status_color, timestamp=datetime.now(timezone.utc))
            review_embed.add_field(name="Номер заявки", value=f"#{self.app_id}", inline=True)
            review_embed.add_field(name="Заявитель", value=member.mention if member else f"ID: {row['user_id']}", inline=True)
            review_embed.add_field(name="Проверяющий", value=interaction.user.mention, inline=True)
            review_embed.add_field(name="Результат", value=status_label, inline=True)
            review_embed.set_footer(text="Империум Майнкрафтус • Заявки")
            if dest:
                await dest.send(embed=review_embed)
            history = guild.get_channel(INTERVIEW_HISTORY_CHANNEL_ID)
            if history:
                await history.send(embed=format_application_archive(self.app_id, member, row["answers"], interaction.user, status_label, row["created_at"], row["user_id"]))
            await send_log(guild, LOG_STAFF_ACTIONS_ID,
                           f"📨 **Заявка №{self.app_id} {status_label.lower()}**\nКандидат: {member.mention if member else f'ID {row['user_id']}'}\nРешение принял: {interaction.user.mention}")
            await interaction.followup.send("Решение сохранено. Действие записано в журнал персонала.", ephemeral=True)
        except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
            print(f"Application review error: {exc!r}")
            await interaction.followup.send("Не удалось выполнить действие. Проверьте права бота, роли и доступ к каналам.", ephemeral=True)


@bot.command(name="панельзаявок")
@is_admin()
async def application_panel(ctx):
    """Publish the decorated Imperial application panel with a bundled banner."""
    channel = ctx.guild.get_channel(APPLICATION_CHANNEL_ID)
    if not isinstance(channel, discord.TextChannel):
        return await ctx.reply("Канал заявок не найден или это не текстовый канал.")

    embed = imperium_embed(
        title="👑  ИМПЕРИУМ МАЙНКРАФТУС  👑",
        description=(
            "```\n"
            "          ✦ ИМПЕРСКИЙ НАБОР ✦\n"
            "       ЕДИНСТВО • ВЕРНОСТЬ • СИЛА\n"
            "```\n"
            "📜 **СВИТОК ПРИЁМА В ИМПЕРИУМ**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Перед тобой — возможность стать частью Империума,\n"
            "его истории, сообщества и общего дела.\n\n"
            "⚜️ **ПОРЯДОК ПОДАЧИ**\n"
            "`Ⅰ` Нажми кнопку **«Подать заявку»** ниже.\n"
            "`Ⅱ` Ответь на все девять вопросов честно и подробно.\n"
            "`Ⅲ` Дождись решения проверяющего в личном канале.\n\n"
            "🛡️ **ПЕРЕД ПОДАЧЕЙ**\n"
            "• Ознакомься с законами и правилами Империума.\n"
            "• Указывай достоверную информацию.\n"
            "• Не создавай повторную заявку, пока предыдущая\n"
            "  находится на рассмотрении.\n\n"
            "╰┈➤ *Да пребудут с тобой честь и верность.*"
        ),
        color=IMPERIUM_GOLD,
    )
    embed.add_field(
        name="📖 Девять вопросов анкеты",
        value=(
            "Возраст • Имя • Место проживания\n"
            "Интерес • Причина вступления • Законы\n"
            "Источник знакомства • Telegram • Опыт RolePlay"
        ),
        inline=False,
    )
    if ctx.guild.icon:
        embed.set_author(name="👑 Канцелярия Империума", icon_url=ctx.guild.icon.url)
    else:
        embed.set_author(name="👑 Канцелярия Империума")
    embed.set_footer(text="⚜️ Империум Майнкрафтус • Канцелярия набора • ЕДИНСТВО / ВЕРНОСТЬ / СИЛА")
    # A previously configured custom image is kept as a small optional crest;
    # the bundled banner remains the main image and always has a local fallback.
    custom_image_url = get_setting("application_panel_image")
    if custom_image_url and custom_image_url.startswith(("https://", "http://")):
        embed.set_thumbnail(url=custom_image_url)

    # Always attach the bundled image to avoid stale external/CDN URLs.
    banner_path = Path(__file__).resolve().parent / "imperium_banner.png"
    if banner_path.is_file():
        banner = discord.File(str(banner_path), filename="imperium_banner.png")
        embed.set_image(url="attachment://imperium_banner.png")
        await channel.send(embed=embed, view=ApplyView(), file=banner)
    else:
        await channel.send(embed=embed, view=ApplyView())
        await ctx.reply(
            "Панель опубликована, но файл `imperium_banner.png` не найден рядом с Python-файлом. "
            "Распакуй полный архив бота, не отделяя изображение от скрипта."
        )
        return
    await ctx.reply("👑 Новая имперская панель заявок опубликована.", delete_after=8)


@bot.command(name="картинказаявок")
async def set_application_panel_image(ctx, *, image_url: str = ""):
    allowed = (ctx.author.guild_permissions.administrator or ctx.author.guild_permissions.manage_guild or
               any(r.id in (INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID) for r in ctx.author.roles))
    if not allowed:
        return await ctx.reply("Изменять изображение могут только администраторы и проверяющие.")
    image_url = image_url.strip()
    attachment = ctx.message.attachments[0] if ctx.message.attachments else None
    if attachment:
        if not attachment.content_type or not attachment.content_type.startswith("image/"):
            return await ctx.reply("Прикрепите файл изображения.")
        target = ctx.guild.get_channel(APPLICATION_CHANNEL_ID)
        if target is None:
            return await ctx.reply("Канал заявок не найден.")
        uploaded = await target.send(file=await attachment.to_file())
        image_url = uploaded.attachments[0].url
    if not image_url.startswith(("https://", "http://")):
        return await ctx.reply("Прикрепите изображение к сообщению или укажите прямую ссылку на картинку.")
    set_setting("application_panel_image", image_url)
    await ctx.reply("Изображение панели сохранено. Теперь используйте `!панельзаявок`, чтобы опубликовать панель с новым изображением.")



# ----------------------------- COMPLAINTS -----------------------------

COMPLAINT_ACTIVE_STATUSES = ("pending", "in_progress")
COMPLAINT_STAFF_ROLE_IDS = {
    INTERVIEW_CREATE_ROLE_ID, INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID
}


def can_review_complaints(member):
    if member is None:
        return False
    if getattr(member.guild_permissions, "administrator", False) or getattr(member.guild_permissions, "manage_guild", False):
        return True
    return any(role.id in COMPLAINT_STAFF_ROLE_IDS for role in getattr(member, "roles", ()))


def complaint_status_label(status):
    return {
        "pending": "🟡 Новая",
        "in_progress": "🔵 Рассматривается",
        "resolved": "🟢 Решена",
        "rejected": "🔴 Отклонена",
        "closed": "⚫ Закрыта",
    }.get(status, status)


def build_complaint_embed(complaint_id, author, accused, reason, details, evidence, created_at=None, status="pending"):
    embed = imperium_embed(
        title=f"⚖️ ОБРАЩЕНИЕ №{complaint_id:04d}",
        description=(
            "**Империум Майнкрафтус • Служба рассмотрения обращений**\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Обращение зарегистрировано. Материалы доступны только заявителю и уполномоченному персоналу."
        ),
        color=IMPERIUM_GOLD,
        timestamp=datetime.now(timezone.utc),
    )
    embed.add_field(name="👤 Заявитель", value=f"{author.mention}\n`{author.id}`", inline=True)
    embed.add_field(name="🎯 На кого жалоба", value=discord.utils.escape_markdown(accused)[:500], inline=True)
    embed.add_field(name="📌 Категория", value=discord.utils.escape_markdown(reason)[:500], inline=True)
    embed.add_field(name="📝 Описание ситуации", value=discord.utils.escape_markdown(details)[:3500], inline=False)
    if evidence:
        embed.add_field(name="🔗 Доказательства", value=discord.utils.escape_markdown(evidence)[:1000], inline=False)
    embed.add_field(name="📊 Статус", value=complaint_status_label(status), inline=True)
    embed.set_footer(text="Империум Майнкрафтус • Служебное обращение")
    return embed


class ComplaintModal(discord.ui.Modal, title="Новое обращение • Империум"):
    accused = discord.ui.TextInput(label="На кого подаётся жалоба?", placeholder="Имя или упоминание участника", max_length=100)
    reason = discord.ui.TextInput(label="Причина обращения", placeholder="Нарушение правил, оскорбления, злоупотребление…", max_length=120)
    details = discord.ui.TextInput(label="Подробно опишите ситуацию", style=discord.TextStyle.paragraph, placeholder="Что произошло, когда и при каких обстоятельствах?", max_length=1800)
    evidence = discord.ui.TextInput(label="Ссылки на доказательства (необязательно)", style=discord.TextStyle.paragraph, required=False, placeholder="Ссылки на сообщения, изображения или видео. Файлы можно приложить в тикете.", max_length=700)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        guild = interaction.guild
        if guild is None:
            return await interaction.followup.send("Обращения можно отправлять только на сервере.", ephemeral=True)

        existing = db.execute(
            "SELECT id FROM complaints WHERE guild_id=? AND user_id=? AND status IN ('pending','in_progress') LIMIT 1",
            (guild.id, interaction.user.id),
        ).fetchone()
        if existing:
            return await interaction.followup.send(
                f"У вас уже есть незавершённое обращение №{existing['id']:04d}. Дождитесь его рассмотрения.",
                ephemeral=True,
            )

        category = guild.get_channel(TICKETS_CATEGORY_ID)
        if category is None:
            try:
                category = await guild.fetch_channel(TICKETS_CATEGORY_ID)
            except discord.HTTPException:
                category = None
        if not isinstance(category, discord.CategoryChannel):
            return await interaction.followup.send(
                "Категория тикетов не найдена. Проверьте ID категории в настройках бота.", ephemeral=True
            )

        bot_member = guild.me or await guild.fetch_member(bot.user.id)
        perms = category.permissions_for(bot_member)
        if not perms.manage_channels or not perms.view_channel:
            return await interaction.followup.send(
                "Боту нужны права «Управлять каналами» и «Просматривать канал» в категории тикетов.", ephemeral=True
            )

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                attach_files=True, embed_links=True
            ),
            bot_member: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, manage_channels=True,
                read_message_history=True, manage_messages=True
            ),
        }
        for role in guild.roles:
            if role.id in COMPLAINT_STAFF_ROLE_IDS:
                overwrites[role] = discord.PermissionOverwrite(
                    view_channel=True, send_messages=True, read_message_history=True,
                    attach_files=True, embed_links=True
                )

        safe_name = re.sub(r"[^a-z0-9а-яё_-]", "-", interaction.user.name.lower())[:45].strip("-") or str(interaction.user.id)
        channel = None
        complaint_id = None
        try:
            async with application_creation_semaphore:
                channel = await guild.create_text_channel(
                    f"⚖️・жалоба-{safe_name}"[:90], category=category, overwrites=overwrites,
                    reason=f"Новое обращение от {interaction.user}"
                )
            cur = db.execute(
                "INSERT INTO complaints(guild_id,user_id,accused,reason,details,evidence,channel_id,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (guild.id, interaction.user.id, self.accused.value.strip(), self.reason.value.strip(),
                 self.details.value.strip(), self.evidence.value.strip(), channel.id, "pending", now_iso(), now_iso())
            )
            complaint_id = cur.lastrowid
            db.commit()
            embed = build_complaint_embed(
                complaint_id, interaction.user, self.accused.value, self.reason.value,
                self.details.value, self.evidence.value.strip()
            )
            await channel.send(
                content=f"{interaction.user.mention} • <@&{INTERVIEW_REVIEWER_ROLE_ID}> <@&{INTERVIEW_ADMIN_ROLE_ID}>",
                embed=embed, view=ComplaintReviewView(complaint_id),
                allowed_mentions=discord.AllowedMentions(users=True, roles=True, everyone=False),
            )
            await channel.send(
                embed=imperium_embed(
                    title="📎 Дополнительные материалы",
                    description="При необходимости прикрепите сюда скриншоты, файлы или ссылки.\n\n"
                                "**Важно:** отправка жалобы не означает автоматического наказания участника. "
                                "Решение принимает персонал после проверки материалов.",
                    color=IMPERIUM_GOLD,
                )
            )
            await interaction.followup.send(
                f"✅ Обращение **№{complaint_id:04d}** зарегистрировано. Перейдите в приватный канал: {channel.mention}",
                ephemeral=True,
            )
        except Exception as exc:
            print(f"Complaint creation error: {exc!r}")
            if complaint_id is not None:
                db.execute("DELETE FROM complaints WHERE id=?", (complaint_id,))
                db.commit()
            if channel is not None:
                try:
                    await channel.delete(reason="Откат неудачного создания обращения")
                except discord.HTTPException:
                    pass
            await interaction.followup.send(
                "Не удалось создать обращение. Проверьте права бота и настройки категории тикетов.", ephemeral=True
            )


class ComplaintSubmitView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Подать жалобу", style=discord.ButtonStyle.primary, emoji="⚖️", custom_id="imperium:complaint:submit")
    async def submit_complaint(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ComplaintModal())


class ComplaintReviewView(discord.ui.View):
    def __init__(self, complaint_id):
        super().__init__(timeout=None)
        self.complaint_id = int(complaint_id)
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                child.custom_id = f"imperium:complaint:{self.complaint_id}:{child.label.lower().replace(' ', '_')}"

    async def _get_record(self, interaction, allow_finished=False):
        if not can_review_complaints(interaction.user):
            await interaction.response.send_message("У вас нет прав рассматривать обращения.", ephemeral=True)
            return None
        row = db.execute(
            "SELECT * FROM complaints WHERE id=? AND guild_id=?",
            (self.complaint_id, interaction.guild_id),
        ).fetchone()
        if not row:
            await interaction.response.send_message("Обращение не найдено.", ephemeral=True)
            return None
        finished_statuses = ("closed",) if allow_finished else ("resolved", "rejected", "closed")
        if row["status"] in finished_statuses:
            await interaction.response.send_message("Это обращение уже завершено.", ephemeral=True)
            return None
        return row

    async def _set_status(self, interaction, status, label):
        row = await self._get_record(interaction)
        if row is None:
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        db.execute(
            "UPDATE complaints SET status=?, reviewer_id=?, updated_at=? WHERE id=? AND status IN ('pending','in_progress')",
            (status, interaction.user.id, now_iso(), self.complaint_id),
        )
        db.commit()
        channel = interaction.channel
        if channel:
            try:
                embed = imperium_embed(
                    title=f"{label} • Обращение №{self.complaint_id:04d}",
                    description=f"**Ответственный:** {interaction.user.mention}\n**Статус:** {complaint_status_label(status)}",
                    color=discord.Color.green() if status == "resolved" else discord.Color.red() if status == "rejected" else discord.Color.blurple(),
                    timestamp=datetime.now(timezone.utc),
                )
                await channel.send(embed=embed)
                if status in ("resolved", "rejected"):
                    applicant = interaction.guild.get_member(row["user_id"])
                    if applicant:
                        overwrite = channel.overwrites_for(applicant)
                        overwrite.send_messages = False
                        await channel.set_permissions(applicant, overwrite=overwrite)
            except discord.HTTPException as exc:
                print(f"Complaint status update error: {exc!r}")
        await interaction.followup.send(f"Статус обращения обновлён: **{complaint_status_label(status)}**.", ephemeral=True)
        await send_log(interaction.guild, LOG_STAFF_ACTIONS_ID,
                       f"⚖️ Обращение №{self.complaint_id:04d}: **{label}**\nЗаявитель: <@{row['user_id']}>\nПроверяющий: {interaction.user.mention}")

    @discord.ui.button(label="Взять в работу", style=discord.ButtonStyle.primary, emoji="🛡️")
    async def take(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._set_status(interaction, "in_progress", "Принято в работу")

    @discord.ui.button(label="Решена", style=discord.ButtonStyle.success, emoji="✅")
    async def resolve(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._set_status(interaction, "resolved", "Обращение решено")

    @discord.ui.button(label="Отклонить", style=discord.ButtonStyle.danger, emoji="✖️")
    async def reject(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._set_status(interaction, "rejected", "Обращение отклонено")

    @discord.ui.button(label="Закрыть тикет", style=discord.ButtonStyle.secondary, emoji="🔒")
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button):
        row = await self._get_record(interaction, allow_finished=True)
        if row is None:
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        db.execute(
            "UPDATE complaints SET status='closed', reviewer_id=?, updated_at=? WHERE id=?",
            (interaction.user.id, now_iso(), self.complaint_id),
        )
        db.commit()
        try:
            applicant = interaction.guild.get_member(row["user_id"])
            if applicant:
                overwrite = interaction.channel.overwrites_for(applicant)
                overwrite.send_messages = False
                await interaction.channel.set_permissions(applicant, overwrite=overwrite)
            await interaction.channel.edit(name=f"🔒・архив-жалоба-{self.complaint_id:04d}")
            await interaction.channel.send(embed=imperium_embed(
                title="🔒 Обращение закрыто",
                description=f"Тикет закрыт сотрудником {interaction.user.mention}. История и материалы сохранены в канале.",
                color=discord.Color.dark_grey(),
            ))
        except discord.HTTPException as exc:
            print(f"Complaint close error: {exc!r}")
            return await interaction.followup.send("Не удалось закрыть канал. Проверьте права бота.", ephemeral=True)
        await interaction.followup.send("Тикет закрыт и оставлен в архивном виде.", ephemeral=True)
        await send_log(interaction.guild, LOG_STAFF_ACTIONS_ID,
                       f"🔒 Обращение №{self.complaint_id:04d} закрыто: {interaction.user.mention}")


@bot.command(name="панельжалоб")
@is_admin()
async def complaint_panel(ctx):
    channel = ctx.guild.get_channel(COMPLAINTS_CHANNEL_ID)
    if channel is None:
        try:
            channel = await ctx.guild.fetch_channel(COMPLAINTS_CHANNEL_ID)
        except discord.HTTPException:
            channel = None
    if not isinstance(channel, discord.TextChannel):
        return await ctx.reply("Канал подачи жалоб не найден. Проверьте COMPLAINTS_CHANNEL_ID.")

    embed = imperium_embed(
        title="⚖️ СЛУЖБА ОБРАЩЕНИЙ И ЖАЛОБ",
        description=(
            "**ИМПЕРИУМ МАЙНКРАФТУС**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Если вы столкнулись с нарушением правил или некорректным поведением, "
            "вы можете направить официальное обращение администрации.\n\n"
            "**ПОРЯДОК ПОДАЧИ**\n"
            "`01` Нажмите кнопку **«Подать жалобу»**.\n"
            "`02` Укажите участника и подробно опишите ситуацию.\n"
            "`03` Добавьте ссылки на доказательства или прикрепите файлы в созданном тикете.\n"
            "`04` Дождитесь ответа уполномоченного персонала.\n\n"
            "**ВАЖНО ЗНАТЬ**\n"
            "◆ Обращение увидят только вы и уполномоченный персонал.\n"
            "◆ Одна активная жалоба на пользователя одновременно.\n"
            "◆ Жалоба не приводит к автоматическому наказанию — решение принимается после проверки.\n"
            "◆ Указывайте достоверную информацию и не отправляйте заведомо ложные обращения."
        ),
        color=discord.Color.from_rgb(150, 112, 42),
    )
    embed.add_field(name="🛡️ РАССМОТРЕНИЕ", value="Каждое обращение получает номер, статус и отдельный приватный канал для общения с персоналом.", inline=False)
    embed.set_footer(text="IMPERVM • СЛУЖБА ПОРЯДКА  |  Все обращения рассматриваются персоналом")
    await channel.send(embed=embed, view=ComplaintSubmitView())
    await ctx.reply(f"Панель жалоб опубликована в {channel.mention}.", delete_after=8)



# ----------------------------- MODERATION -----------------------------

async def record_mod(guild, user, moderator, action, reason):
    columns = {row["name"]: row for row in db.execute("PRAGMA table_info(moderation_events)").fetchall()}
    values = {
        "guild_id": guild.id, "user_id": user.id, "moderator_id": moderator.id,
        "action": action, "event_type": "warning" if "предупреж" in action.casefold() else "moderation",
        "reason": reason, "created_at": now_iso(),
    }
    required = [name for name, info in columns.items() if info["notnull"] and info["dflt_value"] is None and name != "id"]
    for name in required:
        values.setdefault(name, "")
    names = [name for name in values if name in columns]
    db.execute(
        f"INSERT INTO moderation_events({','.join(names)}) VALUES({','.join('?' for _ in names)})",
        [values[name] for name in names],
    )
    db.commit()
    await send_log(guild, LOG_MOD_ACTIONS_ID, f"🛡️ **{action}**: {user.mention} • Модератор: {moderator.mention}\nПричина: {reason}")


@bot.command(name="очистка", aliases=["очистить"])
@is_staff()
async def clear_messages(ctx, amount: int):
    if not 1 <= amount <= 100:
        return await ctx.reply("⚠️ Укажите число от 1 до 100. Пример: `!очистка 25`.")
    if not ctx.channel.permissions_for(ctx.guild.me).manage_messages:
        return await ctx.reply("❌ У меня нет права **Управлять сообщениями** в этом канале.")
    try:
        deleted = await ctx.channel.purge(limit=amount + 1)
        count = max(0, len(deleted) - 1)  # command message is included in the purge
        embed = imperium_embed(title="🧹 Канал очищен", description=f"Удалено сообщений: **{count}**", color=discord.Color.green())
        embed.set_footer(text=f"Выполнил: {ctx.author.display_name}")
        await ctx.send(embed=embed, delete_after=6)
    except discord.Forbidden:
        await ctx.reply("❌ Discord отказал в удалении. Проверьте права бота.")
    except discord.HTTPException as exc:
        await ctx.reply(f"❌ Не удалось очистить канал: `{exc}`")


@bot.command(name="очиститьлоги", aliases=["чисткалога", "очиститьжурналы"])
@is_admin()
async def clear_old_logs_command(ctx):
    await ctx.reply(f"🧹 Начинаю очистку логов старше {LOG_RETENTION_DAYS} дней. Будут затронуты только сообщения бота в 8 каналах журналов; закреплённые сообщения сохраняются.")
    deleted, failed = await cleanup_old_logs(ctx.guild)
    result = f"✅ Очистка завершена. Удалено старых записей: **{deleted}**."
    if failed:
        result += f" Не удалось удалить: **{failed}** (проверьте права бота)."
    await ctx.send(result)


@bot.command(name="предупреждения")
@is_staff()
async def warnings_list(ctx, member: discord.Member):
    rows = db.execute(
        "SELECT id,reason,created_at FROM warnings WHERE guild_id=? AND user_id=? AND active=1 ORDER BY id DESC",
        (ctx.guild.id, member.id)
    ).fetchall()
    if not rows:
        return await ctx.reply("Активных предупреждений нет.")
    text = "\n".join(f"#{r['id']} — {r['reason']} ({(r['created_at'] or '')[:10]})" for r in rows)
    await ctx.reply(f"Предупреждения {member.mention}:\n{text[:1800]}")


@bot.command(name="выдатьпред")
@is_staff()
async def give_warning(ctx, member: discord.Member, *, reason="Причина не указана"):
    cur = db.execute(
        "INSERT INTO warnings(guild_id,user_id,moderator_id,reason,created_at) VALUES(?,?,?,?,?)",
        (ctx.guild.id, member.id, ctx.author.id, reason, now_iso())
    )
    db.commit()
    total = change_reputation(ctx.guild.id, member.id, ctx.author.id, -1, f"Нарушение: {reason}")
    await publish_rep_history(ctx.guild, member, ctx.author, -1, f"Нарушение: {reason}", total)
    await publish_rep_top(ctx.guild)
    await record_mod(ctx.guild, member, ctx.author, "Предупреждение", reason)
    await send_log(ctx.guild, LOG_WARNINGS_ID, f"⚠️ {member.mention}: {reason} (#{cur.lastrowid})")
    await ctx.reply(f"Предупреждение выдано {member.mention}.")


@bot.command(name="снятьнаказание", aliases=["снятьпред", "снятьпредупреждение"])
@is_staff()
async def remove_warning(ctx, member: discord.Member):
    """Remove the newest active warning belonging to the mentioned member."""
    row = db.execute(
        "SELECT id,reason FROM warnings WHERE guild_id=? AND user_id=? AND active=1 ORDER BY id DESC LIMIT 1",
        (ctx.guild.id, member.id)
    ).fetchone()
    if not row:
        return await ctx.reply(f"У {member.mention} нет активных предупреждений.")

    warning_id = row["id"]
    update_cursor = db.execute("UPDATE warnings SET active=0 WHERE id=? AND guild_id=? AND user_id=? AND active=1",
                               (warning_id, ctx.guild.id, member.id))
    if update_cursor.rowcount != 1:
        db.rollback()
        return await ctx.reply("Предупреждение уже было снято. Повторите команду.")
    db.commit()

    total = change_reputation(ctx.guild.id, member.id, ctx.author.id, 1,
                              f"Восстановление репутации после снятия предупреждения #{warning_id}")
    await publish_rep_history(ctx.guild, member, ctx.author, 1,
                              f"Снято последнее предупреждение #{warning_id}", total)
    await publish_rep_top(ctx.guild)
    await record_mod(ctx.guild, member, ctx.author, "Снятие предупреждения", f"Снято предупреждение #{warning_id}: {row['reason'] or 'без причины'}")
    await send_log(ctx.guild, LOG_WARNINGS_ID,
                   f"✅ Снято последнее предупреждение #{warning_id} у {member.mention}. Сотрудник: {ctx.author.mention}")
    await ctx.reply(f"Последнее активное предупреждение **#{warning_id}** у {member.mention} снято. Репутация восстановлена.")


@bot.command(name="модерация")
@is_staff()
async def moderation_help(ctx):
    await ctx.reply("Команды: `!очистка 10`, `!выдатьпред @участник причина`, `!предупреждения @участник`, `!снятьпред @участник`")


# ----------------------------- SPAM FILTER ----------------------------

recent_messages = {}
spam_strikes = {}
message_bursts = {}

@bot.event
async def on_message(message):
    if message.author.bot or not message.guild:
        await bot.process_commands(message)
        return

    key = (message.guild.id, message.author.id)
    now = datetime.now(timezone.utc)
    previous = recent_messages.get(key)
    burst = message_bursts.setdefault(key, [])
    burst.append(now)
    message_bursts[key] = [stamp for stamp in burst if (now-stamp).total_seconds() <= 10]
    is_repeat = (
        previous is not None
        and previous[0] == message.content
        and (now - previous[1]).total_seconds() < 8
        and bool(message.content.strip())
    )
    mass_ping = len(message.mentions) >= 6 or len(message.role_mentions) >= 4
    rapid_flood = len(message_bursts[key]) >= 8

    if is_repeat or mass_ping or rapid_flood:
        try:
            await message.delete()
        except discord.HTTPException:
            pass
        spam_strikes[key] = spam_strikes.get(key, 0) + 1
        strikes = spam_strikes[key]
        reason = "массовые упоминания" if mass_ping else ("частые сообщения" if rapid_flood else "повторяющиеся сообщения")
        await send_log(message.guild, LOG_WARNINGS_ID,
                       f"🚫 Антиспам: {message.author.mention} — {reason} (нарушений: {strikes})")
        if strikes >= 3 and isinstance(message.author, discord.Member):
            try:
                await message.author.timeout(timedelta(minutes=5), reason="Повторяющийся спам")
                spam_strikes[key] = 0
            except (discord.Forbidden, discord.HTTPException):
                pass
        return

    recent_messages[key] = (message.content, now)
    await bot.process_commands(message)


# ----------------------------- LOGGING --------------------------------

@bot.event
async def on_message_delete(message):
    if message.guild and not message.author.bot:
        channel = log_channel(message.guild, LOG_DELETED_MESSAGES_ID)
        if channel:
            embed = imperium_embed(title="🗑️ Сообщение удалено", color=discord.Color.red(), timestamp=datetime.now(timezone.utc))
            embed.add_field(name="Автор", value=message.author.mention, inline=True)
            embed.add_field(name="Канал", value=message.channel.mention, inline=True)
            embed.add_field(name="Содержание", value=(message.content[:3500] or "[пустое сообщение / вложение]") , inline=False)
            if message.attachments:
                embed.add_field(name="Вложения", value="\n".join(a.url for a in message.attachments)[:1000], inline=False)
            embed.set_footer(text=f"ID сообщения: {message.id} • Империум Майнкрафтус")
            try:
                await channel.send(embed=embed)
            except discord.HTTPException:
                pass

@bot.event
async def on_message_edit(before, after):
    if before.guild and not before.author.bot and before.content != after.content:
        channel = log_channel(before.guild, LOG_EDITED_MESSAGES_ID)
        if channel:
            embed = imperium_embed(title="✏️ Сообщение изменено", color=discord.Color.orange(), timestamp=datetime.now(timezone.utc))
            embed.add_field(name="Автор", value=before.author.mention, inline=True)
            embed.add_field(name="Канал", value=before.channel.mention, inline=True)
            embed.add_field(name="До изменения", value=(before.content[:1500] or "—"), inline=False)
            embed.add_field(name="После изменения", value=(after.content[:1500] or "—"), inline=False)
            embed.set_footer(text=f"ID сообщения: {before.id} • Империум Майнкрафтус")
            try:
                await channel.send(embed=embed)
            except discord.HTTPException:
                pass

@bot.event
async def on_member_update(before, after):
    if before.roles != after.roles:
        added = [r.mention for r in after.roles if r not in before.roles]
        removed = [r.mention for r in before.roles if r not in after.roles]
        await send_log(after.guild, LOG_ROLE_CHANGES_ID, f"Роли {after.mention}\nДобавлены: {', '.join(added) or '—'}\nСняты: {', '.join(removed) or '—'}")


@bot.event
async def on_guild_update(before, after):
    changes = []
    for attr, label in (("name", "Название сервера"), ("description", "Описание"), ("verification_level", "Уровень проверки"), ("default_notifications", "Уведомления по умолчанию"), ("explicit_content_filter", "Фильтр контента"), ("afk_timeout", "Тайм-аут AFK")):
        old, new = getattr(before, attr, None), getattr(after, attr, None)
        if old != new:
            changes.append(f"**{label}:** `{old}` → `{new}`")
    if before.icon != after.icon:
        changes.append("**Иконка сервера:** изменена")
    if changes:
        await send_log(after, LOG_SERVER_CHANGES_ID, "🏛️ **Изменения настроек сервера**\n" + "\n".join(changes))


@bot.event
async def on_guild_channel_create(channel):
    await send_log(channel.guild, LOG_SERVER_CHANGES_ID, f"➕ **Создан канал** {channel.mention} · тип: `{type(channel).__name__}` · категория: {channel.category.name if getattr(channel, 'category', None) else '—'}")


@bot.event
async def on_guild_channel_delete(channel):
    await send_log(channel.guild, LOG_SERVER_CHANGES_ID, f"➖ **Удалён канал** `#{channel.name}` · ID `{channel.id}` · тип: `{type(channel).__name__}`")


@bot.event
async def on_guild_channel_update(before, after):
    changes = []
    for attr, label in (("name", "Название"), ("topic", "Тема"), ("slowmode_delay", "Медленный режим"), ("nsfw", "NSFW"), ("category_id", "Категория"), ("bitrate", "Битрейт"), ("user_limit", "Лимит пользователей")):
        old, new = getattr(before, attr, None), getattr(after, attr, None)
        if old != new:
            changes.append(f"**{label}:** `{old}` → `{new}`")
    if changes:
        await send_log(after.guild, LOG_SERVER_CHANGES_ID, f"📝 **Изменён канал** {after.mention}\n" + "\n".join(changes))


@bot.event
async def on_guild_role_create(role):
    await send_log(role.guild, LOG_SERVER_CHANGES_ID, f"🟢 **Создана роль** {role.mention} · ID `{role.id}`")


@bot.event
async def on_guild_role_delete(role):
    await send_log(role.guild, LOG_SERVER_CHANGES_ID, f"🔴 **Удалена роль** `{role.name}` · ID `{role.id}`")


@bot.event
async def on_guild_role_update(before, after):
    changes = []
    for attr, label in (("name", "Название"), ("color", "Цвет"), ("hoist", "Отображение отдельно"), ("mentionable", "Упоминание"), ("permissions", "Разрешения")):
        old, new = getattr(before, attr), getattr(after, attr)
        if old != new:
            changes.append(f"**{label}:** `{old}` → `{new}`")
    if changes:
        await send_log(after.guild, LOG_SERVER_CHANGES_ID, f"🛡️ **Изменена роль** {after.mention}\n" + "\n".join(changes))


@bot.event
async def on_command_completion(ctx):
    if not ctx.guild or not ctx.command:
        return
    actor = ctx.author
    staff = (actor.guild_permissions.administrator or actor.guild_permissions.manage_guild or
             actor.guild_permissions.manage_messages or can_create_interview_voice(actor))
    if staff:
        args = (ctx.message.content or "")[:900]
        await send_log(ctx.guild, LOG_STAFF_ACTIONS_ID,
                       f"📋 **Команда персонала выполнена**\nСотрудник: {actor.mention}\nКоманда: `{ctx.command.qualified_name}`\nКанал: {ctx.channel.mention}\nВвод: `{args}`")

class RoomRenameModal(discord.ui.Modal, title="Изменить название комнаты"):
    name = discord.ui.TextInput(label="Новое название", max_length=95, required=True)

    def __init__(self, channel_id: int):
        super().__init__(timeout=120)
        self.channel_id = channel_id

    async def on_submit(self, interaction: discord.Interaction):
        channel = interaction.guild.get_channel(self.channel_id) if interaction.guild else None
        row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                         (interaction.guild_id, self.channel_id)).fetchone() if interaction.guild else None
        if not isinstance(channel, discord.VoiceChannel) or not row:
            return await interaction.response.send_message("Комната больше не существует.", ephemeral=True)
        if row["owner_id"] != interaction.user.id:
            return await interaction.response.send_message("Переименовать комнату может только её владелец.", ephemeral=True)
        try:
            await channel.edit(name=str(self.name).strip()[:95], reason=f"Название изменено владельцем {interaction.user}")
            await interaction.response.send_message("Название комнаты изменено.", ephemeral=True)
        except discord.HTTPException:
            await interaction.response.send_message("Не удалось изменить название. Проверьте права бота.", ephemeral=True)


class RoomLimitModal(discord.ui.Modal, title="Установить лимит участников"):
    limit = discord.ui.TextInput(label="Лимит (0 — без ограничений)", placeholder="Например: 10", max_length=2, required=True)

    def __init__(self, channel_id: int):
        super().__init__(timeout=120)
        self.channel_id = channel_id

    async def on_submit(self, interaction: discord.Interaction):
        channel = interaction.guild.get_channel(self.channel_id) if interaction.guild else None
        row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                         (interaction.guild_id, self.channel_id)).fetchone() if interaction.guild else None
        if not isinstance(channel, discord.VoiceChannel) or not row:
            return await interaction.response.send_message("Комната больше не существует.", ephemeral=True)
        if row["owner_id"] != interaction.user.id:
            return await interaction.response.send_message("Изменить лимит может только владелец комнаты.", ephemeral=True)
        try:
            value = int(str(self.limit).strip())
            if not 0 <= value <= 99:
                raise ValueError
        except ValueError:
            return await interaction.response.send_message("Укажите число от 0 до 99.", ephemeral=True)
        try:
            await channel.edit(user_limit=value, reason=f"Лимит изменён владельцем {interaction.user}")
            await interaction.response.send_message("Лимит комнаты обновлён.", ephemeral=True)
        except discord.HTTPException:
            await interaction.response.send_message("Не удалось изменить лимит. Проверьте права бота.", ephemeral=True)


class RoomKickSelect(discord.ui.UserSelect):
    def __init__(self, channel_id: int):
        super().__init__(placeholder="Выберите участника комнаты", min_values=1, max_values=1)
        self.channel_id = channel_id

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        channel = guild.get_channel(self.channel_id) if guild else None
        row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                         (guild.id, self.channel_id)).fetchone() if guild else None
        if not isinstance(channel, discord.VoiceChannel) or not row:
            return await interaction.response.send_message("Комната больше не существует.", ephemeral=True)
        actor = guild.get_member(interaction.user.id)
        target = guild.get_member(self.values[0].id)
        if actor is None or actor.voice is None or actor.voice.channel != channel:
            return await interaction.response.send_message("Вы должны находиться в этой комнате.", ephemeral=True)
        if target is None or target.voice is None or target.voice.channel != channel:
            return await interaction.response.send_message("Выбранный участник уже не находится в этой комнате.", ephemeral=True)
        if target.id == actor.id:
            return await interaction.response.send_message("Нельзя выгнать самого себя этой кнопкой.", ephemeral=True)
        # Universal Discord hierarchy rule: equal or lower top role is allowed.
        if target.top_role.position > actor.top_role.position:
            return await interaction.response.send_message(
                f"Нельзя выгнать {target.mention}: его высшая роль выше вашей в иерархии Discord.", ephemeral=True)
        bot_member = guild.me or guild.get_member(bot.user.id)
        if bot_member is None or not bot_member.guild_permissions.move_members:
            return await interaction.response.send_message("Боту не хватает серверного права «Перемещать участников».", ephemeral=True)
        if target.top_role.position >= bot_member.top_role.position:
            return await interaction.response.send_message("Бот не может переместить этого участника: его роль выше или равна роли бота.", ephemeral=True)
        try:
            await target.move_to(None, reason=f"Удалён из временной комнаты участником {actor}")
            await interaction.response.send_message(f"{target.mention} отключён от голосовой комнаты.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("Discord запретил отключить участника. Проверьте иерархию ролей и право бота «Перемещать участников».", ephemeral=True)
        except discord.HTTPException:
            await interaction.response.send_message("Не удалось отключить участника из-за ошибки Discord.", ephemeral=True)


class RoomKickSelectView(discord.ui.View):
    def __init__(self, channel_id: int):
        super().__init__(timeout=60)
        self.add_item(RoomKickSelect(channel_id))


class TempRoomControlView(discord.ui.View):
    """Persistent controls posted in the built-in chat of each temporary voice room."""
    def __init__(self):
        super().__init__(timeout=None)

    async def _get_room(self, interaction: discord.Interaction):
        channel = interaction.channel
        if not isinstance(channel, discord.VoiceChannel):
            await interaction.response.send_message("Эта панель работает только в чате временной голосовой комнаты.", ephemeral=True)
            return None, None
        row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                         (channel.guild.id, channel.id)).fetchone()
        if not row:
            await interaction.response.send_message("Эта комната не зарегистрирована как временная.", ephemeral=True)
            return None, None
        return channel, row

    @discord.ui.button(label="Поднять комнату", emoji="⬆️", style=discord.ButtonStyle.secondary,
                       custom_id="imperium:temp_room:raise")
    async def raise_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel, row = await self._get_room(interaction)
        if channel is None:
            return
        if row["owner_id"] != interaction.user.id:
            return await interaction.response.send_message("Поднять комнату может только её владелец.", ephemeral=True)
        siblings = sorted((c for c in channel.category.voice_channels if c.id != channel.id), key=lambda c: c.position)
        if not siblings or channel.position <= min(c.position for c in siblings):
            return await interaction.response.send_message("Комната уже находится выше остальных голосовых каналов этой категории.", ephemeral=True)
        try:
            await channel.edit(position=max(0, channel.position - 1), reason=f"Комната поднята владельцем {interaction.user}")
            await interaction.response.send_message("Комната поднята выше в списке каналов категории.", ephemeral=True)
        except discord.HTTPException:
            await interaction.response.send_message("Не удалось изменить позицию комнаты. Проверьте право бота «Управление каналами».", ephemeral=True)

    @discord.ui.button(label="Установить лимит", emoji="👥", style=discord.ButtonStyle.secondary,
                       custom_id="imperium:temp_room:limit")
    async def set_limit(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel, row = await self._get_room(interaction)
        if channel is None:
            return
        if row["owner_id"] != interaction.user.id:
            return await interaction.response.send_message("Изменить лимит может только владелец комнаты.", ephemeral=True)
        await interaction.response.send_modal(RoomLimitModal(channel.id))

    @discord.ui.button(label="Изменить название", emoji="✏️", style=discord.ButtonStyle.secondary,
                       custom_id="imperium:temp_room:rename")
    async def rename_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel, row = await self._get_room(interaction)
        if channel is None:
            return
        if row["owner_id"] != interaction.user.id:
            return await interaction.response.send_message("Переименовать комнату может только её владелец.", ephemeral=True)
        await interaction.response.send_modal(RoomRenameModal(channel.id))

    @discord.ui.button(label="Выгнать участника", emoji="🚪", style=discord.ButtonStyle.danger,
                       custom_id="imperium:temp_room:kick")
    async def kick_member(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel, row = await self._get_room(interaction)
        if channel is None:
            return
        actor = interaction.guild.get_member(interaction.user.id)
        if actor is None or actor.voice is None or actor.voice.channel != channel:
            return await interaction.response.send_message("Чтобы использовать эту кнопку, нужно находиться в комнате.", ephemeral=True)
        await interaction.response.send_message("Выберите участника, которого нужно отключить. Действует иерархия высших ролей Discord: равная или более низкая роль разрешена.", view=RoomKickSelectView(channel.id), ephemeral=True)


async def post_temp_room_panel(channel: discord.VoiceChannel):
    embed = imperium_embed(
        title="🔊 Управление временной комнатой",
        description=(
            "Используйте кнопки ниже для управления комнатой.\n\n"
            "⬆️ **Поднять комнату** — переместить её выше в категории.\n"
            "👥 **Установить лимит** — задать число участников (0 — без лимита).\n"
            "✏️ **Изменить название** — переименовать комнату.\n"
            "🚪 **Выгнать участника** — отключить участника с равной или более низкой высшей ролью."
        ), color=IMPERIUM_GOLD)
    message = await channel.send(embed=embed, view=TempRoomControlView())
    db.execute("UPDATE temp_rooms SET control_message_id=? WHERE guild_id=? AND channel_id=?",
               (message.id, channel.guild.id, channel.id))
    db.commit()
    return message


@bot.event
async def on_voice_state_update(member, before, after):
    if before.channel != after.channel:
        await send_log(member.guild, LOG_VOICE_ID,
                       f"🔊 {member.mention}: {before.channel.name if before.channel else 'не в канале'} → {after.channel.name if after.channel else 'не в канале'}")
    if after.channel and after.channel.id in TEMP_VOICE_TRIGGER_IDS:
        category = after.channel.category
        if category is None:
            return
        channel = None
        try:
            channel = await member.guild.create_voice_channel(
                f"Комната {member.display_name}"[:95], category=category,
                overwrites={
                    member.guild.default_role: discord.PermissionOverwrite(connect=True, view_channel=True, send_messages=True, read_message_history=True),
                    member: discord.PermissionOverwrite(connect=True, view_channel=True, send_messages=True, read_message_history=True, manage_channels=True, move_members=True),
                }
            )
            db.execute("INSERT OR REPLACE INTO temp_rooms(guild_id,owner_id,channel_id) VALUES(?,?,?)",
                       (member.guild.id, member.id, channel.id))
            db.commit()
            await post_temp_room_panel(channel)
            await member.move_to(channel)
        except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
            print(f"Не удалось создать временную комнату для {member} из триггера {after.channel.id}: {type(exc).__name__}: {exc}")
            if channel is not None:
                db.execute("DELETE FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                           (member.guild.id, channel.id))
                db.commit()
                try:
                    await channel.delete(reason="Откат неудачного создания временной комнаты")
                except discord.HTTPException:
                    pass
    if before.channel:
        row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                         (member.guild.id, before.channel.id)).fetchone()
        if row and len(before.channel.members) == 0:
            db.execute("DELETE FROM temp_rooms WHERE guild_id=? AND channel_id=?", (member.guild.id, before.channel.id))
            db.commit()
            try:
                await before.channel.delete(reason="Временная комната пуста")
            except discord.HTTPException:
                pass


@bot.command(name="назватькомнату")
async def rename_room(ctx, *, name: str):
    channel = ctx.author.voice.channel if ctx.guild and ctx.author.voice else None
    if channel is None:
        return await ctx.reply("Сначала зайдите в свою временную голосовую комнату.")
    row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                     (ctx.guild.id, channel.id)).fetchone()
    if not row or row["owner_id"] != ctx.author.id:
        return await ctx.reply("Команду может использовать только владелец своей временной комнаты.")
    name = name.strip()
    if not name:
        return await ctx.reply("Название не должно быть пустым.")
    try:
        await channel.edit(name=name[:95])
    except discord.HTTPException:
        return await ctx.reply("Не удалось изменить название комнаты. Проверьте права бота.")
    await ctx.reply("Название изменено.")


@bot.command(name="лимиткомнаты")
async def room_limit(ctx, limit: int):
    if not 0 <= limit <= 99:
        return await ctx.reply("Лимит должен быть от 0 до 99 (0 — без лимита).")
    channel = ctx.author.voice.channel if ctx.author.voice else None
    row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                     (ctx.guild.id, channel.id if channel else 0)).fetchone()
    if not row or row["owner_id"] != ctx.author.id:
        return await ctx.reply("Вы должны находиться в своей временной комнате.")
    await channel.edit(user_limit=limit)
    await ctx.reply("Лимит обновлён.")


# ----------------------------- XP / LEVELS ----------------------------

xp_last = {}

@bot.event
async def on_member_join(member):
    role = member.guild.get_role(NEWCOMER_ROLE_ID)
    if role:
        try:
            await member.add_roles(role, reason="Автоматическая роль новичка")
        except discord.Forbidden:
            pass
    channel = member.guild.get_channel(WELCOME_CHANNEL_ID)
    db.execute("INSERT OR IGNORE INTO member_stats(guild_id,user_id,joined_at,message_count) VALUES(?,?,?,0)",
               (member.guild.id, member.id, (member.joined_at or datetime.now(timezone.utc)).isoformat()))
    db.commit()
    if channel:
        welcome = imperium_embed(
            title="⚜️ Добро пожаловать в Империум",
            description=(
                f"**{member.mention}**, рады приветствовать тебя в **Империум Майнкрафтус**.\n"
                "Ознакомься с законами, прояви уважение к участникам и найди своё место в нашем сообществе.\n\n"
                "*ЕДИНСТВО • ВЕРНОСТЬ • ЧЕСТЬ*"
            ),
            color=IMPERIUM_GOLD,
            timestamp=datetime.now(timezone.utc),
        )
        if member.guild.icon:
            welcome.set_author(name="ИМПЕРИУМ МАЙНКРАФТУС", icon_url=member.guild.icon.url)
        else:
            welcome.set_author(name="ИМПЕРИУМ МАЙНКРАФТУС")
        welcome.set_thumbnail(url=member.display_avatar.url)
        # Отдельная картинка приветствия. Изображение панели заявок/тикетов не затрагивается.
        welcome_banner_path = Path(__file__).resolve().parent / WELCOME_BANNER_FILENAME
        if welcome_banner_path.is_file():
            welcome.set_image(url=f"attachment://{WELCOME_BANNER_FILENAME}")
            welcome_file = discord.File(str(welcome_banner_path), filename=WELCOME_BANNER_FILENAME)
            await channel.send(embed=welcome, file=welcome_file)
        else:
            print(f"[WELCOME] Не найден файл баннера приветствия: {welcome_banner_path}")
            await channel.send(embed=welcome)



@bot.event
async def on_member_remove(member):
    """Публикует уведомление, когда участник действительно покидает сервер."""
    left_at = datetime.now(timezone.utc)
    joined_at = member.joined_at
    db.execute(
        "INSERT INTO member_departures(guild_id,user_id,username,joined_at,left_at) VALUES(?,?,?,?,?)",
        (member.guild.id, member.id, str(member), joined_at.isoformat() if joined_at else None, left_at.isoformat())
    )
    db.commit()

    channel = member.guild.get_channel(FAREWELL_CHANNEL_ID)
    if channel is None:
        return

    total_left = db.execute(
        "SELECT COUNT(*) AS total FROM member_departures WHERE guild_id=?",
        (member.guild.id,)
    ).fetchone()["total"]

    embed = imperium_embed(
        title="👋 Участник покинул Империум",
        description=f"**{discord.utils.escape_markdown(member.display_name)}** покинул сервер.",
        color=discord.Color.dark_grey(),
        timestamp=left_at
    )
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="Дата вступления", value=discord.utils.format_dt(joined_at, style="D") if joined_at else "Неизвестна", inline=True)
    embed.add_field(name="Дата выхода", value=discord.utils.format_dt(left_at, style="D"), inline=True)
    embed.add_field(name="Всего выходов", value=str(total_left), inline=True)
    embed.set_footer(text=f"Участник ID: {member.id}")
    try:
        await channel.send(embed=embed)
    except (discord.Forbidden, discord.HTTPException) as exc:
        print(f"Не удалось отправить прощание для {member.id}: {exc}")


@bot.event
async def on_message_without_commands(message):
    pass


@bot.listen("on_message")
async def xp_message_listener(message):
    if not message.guild or message.author.bot or not isinstance(message.author, discord.Member):
        return
    if len(message.content.strip()) < 3:
        return

    joined_at = (message.author.joined_at or datetime.now(timezone.utc)).isoformat()
    is_newcomer = newcomer_only(message.author)
    day = datetime.now(timezone.utc).date().isoformat()
    item = (message.guild.id, message.author.id, joined_at, is_newcomer, day)
    try:
        xp_message_queue.put_nowait(item)
    except asyncio.QueueFull:
        # Under extreme load, preserve the event by applying it immediately rather
        # than silently dropping XP. This path should be exceptional and logged.
        print("WARNING: XP queue is full; processing one message synchronously.")
        await process_xp_batch([item])


async def process_xp_batch(batch):
    """Apply a batch of message counters and XP changes in one SQLite transaction."""
    grouped = {}
    for guild_id, user_id, joined_at, is_newcomer, day in batch:
        key = (guild_id, user_id, joined_at, is_newcomer, day)
        grouped[key] = grouped.get(key, 0) + 1

    awarded_guilds = set()
    try:
        for (guild_id, user_id, joined_at, is_newcomer, day), count in grouped.items():
            db.execute(
                "INSERT OR IGNORE INTO member_stats(guild_id,user_id,joined_at,message_count) VALUES(?,?,?,0)",
                (guild_id, user_id, joined_at)
            )
            db.execute(
                "UPDATE member_stats SET message_count=message_count+? WHERE guild_id=? AND user_id=?",
                (count, guild_id, user_id)
            )

            if not is_newcomer:
                continue

            db.execute(
                "INSERT OR IGNORE INTO xp_daily(guild_id,user_id,day,messages,quests_claimed) VALUES(?,?,?,0,'')",
                (guild_id, user_id, day)
            )
            daily = db.execute(
                "SELECT messages,quests_claimed FROM xp_daily WHERE guild_id=? AND user_id=? AND day=?",
                (guild_id, user_id, day)
            ).fetchone()
            old_messages = int(daily["messages"])
            new_messages = old_messages + count
            awarded = (new_messages // 5 - old_messages // 5) * XP_PER_5_MESSAGES
            claimed = set(filter(None, (daily["quests_claimed"] or "").split(",")))

            for threshold, reward, _label in DAILY_QUESTS:
                threshold_key = str(threshold)
                if old_messages < threshold <= new_messages and threshold_key not in claimed:
                    claimed.add(threshold_key)
                    awarded += reward

            db.execute(
                "UPDATE xp_daily SET messages=?,quests_claimed=? WHERE guild_id=? AND user_id=? AND day=?",
                (new_messages, ",".join(sorted(claimed)), guild_id, user_id, day)
            )

            if awarded:
                old_xp = db.execute(
                    "SELECT points FROM xp WHERE guild_id=? AND user_id=?",
                    (guild_id, user_id)
                ).fetchone()
                points = (int(old_xp["points"]) if old_xp else 0) + awarded
                level = int((points / 100) ** 0.5)
                db.execute(
                    "INSERT INTO xp(guild_id,user_id,points,level,updated_at) VALUES(?,?,?,?,?) "
                    "ON CONFLICT(guild_id,user_id) DO UPDATE SET points=excluded.points,level=excluded.level,updated_at=excluded.updated_at",
                    (guild_id, user_id, points, level, now_iso())
                )
                awarded_guilds.add(guild_id)
        db.commit()
    except Exception:
        db.rollback()
        raise

    # Do not edit the public leaderboard for every XP award. A separate task
    # refreshes each affected guild at most once per minute.
    xp_top_pending_guilds.update(awarded_guilds)


async def xp_queue_worker():
    while not bot.is_closed():
        first = await xp_message_queue.get()
        batch = [first]
        await asyncio.sleep(1.0)  # gather a short burst into one DB transaction
        while len(batch) < XP_BATCH_MAXSIZE:
            try:
                batch.append(xp_message_queue.get_nowait())
            except asyncio.QueueEmpty:
                break
        try:
            await process_xp_batch(batch)
        except Exception:
            traceback.print_exc()
            # Retry once through the queue; don't discard earned-message events.
            for item in batch:
                await xp_message_queue.put(item)
            await asyncio.sleep(2)
        finally:
            for _ in batch:
                xp_message_queue.task_done()


@tasks.loop(seconds=60)
async def refresh_xp_leaderboards():
    pending = list(xp_top_pending_guilds)
    for guild_id in pending:
        guild = bot.get_guild(guild_id)
        if guild is None:
            xp_top_pending_guilds.discard(guild_id)
            continue
        await publish_xp_top(guild)
        xp_top_pending_guilds.discard(guild_id)
        await asyncio.sleep(0.5)


@bot.command(name="уровень")
async def level_command(ctx, member: Optional[discord.Member] = None):
    if ctx.guild and ctx.channel.id != MY_LEVEL_CHANNEL_ID:
        return await ctx.reply(f"Команда `!уровень` доступна только в <#{MY_LEVEL_CHANNEL_ID}>.", delete_after=12)
    member = member or ctx.author
    row = db.execute("SELECT points,level FROM xp WHERE guild_id=? AND user_id=?", (ctx.guild.id, member.id)).fetchone()
    await ctx.reply(f"Уровень {member.mention}: **{row['level'] if row else 0}** • Опыт: **{row['points'] if row else 0}**")

@bot.command(name="топновичков")
async def newcomer_top(ctx):
    await publish_xp_top(ctx.guild)
    await ctx.reply(f"Рейтинг новичков опубликован в <#{NEWCOMER_TOP_CHANNEL_ID}>.")

@bot.command(name="квесты")
async def daily_quests(ctx):
    day=datetime.now(timezone.utc).date().isoformat()
    row=db.execute("SELECT messages,quests_claimed FROM xp_daily WHERE guild_id=? AND user_id=? AND day=?",(ctx.guild.id,ctx.author.id,day)).fetchone()
    count=row["messages"] if row else 0
    claimed=set(filter(None,(row["quests_claimed"] if row else "").split(",")))
    lines=[]
    for threshold,reward,label in DAILY_QUESTS:
        status="<:done:> Выполнено" if str(threshold) in claimed else f"{min(count,threshold)}/{threshold} сообщений"
        lines.append(f"• **{label}** — {reward} XP · {status}")
    embed=imperium_embed(title="📜 Ежедневные квесты",description="\n".join(lines),color=IMPERIUM_GOLD)
    embed.set_footer(text="Квесты обновляются ежедневно • XP начисляется автоматически")
    await ctx.reply(embed=embed)


@bot.command(name="опыт")
@is_staff()
async def set_xp(ctx, member: discord.Member, amount: int):
    if amount < 0 or amount > 1_000_000:
        return await ctx.reply("Количество опыта должно быть от 0 до 1 000 000.")
    level = int((amount / 100) ** 0.5)
    db.execute("INSERT INTO xp(guild_id,user_id,points,level,updated_at) VALUES(?,?,?,?,?) "
               "ON CONFLICT(guild_id,user_id) DO UPDATE SET points=excluded.points,level=excluded.level,updated_at=excluded.updated_at",
               (ctx.guild.id, member.id, amount, level, now_iso()))
    db.commit()
    await ctx.reply(f"Опыт {member.mention} установлен: {amount}.")


# ----------------------------- REPUTATION -----------------------------

@bot.command(name="реп")
async def give_rep(ctx, member: discord.Member):
    if member.bot or member.id == ctx.author.id: return await ctx.reply("Нельзя выдать репутацию себе или боту.")
    day=datetime.now(timezone.utc).date().isoformat()
    try:
        db.execute("INSERT INTO rep_given(guild_id,giver_id,receiver_id,day) VALUES(?,?,?,?)",(ctx.guild.id,ctx.author.id,member.id,day))
        db.commit()
    except sqlite3.IntegrityError:
        return await ctx.reply("Вы уже отправляли благодарность сегодня.")
    total=change_reputation(ctx.guild.id,member.id,ctx.author.id,1,"Благодарность участника")
    thanks=ctx.guild.get_channel(THANKS_CHANNEL_ID)
    if thanks:
        embed=imperium_embed(title="💛 Благодарность",description=f"{ctx.author.mention} благодарит {member.mention}!\n**+1 репутация** ⭐",color=IMPERIUM_GOLD)
        try: await thanks.send(embed=embed)
        except discord.HTTPException: pass
    await publish_rep_history(ctx.guild,member,ctx.author,1,"Благодарность участника",total)
    await publish_rep_top(ctx.guild)
    await ctx.reply(f"⭐ Благодарность отправлена. Репутация {member.mention}: **{total}**. Запись опубликована в <#{THANKS_CHANNEL_ID}>.")

@bot.command(name="репповысить")
async def rep_raise(ctx, member: discord.Member, amount: int, *, reason="Поощрение"):
    if not is_reputation_staff(ctx.author): return await ctx.reply("Команда доступна администраторам, проверяющим и уполномоченной роли.")
    if amount < 1 or amount > 100: return await ctx.reply("Количество должно быть от 1 до 100.")
    total=change_reputation(ctx.guild.id,member.id,ctx.author.id,amount,reason)
    await publish_rep_history(ctx.guild,member,ctx.author,amount,reason,total); await publish_rep_top(ctx.guild)
    await ctx.reply(f"Участнику {member.mention} начислено **+{amount}** ⭐. Всего: **{total}**.")

@bot.command(name="репснять")
async def rep_remove(ctx, member: discord.Member, amount: int, *, reason="Нарушение"):
    if not is_reputation_staff(ctx.author): return await ctx.reply("Команда доступна администраторам, проверяющим и уполномоченной роли.")
    if amount < 1 or amount > 100: return await ctx.reply("Количество должно быть от 1 до 100.")
    before=db.execute("SELECT points FROM reputation WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    old=before["points"] if before else 0; actual=-min(old,amount)
    total=change_reputation(ctx.guild.id,member.id,ctx.author.id,actual,reason) if actual else old
    await publish_rep_history(ctx.guild,member,ctx.author,actual,reason,total); await publish_rep_top(ctx.guild)
    await ctx.reply(f"Снято **{-actual}** ⭐. Осталось: **{total}**.")

@bot.command(name="репутация")
async def rep_score(ctx, member: Optional[discord.Member] = None):
    if ctx.channel.id != MY_REP_CHANNEL_ID:
        return await ctx.reply(f"Посмотреть репутацию можно только в <#{MY_REP_CHANNEL_ID}>.",delete_after=8)
    member=member or ctx.author
    row=db.execute("SELECT points FROM reputation WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    embed=imperium_embed(title="⭐ Репутация участника",description=f"{member.mention}\n**{row['points'] if row else 0}** очков репутации",color=IMPERIUM_GOLD)
    await ctx.reply(embed=embed)

@bot.command(name="топрепутации")
async def rep_top_command(ctx):
    await publish_rep_top(ctx.guild)
    await ctx.reply(f"Рейтинг опубликован в <#{REP_TOP_CHANNEL_ID}>.")


# ----------------------------- EVENTS / SUGGESTIONS / POLLS ----------

@bot.command(name="создатьсобытие")
@is_staff()
async def create_event(ctx, date: str, time: str, *, title: str):
    try:
        parsed = datetime.strptime(f"{date} {time}", "%d.%m.%Y %H:%M")
    except ValueError:
        return await ctx.reply("Формат даты: `!создатьсобытие 25.12.2026 18:30 Название`")
    channel = ctx.guild.get_channel(SCHEDULE_CHANNEL_ID)
    if not channel:
        return await ctx.reply("Канал расписания не найден.")
    cur = db.execute("INSERT INTO events(guild_id,creator_id,title,event_time) VALUES(?,?,?,?)",
                     (ctx.guild.id, ctx.author.id, title, parsed.isoformat()))
    db.commit()
    embed = imperium_embed(title=f"📅 Событие #{cur.lastrowid}: {title}",
                          description=f"Дата и время: **{parsed.strftime('%d.%m.%Y %H:%M')}**")
    msg = await channel.send(embed=embed, view=EventSignupView(cur.lastrowid))
    db.execute("UPDATE events SET message_id=? WHERE id=?", (msg.id, cur.lastrowid))
    db.commit()
    await ctx.reply(f"Событие #{cur.lastrowid} опубликовано.")

@bot.command(name="закрытьсобытие")
@is_staff()
async def close_event(ctx, event_id: int):
    cur = db.execute("UPDATE events SET status='closed' WHERE id=? AND guild_id=? AND status='open'",
                     (event_id, ctx.guild.id))
    db.commit()
    await ctx.reply("Событие закрыто." if cur.rowcount else "Открытое событие не найдено.")

@bot.command(name="создатьтурнир")
@is_staff()
async def create_tournament(ctx, tournament_number: int, *, title: str):
    if tournament_number < 1: return await ctx.reply("Номер турнира должен быть положительным числом.")
    exists=db.execute("SELECT id FROM tournaments WHERE guild_id=? AND public_number=?",(ctx.guild.id,tournament_number)).fetchone()
    if exists: return await ctx.reply("Такой номер турнира уже используется.")
    cur=db.execute("INSERT INTO tournaments(guild_id,creator_id,title,public_number) VALUES(?,?,?,?)",(ctx.guild.id,ctx.author.id,title,tournament_number)); db.commit()
    channel=ctx.guild.get_channel(TOURNAMENTS_CHANNEL_ID)
    if not channel: return await ctx.reply("Канал турниров не найден.")
    embed=imperium_embed(title=f"🏅 Турнир №{tournament_number}",description=f"**{title}**\n\nОрганизатор: {ctx.author.mention}\nСтатус: 🟢 Регистрация открыта",color=IMPERIUM_GOLD)
    embed.set_footer(text="Империум Майнкрафтус • Турниры")
    msg=await channel.send(embed=embed)
    db.execute("UPDATE tournaments SET message_id=? WHERE id=?",(msg.id,cur.lastrowid)); db.commit()
    await ctx.reply(f"Турнир №{tournament_number} создан и опубликован.")

@bot.command(name="закрытьтурнир")
@is_staff()
async def close_tournament(ctx, tournament_number: int):
    row=db.execute("SELECT * FROM tournaments WHERE guild_id=? AND public_number=? AND status='open'",(ctx.guild.id,tournament_number)).fetchone()
    if not row: return await ctx.reply("Открытый турнир с таким номером не найден.")
    db.execute("UPDATE tournaments SET status='closed' WHERE id=?",(row["id"],)); db.commit()
    await ctx.reply(f"Турнир №{tournament_number} закрыт. Теперь назначьте победителя: `!победитель {tournament_number} @участник`.")

@bot.command(name="победитель")
@is_staff()
async def tournament_winner(ctx, tournament_number: int, member: discord.Member):
    row=db.execute("SELECT * FROM tournaments WHERE guild_id=? AND public_number=?",(ctx.guild.id,tournament_number)).fetchone()
    if not row: return await ctx.reply("Турнир с таким номером не найден.")
    db.execute("UPDATE tournaments SET winner_id=?,status='closed' WHERE id=?",(member.id,row["id"])); db.commit()
    channel=ctx.guild.get_channel(TOURNAMENTS_CHANNEL_ID)
    published=False
    if channel and row["message_id"]:
        try:
            msg=await channel.fetch_message(row["message_id"])
            embed=msg.embeds[0] if msg.embeds else imperium_embed(title=f"🏅 Турнир №{tournament_number}")
            embed.color=discord.Color.green(); embed.add_field(name="🏆 Победитель",value=member.mention,inline=False); embed.add_field(name="Статус",value="Завершён",inline=True)
            await msg.edit(embed=embed); published=True
        except (discord.NotFound,discord.Forbidden,discord.HTTPException): pass
    if channel and not published:
        await channel.send(embed=imperium_embed(title=f"🏆 Итоги турнира №{tournament_number}",description=f"Победитель: {member.mention}\n**{row['title']}**",color=discord.Color.green()))
        published=True
    await ctx.reply(f"Победитель турнира №{tournament_number}: {member.mention}. Итог опубликован в канале турниров.")


@bot.command(name="предложение")
async def suggestion(ctx, *, text: str):
    cur = db.execute("INSERT INTO suggestions(guild_id,user_id,text) VALUES(?,?,?)",
                     (ctx.guild.id, ctx.author.id, text))
    db.commit()
    channel = ctx.guild.get_channel(SUGGESTIONS_CHANNEL_ID)
    if channel:
        embed = imperium_embed(title=f"💡 Предложение #{cur.lastrowid}", description=text[:4000], color=discord.Color.blue())
        embed.set_author(name=f"Автор: {ctx.author.display_name}")
        embed.set_footer(text="Империум Майнкрафтус • Предложения")
        msg=await channel.send(embed=embed)
        db.execute("UPDATE suggestions SET message_id=? WHERE id=?",(msg.id,cur.lastrowid)); db.commit()
    await ctx.reply(f"Предложение #{cur.lastrowid} отправлено.")

@bot.command(name="решениепредложения")
@is_staff()
async def suggestion_decision(ctx, suggestion_id: int, decision: str):
    if decision not in {"принято", "отклонено"}:
        return await ctx.reply("Укажите `принято` или `отклонено`.")
    row=db.execute("SELECT * FROM suggestions WHERE id=? AND guild_id=?",(suggestion_id,ctx.guild.id)).fetchone()
    if not row: return await ctx.reply("Предложение не найдено.")
    db.execute("UPDATE suggestions SET status=? WHERE id=? AND guild_id=?",(decision,suggestion_id,ctx.guild.id)); db.commit()
    channel=ctx.guild.get_channel(SUGGESTIONS_CHANNEL_ID)
    if channel and row["message_id"]:
        try:
            msg=await channel.fetch_message(row["message_id"]); embed=msg.embeds[0] if msg.embeds else imperium_embed(title=f"Предложение #{suggestion_id}")
            embed.add_field(name="Решение",value="✅ Принято" if decision=="принято" else "❌ Отклонено",inline=False); await msg.edit(embed=embed)
        except (discord.NotFound,discord.Forbidden,discord.HTTPException): pass
    await ctx.reply("Решение сохранено и опубликовано.")

@bot.command(name="создатьопрос")
@is_staff()
async def create_poll(ctx, *, raw: str):
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) < 3 or len(parts) > 6 or any(not p for p in parts):
        return await ctx.reply("Формат: `!создатьопрос Вопрос | Вариант 1 | Вариант 2` (до 5 вариантов)")
    if len(parts[0]) > 250 or any(len(option) > 250 for option in parts[1:]):
        return await ctx.reply("Вопрос и варианты должны быть не длиннее 250 символов каждый.")
    question, options = parts[0], parts[1:]
    cur = db.execute("INSERT INTO polls(guild_id,creator_id,question,options) VALUES(?,?,?,?)",
                     (ctx.guild.id, ctx.author.id, question, "\n".join(options)))
    db.commit()
    channel = ctx.guild.get_channel(POLLS_CHANNEL_ID)
    if channel:
        emoji_list=["1️⃣","2️⃣","3️⃣","4️⃣","5️⃣"]
        embed = imperium_embed(title="🗳️ Голосование", description=f"**{question}**\n\n"+"\n".join(f"{emoji_list[i]} — {option}" for i,option in enumerate(options)),color=discord.Color.blurple())
        embed.set_footer(text="Выберите реакцию, соответствующую вашему варианту")
        msg=await channel.send(embed=embed)
        for emoji in emoji_list[:len(options)]:
            try: await msg.add_reaction(emoji)
            except discord.HTTPException: pass
        db.execute("UPDATE polls SET message_id=? WHERE id=?",(msg.id,cur.lastrowid)); db.commit()
    await ctx.reply("Опрос опубликован с понятными вариантами и реакциями.")


# ----------------------------- CHRONICLE / GALLERY --------------------

@bot.command(name="летопись")
@is_staff()
async def add_chronicle(ctx, *, raw: str):
    title, sep, body = raw.partition("\n")
    if not sep or not title.strip() or not body.strip():
        return await ctx.reply("Формат: `!летопись Название` и на следующей строке описание.")

    channel = ctx.guild.get_channel(CHRONICLE_CHANNEL_ID)
    if channel is None:
        return await ctx.reply("Канал летописи не найден по заданному ID. Проверьте CHRONICLE_CHANNEL_ID.")
    if not isinstance(channel, discord.TextChannel):
        return await ctx.reply("Канал летописи должен быть текстовым.")

    embed = imperium_embed(title=title.strip()[:256], description=body.strip()[:4000], color=IMPERIUM_GOLD)
    embed.set_footer(text=f"Запись летописи • Автор: {ctx.author}")
    try:
        await channel.send(embed=embed)
    except (discord.Forbidden, discord.HTTPException) as exc:
        print(f"Chronicle publish error: {exc!r}")
        return await ctx.reply("Не удалось опубликовать запись. Проверьте права бота на просмотр канала, отправку сообщений и встраивание ссылок.")

    cur = db.execute("INSERT INTO chronicle(guild_id,author_id,title,body,created_at) VALUES(?,?,?,?,?)",
                     (ctx.guild.id, ctx.author.id, title[:150], body, now_iso()))
    db.commit()
    await ctx.reply(f"Запись #{cur.lastrowid} опубликована в канале `{channel.name}`.")

@bot.command(name="записи")
async def chronicle_list(ctx):
    rows = db.execute("SELECT id,title,created_at FROM chronicle WHERE guild_id=? ORDER BY id DESC LIMIT 10",
                      (ctx.guild.id,)).fetchall()
    if not rows:
        return await ctx.reply("Записей пока нет.")
    await ctx.reply("\n".join(f"#{r['id']} — {r['title']} ({r['created_at'][:10]})" for r in rows))

@bot.command(name="вгалерею")
async def add_gallery(ctx, *, description: str):
    attachments=[a for a in ctx.message.attachments if a.content_type and a.content_type.startswith("image/") and a.size<=10*1024*1024]
    if not attachments: return await ctx.reply("Прикрепите изображение размером не более 10 МБ.")
    cur=db.execute("INSERT INTO gallery(guild_id,author_id,description,image_url,created_at) VALUES(?,?,?,?,?)",(ctx.guild.id,ctx.author.id,description,attachments[0].url,now_iso())); db.commit()
    number=cur.lastrowid; sent=[]
    for channel_id in GALLERY_CHANNEL_IDS:
        channel=ctx.guild.get_channel(channel_id)
        if channel:
            embed=imperium_embed(title=f"🖼️ Работа №{number}",description=description[:4000],color=IMPERIUM_GOLD); embed.set_image(url=attachments[0].url); embed.set_footer(text=f"Автор: {ctx.author.display_name} • Империум Майнкрафтус")
            try: await channel.send(embed=embed); sent.append(channel.mention)
            except discord.HTTPException: pass
    if not sent: return await ctx.reply("Работа сохранена в базе, но не опубликована: проверьте ID каналов и права бота.")
    await ctx.reply(f"✅ Работа №{number} опубликована: {', '.join(sent)}")

@bot.command(name="моиработы")
async def my_gallery(ctx, member: Optional[discord.Member] = None):
    member=member or ctx.author
    rows=db.execute("SELECT id,description,created_at FROM gallery WHERE guild_id=? AND author_id=? ORDER BY id DESC LIMIT 10",(ctx.guild.id,member.id)).fetchall()
    if not rows: return await ctx.reply("Работ не найдено.")
    embed=imperium_embed(title=f"🖼️ Работы {member.display_name}",description="\n".join(f"**№{r['id']}** — {r['description'][:140]}" for r in rows),color=IMPERIUM_GOLD)
    await ctx.reply(embed=embed)

@bot.command(name="обнулитьработы")
@is_staff()
async def reset_gallery(ctx, member: discord.Member):
    cur=db.execute("DELETE FROM gallery WHERE guild_id=? AND author_id=?",(ctx.guild.id,member.id)); db.commit()
    await ctx.reply(f"Удалено записей работ участника {member.mention}: **{cur.rowcount}**. Уже опубликованные сообщения в каналах галереи не удалены.")

@bot.command(name="номерработы")
@is_staff()
async def renumber_gallery(ctx, old_number: int, new_number: int):
    if new_number<1: return await ctx.reply("Номер должен быть положительным.")
    conflict=db.execute("SELECT id FROM gallery WHERE id=? AND guild_id=?",(new_number,ctx.guild.id)).fetchone()
    row=db.execute("SELECT id FROM gallery WHERE id=? AND guild_id=?",(old_number,ctx.guild.id)).fetchone()
    if not row: return await ctx.reply("Работа не найдена.")
    if conflict: return await ctx.reply("Новый номер уже занят. Выберите другой.")
    # SQLite primary keys are updated only after conflict validation.
    db.execute("UPDATE gallery SET id=? WHERE id=? AND guild_id=?",(new_number,old_number,ctx.guild.id)); db.commit()
    await ctx.reply(f"Номер работы изменён: **{old_number} → {new_number}**. Существующая публикация в Discord не переименуется автоматически.")

@bot.command(name="расписание")
@is_staff()
async def publish_schedule(ctx, date: str, *, body: str):
    try: parsed=datetime.strptime(date,"%d.%m.%Y")
    except ValueError: return await ctx.reply("Формат: `!расписание 15.12.2026 Текст расписания`.")
    channel=ctx.guild.get_channel(SCHEDULE_CHANNEL_ID)
    if not channel: return await ctx.reply("Канал расписания не найден.")
    embed=imperium_embed(title=f"📅 Расписание на {parsed.strftime('%d.%m.%Y')}",description=body[:4000],color=IMPERIUM_GOLD); embed.set_footer(text=f"Опубликовал(а): {ctx.author.display_name}")
    msg=await channel.send(embed=embed)
    db.execute("INSERT INTO schedules(guild_id,creator_id,schedule_date,body,message_id) VALUES(?,?,?,?,?)",(ctx.guild.id,ctx.author.id,parsed.strftime("%Y-%m-%d"),body,msg.id)); db.commit()
    await ctx.reply(f"Расписание на {date} опубликовано в {channel.mention}.")


# ----------------------------- X10 COMMUNITY SYSTEMS -----------------

class EventSignupView(discord.ui.View):
    """Signup controls for a published event. The event id is stored in custom_id."""
    def __init__(self, event_id: int):
        super().__init__(timeout=None)
        self.event_id = event_id
        self.signup.custom_id = f"imperium:event:{event_id}:signup"
        self.leave.custom_id = f"imperium:event:{event_id}:leave"

    async def _refresh(self, interaction):
        row = db.execute("SELECT title,event_time,status FROM events WHERE id=? AND guild_id=?",
                         (self.event_id, interaction.guild_id)).fetchone()
        if not row or row["status"] != "open":
            return await interaction.response.send_message("Запись на это событие закрыта.", ephemeral=True)
        return row

    @discord.ui.button(label="Записаться", style=discord.ButtonStyle.success)
    async def signup(self, interaction: discord.Interaction, button: discord.ui.Button):
        row = await self._refresh(interaction)
        if not row: return
        db.execute("INSERT INTO event_participants(event_id,guild_id,user_id,status,created_at) VALUES(?,?,?,'registered',?) "
                   "ON CONFLICT(event_id,user_id) DO UPDATE SET status='registered'",
                   (self.event_id, interaction.guild_id, interaction.user.id, now_iso()))
        db.commit()
        count = db.execute("SELECT COUNT(*) n FROM event_participants WHERE event_id=? AND status='registered'", (self.event_id,)).fetchone()["n"]
        await interaction.response.send_message(f"Вы записаны на **{row['title']}**. Участников: **{count}**.", ephemeral=True)

    @discord.ui.button(label="Отменить запись", style=discord.ButtonStyle.secondary)
    async def leave(self, interaction: discord.Interaction, button: discord.ui.Button):
        row = await self._refresh(interaction)
        if not row: return
        db.execute("UPDATE event_participants SET status='cancelled' WHERE event_id=? AND user_id=?",
                   (self.event_id, interaction.user.id)); db.commit()
        await interaction.response.send_message("Ваша запись отменена.", ephemeral=True)


class AdminDashboardView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    async def interaction_check(self, interaction):
        if not interaction.guild or not (interaction.user.guild_permissions.administrator or
            interaction.user.guild_permissions.manage_guild or can_create_interview_voice(interaction.user)):
            await interaction.response.send_message("Панель доступна только администрации и проверяющим.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Заявки", style=discord.ButtonStyle.primary, emoji="📨")
    async def applications(self, interaction, button):
        rows=db.execute("SELECT status,COUNT(*) n FROM applications WHERE guild_id=? GROUP BY status",(interaction.guild_id,)).fetchall()
        text="\n".join(f"**{r['status']}** — {r['n']}" for r in rows) or "Заявок пока нет."
        await interaction.response.send_message(embed=imperium_embed(title="📨 Статистика заявок",description=text,color=IMPERIUM_GOLD),ephemeral=True)

    @discord.ui.button(label="Модерация", style=discord.ButtonStyle.secondary, emoji="🛡️")
    async def moderation(self, interaction, button):
        warnings=db.execute("SELECT COUNT(*) n FROM warnings WHERE guild_id=? AND active=1",(interaction.guild_id,)).fetchone()["n"]
        actions=db.execute("SELECT COUNT(*) n FROM moderation_events WHERE guild_id=?",(interaction.guild_id,)).fetchone()["n"]
        embed = imperium_embed(title="🛡️ Состояние модерации", description="Сводка дисциплинарных событий сервера.", color=IMPERIUM_GOLD)
        embed.add_field(name="Активные предупреждения", value=f"**{warnings}**\nПредупреждения, которые ещё не сняты.", inline=True)
        embed.add_field(name="Всего записей модерации", value=f"**{actions}**\nВсе сохранённые действия модераторов.", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="Активность", style=discord.ButtonStyle.success, emoji="📊")
    async def activity(self, interaction, button):
        members=db.execute("SELECT COUNT(*) n FROM member_stats WHERE guild_id=?",(interaction.guild_id,)).fetchone()["n"]
        tasks_count=db.execute("SELECT COUNT(*) n FROM staff_tasks WHERE guild_id=?",(interaction.guild_id,)).fetchone()["n"]
        embed = imperium_embed(title="📊 Активность и работа персонала", color=IMPERIUM_GOLD)
        embed.add_field(name="Участники с профилем", value=f"**{members}**\nУчастники, для которых сохранена статистика.", inline=True)
        embed.add_field(name="Задачи персонала", value=f"**{tasks_count}**\nЗадачи, зафиксированные сотрудниками через бота.", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="Участники", style=discord.ButtonStyle.secondary, emoji="👥")
    async def participants(self, interaction, button):
        total=interaction.guild.member_count or len(interaction.guild.members)
        newcomers=sum(1 for m in interaction.guild.members if not m.bot and any(r.id==NEWCOMER_ROLE_ID for r in m.roles))
        members=sum(1 for m in interaction.guild.members if not m.bot and any(r.id==MEMBER_ROLE_ID for r in m.roles))
        embed = imperium_embed(title="👥 Состав сервера", color=IMPERIUM_GOLD)
        embed.add_field(name="Всего участников", value=f"**{total}**", inline=True)
        embed.add_field(name="Новички", value=f"**{newcomers}**", inline=True)
        embed.add_field(name="Основной состав", value=f"**{members}**", inline=True)
        embed.set_footer(text="Счётчики формируются по ролям, заданным в конфигурации бота.")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="Репутация и предупреждения", style=discord.ButtonStyle.secondary, emoji="⭐")
    async def discipline(self, interaction, button):
        warnings=db.execute("SELECT COUNT(*) n FROM warnings WHERE guild_id=? AND active=1",(interaction.guild_id,)).fetchone()["n"]
        reps=db.execute("SELECT COUNT(*) n FROM reputation WHERE guild_id=? AND points>0",(interaction.guild_id,)).fetchone()["n"]
        top=db.execute("SELECT user_id,points FROM reputation WHERE guild_id=? ORDER BY points DESC LIMIT 3",(interaction.guild_id,)).fetchall()
        leaders="\n".join(f"<@{r['user_id']}> — {r['points']} ⭐" for r in top) or "Пока нет рейтинга."
        embed = imperium_embed(title="⭐ Репутация и дисциплина", color=IMPERIUM_GOLD)
        embed.add_field(name="Активные предупреждения", value=f"**{warnings}**", inline=True)
        embed.add_field(name="Участники с репутацией", value=f"**{reps}**", inline=True)
        embed.add_field(name="Три лидера рейтинга", value=leaders, inline=False)
        embed.set_footer(text="Рейтинг основан на сохранённых баллах репутации.")
        await interaction.response.send_message(embed=embed,ephemeral=True)

    @discord.ui.button(label="Обновить рейтинги", style=discord.ButtonStyle.primary, emoji="🏆")
    async def rankings(self, interaction, button):
        await interaction.response.defer(ephemeral=True)
        await publish_xp_top(interaction.guild)
        await publish_rep_top(interaction.guild)
        await interaction.followup.send("Рейтинги обновлены.",ephemeral=True)


@bot.command(name="панельадминистрации")
@is_staff()
async def admin_dashboard(ctx):
    embed = imperium_embed(
        title="⚔️ Центр управления Империумом",
        description=("Выберите нужный раздел. Каждая кнопка открывает подробную сводку, "
                     "доступную только вам. Панель предназначена для оперативного контроля работы сервера и персонала."),
        color=IMPERIUM_GOLD,
    )
    embed.add_field(name="📨 Заявки", value="Количество заявок по статусам: ожидают рассмотрения, приняты, отклонены. Используйте этот раздел, чтобы увидеть текущую нагрузку проверяющих.", inline=False)
    embed.add_field(name="🛡️ Модерация", value="Показывает число активных предупреждений и сохранённых событий модерации. Помогает контролировать дисциплинарные меры.", inline=False)
    embed.add_field(name="📊 Активность", value="Отображает число участников с профилями и количество зафиксированных задач персонала.", inline=False)
    embed.add_field(name="👥 Участники", value="Сводка по общему числу участников, новичкам и основному составу.", inline=False)
    embed.add_field(name="⭐ Репутация и предупреждения", value="Показывает активные предупреждения, число участников с положительной репутацией и трёх лидеров рейтинга.", inline=False)
    embed.add_field(name="🏆 Обновить рейтинги", value="Заново публикует актуальные таблицы XP и репутации в настроенных каналах.", inline=False)
    embed.set_footer(text="Сводки конфиденциальны и видны только сотруднику, открывшему панель.")
    await ctx.reply(embed=embed, view=AdminDashboardView())


@bot.command(name="профиль", aliases=["проф"])
async def member_profile(ctx, member: Optional[discord.Member] = None):
    if ctx.guild is None:
        return await ctx.reply("Профиль доступен только на сервере.")
    if ctx.channel.id != MY_LEVEL_CHANNEL_ID:
        return await ctx.reply(f"Команда `!профиль` доступна только в <#{MY_LEVEL_CHANNEL_ID}>.", delete_after=12)
    member=member or ctx.author
    xp=db.execute("SELECT points,level FROM xp WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    rep=db.execute("SELECT points FROM reputation WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    stats=db.execute("SELECT joined_at,message_count FROM member_stats WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    joined=member.joined_at.strftime("%d.%m.%Y") if member.joined_at else "неизвестно"
    points=xp["points"] if xp else 0
    level=xp["level"] if xp else 0
    messages=stats["message_count"] if stats else 0
    achievements=[]
    if messages>=1: achievements.append("💬 Первое слово")
    if messages>=100: achievements.append("🗣️ Активный собеседник")
    if messages>=500: achievements.append("📣 Голос сообщества")
    if points>=100: achievements.append("⭐ Первые 100 XP")
    if points>=1000: achievements.append("🏅 Тысяча опыта")
    if (rep["points"] if rep else 0)>=10: achievements.append("🤝 Уважаемый участник")
    embed=imperium_embed(title=f"🪪 Досье участника • {member.display_name}",color=IMPERIUM_GOLD)
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="Уровень",value=f"**{level}** · {points} XP",inline=True)
    embed.add_field(name="Репутация",value=f"**{rep['points'] if rep else 0}** ⭐",inline=True)
    embed.add_field(name="Сообщения",value=f"**{messages}**",inline=True)
    embed.add_field(name="На сервере с",value=joined,inline=True)
    rank = db.execute("SELECT rank_name,rank_level,role_id FROM member_ranks WHERE guild_id=? AND user_id=?",
                      (ctx.guild.id, member.id)).fetchone()
    # The Discord role is the live source of truth if an older bot version did
    # not write the member_ranks row or the database row became stale.
    live_rank = max((RANK_BY_ID[r.id] for r in member.roles if r.id in RANK_BY_ID),
                    key=lambda item: item[0], default=None)
    if live_rank:
        live_level, live_name = live_rank
        if not rank or rank["rank_level"] != live_level:
            role_id = next((r.id for r in member.roles if r.id in RANK_BY_ID and RANK_BY_ID[r.id][0] == live_level), 0)
            db.execute("INSERT INTO member_ranks(guild_id,user_id,rank_name,rank_level,role_id,updated_at) VALUES(?,?,?,?,?,?) "
                       "ON CONFLICT(guild_id,user_id) DO UPDATE SET rank_name=excluded.rank_name,rank_level=excluded.rank_level,role_id=excluded.role_id,updated_at=excluded.updated_at",
                       (ctx.guild.id, member.id, live_name, live_level, role_id, now_iso()))
            db.commit()
            rank_name = live_name
        else:
            rank_name = rank["rank_name"]
    else:
        rank_name = rank["rank_name"] if rank else None
    awards = db.execute("SELECT emoji,award_name,degree FROM member_awards WHERE guild_id=? AND user_id=? ORDER BY award_id",
                        (ctx.guild.id, member.id)).fetchall()
    embed.add_field(name="Имперское звание", value=f"**{rank_name}**" if rank_name else "Звание отсутствует", inline=False)
    embed.add_field(name="Награды", value="\n".join(f"{a['emoji']} **{a['award_name']}** — {a['degree']} степень" for a in awards[:12]) if awards else "Наград пока нет", inline=False)
    embed.add_field(name="Достижения",value="\n".join(achievements) if achievements else "Пока нет — всё впереди!",inline=False)
    embed.set_footer(text="Империум Майнкрафтус • Личное досье участника")
    await ctx.reply(embed=embed)


@bot.command(name="достижения")
async def member_achievements(ctx, member: Optional[discord.Member] = None):
    member=member or ctx.author
    # Reuse the profile's transparent, threshold-based achievement rules.
    xp=db.execute("SELECT points FROM xp WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    st=db.execute("SELECT message_count FROM member_stats WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    rep=db.execute("SELECT points FROM reputation WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    messages=st["message_count"] if st else 0; points=xp["points"] if xp else 0; reputation=rep["points"] if rep else 0
    items=[(messages>=1,"💬 Первое слово"),(messages>=100,"🗣️ Активный собеседник"),(messages>=500,"📣 Голос сообщества"),(points>=100,"⭐ Первые 100 XP"),(points>=1000,"🏅 Тысяча опыта"),(reputation>=10,"🤝 Уважаемый участник")]
    unlocked=[name for ok,name in items if ok]
    await ctx.reply(embed=imperium_embed(title=f"🏅 Достижения • {member.display_name}",description="\n".join(unlocked) if unlocked else "Пока нет открытых достижений.",color=IMPERIUM_GOLD))


@bot.command(name="задача")
@is_staff()
async def log_staff_task(ctx, *, description: str):
    db.execute("INSERT INTO staff_tasks(guild_id,staff_id,description,created_at) VALUES(?,?,?,?)",(ctx.guild.id,ctx.author.id,description[:500],now_iso())); db.commit()
    await ctx.reply("✅ Задача записана в статистику персонала.")


@bot.command(name="статистикаперсонала")
@is_staff()
async def staff_statistics(ctx, member: Optional[discord.Member] = None):
    if member:
        app_count=db.execute("SELECT COUNT(*) n FROM applications WHERE guild_id=? AND reviewer_id=? AND status IN ('accepted','rejected','closed')",(ctx.guild.id,member.id)).fetchone()["n"]
        task_count=db.execute("SELECT COUNT(*) n FROM staff_tasks WHERE guild_id=? AND staff_id=?",(ctx.guild.id,member.id)).fetchone()["n"]
        interview_count=db.execute("SELECT COUNT(*) n FROM staff_interviews WHERE guild_id=? AND staff_id=?",(ctx.guild.id,member.id)).fetchone()["n"]
        mod_count=db.execute("SELECT COUNT(*) n FROM moderation_events WHERE guild_id=? AND moderator_id=?",(ctx.guild.id,member.id)).fetchone()["n"]
        desc=f"Обработано заявок: **{app_count}**\nСоздано комнат собеседований: **{interview_count}**\nВыполнено задач: **{task_count}**\nДействий модерации: **{mod_count}**"
        title=f"📊 Работа сотрудника • {member.display_name}"
    else:
        rows=db.execute("SELECT staff_id,COUNT(*) n FROM staff_tasks WHERE guild_id=? GROUP BY staff_id ORDER BY n DESC LIMIT 10",(ctx.guild.id,)).fetchall()
        desc="\n".join(f"<@{r['staff_id']}> — **{r['n']}** задач" for r in rows) or "Пока нет записанных задач."
        title="📊 Активность персонала"
    await ctx.reply(embed=imperium_embed(title=title,description=desc,color=IMPERIUM_GOLD))


@bot.command(name="списоксобытия")
@is_staff()
async def event_roster(ctx, event_id: int):
    row=db.execute("SELECT title FROM events WHERE id=? AND guild_id=?",(event_id,ctx.guild.id)).fetchone()
    if not row: return await ctx.reply("Событие не найдено.")
    people=db.execute("SELECT user_id,attended FROM event_participants WHERE event_id=? AND status='registered' ORDER BY created_at",(event_id,)).fetchall()
    lines=[f"{'✅' if r['attended'] else '📝'} <@{r['user_id']}>" for r in people]
    await ctx.reply(embed=imperium_embed(title=f"📋 Запись на событие #{event_id}: {row['title']}",description="\n".join(lines) if lines else "Пока никто не записался.",color=IMPERIUM_GOLD))


@bot.command(name="отметитьпосещение")
@is_staff()
async def mark_event_attendance(ctx, event_id: int, member: discord.Member):
    cur=db.execute("UPDATE event_participants SET attended=1 WHERE event_id=? AND guild_id=? AND user_id=? AND status='registered'",(event_id,ctx.guild.id,member.id)); db.commit()
    await ctx.reply("✅ Присутствие отмечено." if cur.rowcount else "Участник не записан на это событие.")


@bot.command(name="резервнаякопия")
@is_admin()
async def backup_database(ctx):
    try:
        db.commit()
        backup_dir=Path("backups"); backup_dir.mkdir(exist_ok=True)
        target=backup_dir / f"imperium_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.db"
        await asyncio.to_thread(create_database_backup, target)
        await ctx.reply(f"✅ Резервная копия создана: `{target.as_posix()}`. Скачайте её с хостинга и храните отдельно.")
    except Exception as exc:
        await ctx.reply(f"Не удалось создать резервную копию: `{type(exc).__name__}`.")


@tasks.loop(hours=24)
async def automatic_backup():
    try:
        db.commit()
        backup_dir=Path("backups"); backup_dir.mkdir(exist_ok=True)
        target=backup_dir / f"imperium_auto_{datetime.now(timezone.utc).strftime('%Y%m%d')}.db"
        await asyncio.to_thread(create_database_backup, target)
        # Retain the newest 14 automatic copies.
        files=sorted(backup_dir.glob("imperium_auto_*.db"),key=lambda x:x.stat().st_mtime,reverse=True)
        for old in files[14:]: old.unlink(missing_ok=True)
    except Exception:
        traceback.print_exc()


@tasks.loop(hours=24)
async def monthly_log_cleanup():
    now = datetime.now(timezone.utc)
    if now.day != 1:
        return

    month_key = now.strftime("%Y-%m")
    if get_setting("last_log_cleanup_month") == month_key:
        return

    total_deleted = 0
    total_failed = 0
    for guild in bot.guilds:
        deleted, failed = await cleanup_old_logs(guild)
        total_deleted += deleted
        total_failed += failed

    # Retry on the next daily run if Discord permissions/API errors occurred.
    if total_failed == 0:
        set_setting("last_log_cleanup_month", month_key)

    print(f"Monthly log cleanup: deleted={total_deleted}, failed={total_failed}")


@tasks.loop(hours=24)
async def anniversary_check():
    today=datetime.now(timezone.utc).date()
    for guild in bot.guilds:
        channel=guild.get_channel(WELCOME_CHANNEL_ID)
        if not channel: continue
        for member in guild.members:
            if member.bot or not member.joined_at: continue
            joined=member.joined_at.date()
            if joined.month==today.month and joined.day==today.day and joined.year<today.year:
                exists=db.execute("SELECT 1 FROM anniversary_sent WHERE guild_id=? AND user_id=? AND year=?",(guild.id,member.id,today.year)).fetchone()
                if not exists:
                    try:
                        await channel.send(f"🎉 Сегодня годовщина вступления {member.mention} в Империум! Уже **{today.year-joined.year}** лет с нами. Спасибо, что вы часть сообщества!")
                        db.execute("INSERT OR IGNORE INTO anniversary_sent(guild_id,user_id,year) VALUES(?,?,?)",(guild.id,member.id,today.year)); db.commit()
                    except discord.HTTPException: pass


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound): return
    if isinstance(error, commands.CheckFailure): return await ctx.reply("У вас недостаточно прав для этой команды.")
    if isinstance(error, commands.MissingRequiredArgument): return await ctx.reply(f"Не хватает аргумента: `{error.param.name}`. Используйте `!помощь`.")
    if isinstance(error, commands.BadArgument): return await ctx.reply("Не удалось распознать аргумент. Проверьте упоминание участника и числа.")
    if isinstance(error, commands.CommandOnCooldown): return await ctx.reply(f"Подождите {error.retry_after:.1f} сек.")
    detail=''.join(traceback.format_exception(type(error), error, error.__traceback__))[-3500:]
    print(f"Command error: {detail}")
    if ctx.guild:
        await send_log(ctx.guild, LOG_MOD_ACTIONS_ID, f"⚠️ Ошибка команды `{ctx.command}` у {ctx.author.mention}\n```py\n{detail[:3000]}\n```")
    try: await ctx.reply("Произошла ошибка команды. Подробности записаны в журнал.")
    except discord.HTTPException: pass


@tasks.loop(minutes=1)
async def event_reminder_check():
    now=datetime.now()
    upcoming=db.execute("SELECT id,guild_id,title,event_time FROM events WHERE status='open'").fetchall()
    for event in upcoming:
        try: event_time=datetime.fromisoformat(event["event_time"])
        except (TypeError,ValueError): continue
        if not (now <= event_time <= now+timedelta(minutes=15)): continue
        already=db.execute("SELECT 1 FROM event_reminders WHERE event_id=?",(event["id"],)).fetchone()
        if already: continue
        guild=bot.get_guild(event["guild_id"])
        if not guild: continue
        channel=guild.get_channel(SCHEDULE_CHANNEL_ID)
        members=db.execute("SELECT user_id FROM event_participants WHERE event_id=? AND status='registered'",(event["id"],)).fetchall()
        mentions=" ".join(f"<@{r['user_id']}>" for r in members)
        if channel:
            try:
                await channel.send(f"⏰ Напоминание: **{event['title']}** начнётся через 15 минут!\n{mentions}"[:1900])
            except discord.HTTPException: continue
        db.execute("INSERT OR IGNORE INTO event_reminders(event_id,sent_at) VALUES(?,?)",(event["id"],now_iso()))
        db.commit()


# ------------------------ IMPERIAL RANKS & AWARDS -----------------------

AWARDS = [
    (1,"Клановый Орден Верности","🎖",7),(2,'Клановый Орден «Воевода»',"🥉🥈🥇",3),
    (3,'Клановый Орден «Билдер»',"🏗",17),(4,"Клановая Награда Игромана","🏆",15),
    (5,"Значки Титулы КИ","📃",7),(6,"Защитник Клана","🛡",10),(7,"Воин Клана","🗡",10),
    (8,"Клановый Милиционер","🛂",7),(9,"Клановый Спонсор","💴💵💶💷💳💰",6),
    (10,"Клановый Миротворец","🌏",7),(11,"Активист Клана","🏅",17),
    (12,"Клановый Мудрец","📝📗📘📙📕📓📔",7),(13,"Клановый Аркесирант","🎼",12),
    (14,"Клановый Фотограф","📸",12),(15,"Великий Высший Клановый Орден Благочестия","🏛",3),
    (16,"Клановый Орден Чести","🔆",7),(17,"Клановый Оператор","🎥",12),
    (18,"Клановый Экспедиционер","🗺",9),(19,"Клановый Интеллигент","🟢🟡🟠🔴🔵🟣⚪",7),
    (20,"Клановый Игроман","💫",17),(21,"Клановый Коллекционер","🪙",25),
    (22,"Труженник Клана","⚒️",17),(23,"Кланового Мужества","✴️",5),
    (24,"Кланового Лидерства","⚜️",9),(25,"За Спасение Клана","⛑",3),
    (26,"За Победу над Врагом Клана","🪖",3),(27,"Дизайнер Клана","🕍",12),
    (28,"Клановой Власти","👑",3),(29,"ЗВУС — За Выдающиеся Умственные Способности","🧠",5),
    (30,"ИПДГК — Избранник Получивший Доверие Главы Клана","⛰",3),
    (31,"ИПДСК — Избранник Получивший Доверие Создателя Клана","🏔",3),
    (32,"За Смелость Инициативы","✳️",12),(33,"За Клановое Содружество","❇️",7),
    (34,"Клановый Просветитель","☦️",10),(35,"Орден Алой Звезды","🌟",1),
    (36,"ЗИСГ — За Искупление Своих Грехов","🔅",3),(37,"Художник Клана","🎨",12),
    (38,"Клановый Олимпиец","⚡️",12),(39,"Клановый Механик","⚙️",12),
    (40,"Образцовый Соклановец","©️",3),(41,"Добытчик Клана","💼",7),
    (42,"Ветеран Клановой Войны","⚔️",7),(43,"Опора Клана","🪨",7),
    (44,"Хранитель Клана","⏳",7),(45,"Гвардеец Клана","🔱",3),
    (46,"Клановый Патриот","🚩",7),(47,"Производитель Мини-Игр","🧱",5),
    (48,"Клановый Политик","🌐",7),(49,"Защитник Единства","👨‍👨‍👦‍👦",5),
    (50,"Клановой Ответственности","💠",3),
]
AWARD_BY_ID = {item[0]: item for item in AWARDS}
SPECIAL_AWARD_NAMES = {5: ["Ассистент КИ", "Ведущий КИ", "Ведующий КИ", "Соавтор КИ", "Разработчик КИ", "Автор КИ", "Владелец КИ"]}
SPECIAL_AWARD_EMOJI = {
    2: ["🥉","🥈","🥇"], 5: ["📃","📄","📑","📜","📒","📖","📚"],
    9: ["💴","💵","💶","💷","💳","💰"],
    12: ["📝","📗","📘","📙","📕","📓","📔"],
    19: ["🟢","🟡","🟠","🔴","🔵","🟣","⚪"],
}

def public_authority_title(member):
    roles = {r.id for r in member.roles}
    # Attribute an action to the highest public rank the issuer actually has.
    # The hidden authorization role is never exposed in public output.
    for level, name, role_id in reversed(RANK_ROLES):
        if role_id in roles:
            return name
    if HIDDEN_AUTH_ROLE_ID in roles:
        return "Уполномоченный представитель"
    return member.display_name

def can_manage_ranks(member):
    roles={r.id for r in member.roles}
    return bool(roles & {HIDDEN_AUTH_ROLE_ID,PRIMARCH_ROLE_ID,REGENT_ROLE_ID,IMPERIAL_ROLE_ID})

def can_manage_awards(member):
    return can_manage_ranks(member)

def current_rank_level(member):
    levels=[RANK_BY_ID[r.id][0] for r in member.roles if r.id in RANK_BY_ID]
    return max(levels, default=0)

@bot.command(name="выдатьзвание")
async def assign_rank(ctx, member: discord.Member, *, rank_and_reason: str):
    if not can_manage_ranks(ctx.author):
        return await ctx.reply("Недостаточно полномочий для изменения званий.")

    # Звание можно указать номером из !списокзваний или полным названием.
    first_token, _, remainder = rank_and_reason.strip().partition(" ")
    matched = None
    if first_token.isdigit():
        rank_number = int(first_token)
        matched = next((item for item in RANK_ROLES if item[0] == rank_number), None)
        reason = remainder.strip() or "Причина не указана"
        if not matched:
            return await ctx.reply(f"Звания с номером **{rank_number}** нет в списке. Используй `!списокзваний`.")
    else:
        matched = next((item for item in sorted(RANK_ROLES, key=lambda x: len(x[1]), reverse=True)
                        if rank_and_reason.casefold().startswith(item[1].casefold())), None)
        if not matched:
            normalized = (rank_and_reason.casefold()
                          .replace("генерал 1 ранга", "генерал i ранга")
                          .replace("генерал 2 ранга", "генерал ii ранга")
                          .replace("генерал 3 ранга", "генерал iii ранга"))
            matched = next((item for item in RANK_ROLES if normalized.startswith(item[1].casefold())), None)
        if not matched:
            return await ctx.reply("Укажи номер звания из `!списокзваний` или его точное название.")
        reason = rank_and_reason[len(matched[1]):].strip() or "Причина не указана"

    level,name,role_id=matched
    actor_roles={r.id for r in ctx.author.roles}
    if level==38 and not (actor_roles & {IMPERIAL_ROLE_ID,HIDDEN_AUTH_ROLE_ID}):
        return await ctx.reply("Назначить Императора может только действующий Император или обладатель скрытой уполномоченной роли.")
    role=ctx.guild.get_role(role_id)
    if role is None: return await ctx.reply(f"Роль звания **{name}** с ID `{role_id}` не найдена на сервере.")
    old=db.execute("SELECT rank_name,rank_level,role_id FROM member_ranks WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    if old and old["rank_level"]==level: return await ctx.reply("У участника уже установлено это звание.")
    if old:
        old_role=ctx.guild.get_role(old["role_id"])
        if old_role and old_role in member.roles: await member.remove_roles(old_role,reason="Изменение имперского звания")
    if level==38:
        previous=ctx.guild.get_role(IMPERIAL_ROLE_ID)
        for m in ctx.guild.members:
            if m.id!=member.id and previous and previous in m.roles:
                await m.remove_roles(previous,reason="Назначен новый Император")
                db.execute("DELETE FROM member_ranks WHERE guild_id=? AND user_id=?",(ctx.guild.id,m.id))
        # Also remove imperial role from any other cached member.
    await member.add_roles(role,reason=f"Имперское звание: {name}. {reason}")
    db.execute("INSERT INTO member_ranks(guild_id,user_id,rank_name,rank_level,role_id,updated_at) VALUES(?,?,?,?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET rank_name=excluded.rank_name,rank_level=excluded.rank_level,role_id=excluded.role_id,updated_at=excluded.updated_at",(ctx.guild.id,member.id,name,level,role_id,now_iso()))
    actor_title=public_authority_title(ctx.author)
    db.execute("INSERT INTO rank_history(guild_id,user_id,rank_name,rank_level,actor_id,actor_title,reason,action,created_at) VALUES(?,?,?,?,?,?,?,'assigned',?)",(ctx.guild.id,member.id,name,level,ctx.author.id,actor_title,reason,now_iso())); db.commit()
    await send_log(ctx.guild,LOG_STAFF_ACTIONS_ID,f"🏅 Изменение звания\nУчастник: {member.mention}\nЗвание: **{name}** (№{level})\nВыдал: **{actor_title}**\nПричина: {reason}")
    chronicle_sent = await send_log(
        ctx.guild,
        CHRONICLE_CHANNEL_ID,
        f"🏅 **Имперское звание присвоено**\nУчастник: {member.mention}\nЗвание: **{name}** (№{level})\nВыдал: **{actor_title}**\nПричина: {reason}"
    )
    reply_text = f"{member.mention} получает звание **{name}** (№{level}).\nПричина: {reason}"
    if not chronicle_sent:
        reply_text += "\n⚠️ Звание назначено, но запись в летопись не отправлена. Проверь ID канала и права бота."
    await ctx.reply(embed=imperium_embed(title="⚜️ Имперское звание назначено",description=reply_text,color=IMPERIUM_GOLD))

@bot.command(name="снятьзвание")
async def remove_rank(ctx, member: discord.Member, *, reason="Причина не указана"):
    if not can_manage_ranks(ctx.author): return await ctx.reply("Недостаточно полномочий.")
    old=db.execute("SELECT rank_name,rank_level,role_id FROM member_ranks WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    if not old: return await ctx.reply("У участника нет звания в реестре.")
    role=ctx.guild.get_role(old["role_id"])
    if role and role in member.roles: await member.remove_roles(role,reason=reason)
    db.execute("DELETE FROM member_ranks WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id))
    db.execute("INSERT INTO rank_history(guild_id,user_id,rank_name,rank_level,actor_id,actor_title,reason,action,created_at) VALUES(?,?,?,?,?,?,?,'removed',?)",(ctx.guild.id,member.id,old["rank_name"],old["rank_level"],ctx.author.id,public_authority_title(ctx.author),reason,now_iso())); db.commit()
    await send_log(ctx.guild,LOG_STAFF_ACTIONS_ID,f"Звание **{old['rank_name']}** снято с {member.mention}. Выдал: **{public_authority_title(ctx.author)}**. Причина: {reason}")
    await ctx.reply(f"Звание **{old['rank_name']}** снято с {member.mention}. История сохранена.")

@bot.command(name="списокзваний")
async def list_ranks(ctx):
    await ctx.reply(embed=imperium_embed(title="⚜️ Иерархия Империума",description="\n".join(f"**{n}.** {name}" for n,name,_ in RANK_ROLES),color=IMPERIUM_GOLD))

@bot.command(name="историязваний")
async def rank_history(ctx, member: discord.Member):
    rows=db.execute("SELECT rank_name,actor_title,reason,action,created_at FROM rank_history WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 20",(ctx.guild.id,member.id)).fetchall()
    lines=[f"**{len(rows)-i}.** {r['created_at'][:10]} — {'назначено' if r['action']=='assigned' else 'снято'}: **{r['rank_name']}** · выдал: {r['actor_title']} · {r['reason'] or '—'}" for i,r in enumerate(rows)]
    await ctx.reply(embed=imperium_embed(title=f"📜 История званий • {member.display_name}",description="\n".join(lines) if lines else "История пуста.",color=IMPERIUM_GOLD))

@bot.command(name="сброситьисториюзваний")
async def reset_rank_history(ctx, member: discord.Member):
    if not can_manage_ranks(ctx.author): return await ctx.reply("Недостаточно полномочий.")
    db.execute("DELETE FROM rank_history WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)); db.commit()
    await send_log(ctx.guild,LOG_STAFF_ACTIONS_ID,f"История званий участника {member.mention} очищена пользователем {ctx.author.mention}. Текущее звание не изменено.")
    await ctx.reply(f"История званий {member.mention} очищена. Текущее звание сохранено; новая история начнётся с №1.")

class BulkRankHistoryResetView(discord.ui.View):
    def __init__(self, requester_id):
        super().__init__(timeout=60)
        self.requester_id=requester_id
    async def interaction_check(self, interaction):
        if interaction.user.id != self.requester_id:
            await interaction.response.send_message("Подтвердить может только инициатор команды.",ephemeral=True)
            return False
        if IMPERIAL_ROLE_ID not in [r.id for r in interaction.user.roles]:
            await interaction.response.send_message("Массовый сброс доступен только Императору.",ephemeral=True)
            return False
        return True
    @discord.ui.button(label="Подтвердить сброс истории",style=discord.ButtonStyle.danger,emoji="⚠️")
    async def confirm(self, interaction, button):
        db.execute("DELETE FROM rank_history WHERE guild_id=?",(interaction.guild.id,)); db.commit()
        await send_log(interaction.guild,LOG_STAFF_ACTIONS_ID,f"Император {interaction.user.mention} выполнил массовый сброс истории званий. Текущие звания участников не изменены.")
        for child in self.children: child.disabled=True
        await interaction.response.edit_message(content="История званий всего сервера очищена. Текущие звания сохранены.",view=self)
    @discord.ui.button(label="Отмена",style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction, button):
        for child in self.children: child.disabled=True
        await interaction.response.edit_message(content="Массовый сброс отменён.",view=self)

@bot.command(name="массовыйсбросисториизваний")
async def bulk_reset_rank_history(ctx):
    if IMPERIAL_ROLE_ID not in [r.id for r in ctx.author.roles]:
        return await ctx.reply("Массовый сброс истории доступен только Императору.")
    await ctx.reply("⚠️ Будет очищена история званий всех участников. Текущие звания и роли останутся без изменений. Подтверди действие.",view=BulkRankHistoryResetView(ctx.author.id))

@bot.command(name="объявитьимператора")
async def announce_emperor(ctx, member: discord.Member):
    roles={r.id for r in ctx.author.roles}
    if not (roles & {HIDDEN_AUTH_ROLE_ID,IMPERIAL_ROLE_ID}): return await ctx.reply("Недостаточно полномочий.")
    await send_log(ctx.guild,CHRONICLE_CHANNEL_ID,f"👑 **Императорский указ**\nИмператором объявляется {member.mention}.\nЕДИНСТВО • ВЕРНОСТЬ • СИЛА")
    await ctx.reply("Публичное объявление отправлено в летопись.")

@bot.command(name="панельнаград", aliases=["награды"])
async def award_panel(ctx):
    pages=[]
    for i in range(0,len(AWARDS),10):
        pages.append("\n".join(f"**{n}.** {emoji} {name} — до {maximum} степени" for n,name,emoji,maximum in AWARDS[i:i+10]))
    for page_index, page_text in enumerate(pages, start=1):
        embed=imperium_embed(title=f"🏅 Реестр наград Империума • {page_index}/5",description=page_text,color=IMPERIUM_GOLD)
        if page_index == 1:
            embed.add_field(name="Управление",value="Выдать: `!выдатьнаграду @участник НОМЕР СТЕПЕНЬ причина`\nНесколько: `!выдатьнаграды @участник 1:2,4:1 причина`\nСнять: `!снятьнаграду @участник НОМЕР причина`\nИстория: `!историянаград @участник`",inline=False)
        await ctx.send(embed=embed)

@bot.command(name="выдатьнаграду", aliases=["выдн"])
async def issue_award(ctx, member: discord.Member, award_id: int, degree: int, *, reason="Причина не указана"):
    if not can_manage_awards(ctx.author): return await ctx.reply("Недостаточно полномочий для выдачи наград.")
    award=AWARD_BY_ID.get(award_id)
    if not award: return await ctx.reply("Номер награды должен быть от 1 до 50.")
    _,name,emoji_spec,maximum=award
    if degree<1 or degree>maximum: return await ctx.reply(f"Для этой награды допустимы степени от 1 до {maximum}.")
    display_name = SPECIAL_AWARD_NAMES[award_id][degree-1] if award_id in SPECIAL_AWARD_NAMES else name
    if award_id==35 and IMPERIAL_ROLE_ID not in [r.id for r in ctx.author.roles]:
        return await ctx.reply("Орден Алой Звезды может выдавать только Император.")
    emoji= SPECIAL_AWARD_EMOJI[award_id][degree-1] if award_id in SPECIAL_AWARD_EMOJI else emoji_spec*degree
    old=db.execute("SELECT degree FROM member_awards WHERE guild_id=? AND user_id=? AND award_id=?",(ctx.guild.id,member.id,award_id)).fetchone()
    if old and old["degree"]==degree: return await ctx.reply("У участника уже есть эта степень награды.")
    action="promoted" if old else "issued"
    # Some older imperium.db files have actor_id NOT NULL directly on
    # member_awards. Build the insert from the actual schema and always fill it.
    award_columns = {row["name"] for row in db.execute("PRAGMA table_info(member_awards)").fetchall()}
    award_values = {
        "guild_id": ctx.guild.id, "user_id": member.id, "award_id": award_id,
        "award_name": display_name, "emoji": emoji, "degree": degree,
        "updated_at": now_iso(), "awarded_at": now_iso(),
        "actor_id": ctx.author.id,
    }
    insert_columns = [name for name in award_values if name in award_columns]
    placeholders = ",".join("?" for _ in insert_columns)
    update_columns = [name for name in ("award_name", "emoji", "degree", "updated_at", "actor_id")
                      if name in insert_columns and name not in ("guild_id", "user_id", "award_id")]
    update_sql = ",".join(f"{name}=excluded.{name}" for name in update_columns)
    sql = (f"INSERT INTO member_awards({','.join(insert_columns)}) VALUES({placeholders}) "
           f"ON CONFLICT(guild_id,user_id,award_id) DO UPDATE SET {update_sql}")
    db.execute(sql, [award_values[name] for name in insert_columns])
    actor_title=public_authority_title(ctx.author)
    db.execute("INSERT INTO award_history(guild_id,user_id,award_id,award_name,emoji,degree,actor_id,actor_title,reason,action,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(ctx.guild.id,member.id,award_id,display_name,emoji,degree,ctx.author.id,actor_title,reason,action,now_iso())); db.commit()
    await send_log(ctx.guild,CHRONICLE_CHANNEL_ID,f"🏅 **Награда {'повышена' if old else 'выдана'}**\n{member.mention}\n{emoji} **{display_name}** — {degree} степень\nВыдал: **{actor_title}**\nПричина: {reason}")
    await ctx.reply(f"Награда **{display_name}** ({degree} степень) {'повышена' if old else 'выдана'} участнику {member.mention}.")

@bot.command(name="выдатьнаграды", aliases=["выднпакет", "массоваянаграда"])
async def issue_multiple_awards(ctx, member: discord.Member, awards_spec: str, *, reason="Причина не указана"):
    """Выдать несколько наград участнику одной командой: номер:степень,номер:степень."""
    if not can_manage_awards(ctx.author):
        return await ctx.reply("Недостаточно полномочий для выдачи наград.")
    parsed = []
    try:
        for item in awards_spec.split(","):
            award_text, degree_text = item.strip().split(":", 1)
            award_id, degree = int(award_text), int(degree_text)
            award = AWARD_BY_ID.get(award_id)
            if not award:
                raise ValueError(f"Награда №{award_id} не найдена (допустимо 1–50).")
            _, name, emoji_spec, maximum = award
            if not 1 <= degree <= maximum:
                raise ValueError(f"Для награды №{award_id} допустимы степени от 1 до {maximum}.")
            if award_id == 35 and IMPERIAL_ROLE_ID not in [r.id for r in ctx.author.roles]:
                raise ValueError("Орден Алой Звезды может выдавать только Император.")
            if any(existing_id == award_id for existing_id, *_ in parsed):
                raise ValueError(f"Номер награды №{award_id} указан дважды.")
            display_name = SPECIAL_AWARD_NAMES[award_id][degree-1] if award_id in SPECIAL_AWARD_NAMES else name
            emoji = SPECIAL_AWARD_EMOJI[award_id][degree-1] if award_id in SPECIAL_AWARD_EMOJI else emoji_spec * degree
            parsed.append((award_id, degree, display_name, emoji))
    except (ValueError, TypeError) as exc:
        return await ctx.reply(f"Список наград не принят: {exc}\nФормат: `!выдатьнаграды @участник 1:2,4:1,7:3 причина`")
    if not parsed:
        return await ctx.reply("Укажи хотя бы одну награду в формате `номер:степень`.")

    actor_title = public_authority_title(ctx.author)
    award_columns = {row["name"] for row in db.execute("PRAGMA table_info(member_awards)").fetchall()}
    now = now_iso()
    issued_lines = []
    try:
        db.execute("SAVEPOINT issue_multiple_awards")
        for award_id, degree, display_name, emoji in parsed:
            old = db.execute("SELECT degree FROM member_awards WHERE guild_id=? AND user_id=? AND award_id=?",
                             (ctx.guild.id, member.id, award_id)).fetchone()
            if old and old["degree"] == degree:
                raise ValueError(f"У участника уже есть награда «{display_name}» этой степени.")
            action = "promoted" if old else "issued"
            values = {"guild_id": ctx.guild.id, "user_id": member.id, "award_id": award_id,
                      "award_name": display_name, "emoji": emoji, "degree": degree,
                      "updated_at": now, "awarded_at": now, "actor_id": ctx.author.id}
            columns = [key for key in values if key in award_columns]
            marks = ",".join("?" for _ in columns)
            updates = [key for key in ("award_name", "emoji", "degree", "updated_at", "actor_id") if key in columns]
            update_sql = ",".join(f"{key}=excluded.{key}" for key in updates)
            db.execute(f"INSERT INTO member_awards({','.join(columns)}) VALUES({marks}) ON CONFLICT(guild_id,user_id,award_id) DO UPDATE SET {update_sql}",
                       [values[key] for key in columns])
            db.execute("INSERT INTO award_history(guild_id,user_id,award_id,award_name,emoji,degree,actor_id,actor_title,reason,action,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (ctx.guild.id, member.id, award_id, display_name, emoji, degree, ctx.author.id, actor_title, reason, action, now))
            issued_lines.append(f"{emoji} **{display_name}** — {degree} степень")
        db.execute("RELEASE issue_multiple_awards")
        db.commit()
    except (sqlite3.Error, ValueError) as exc:
        try:
            db.execute("ROLLBACK TO issue_multiple_awards")
            db.execute("RELEASE issue_multiple_awards")
        except sqlite3.Error:
            pass
        return await ctx.reply(f"Выдача отменена, изменения не сохранены: {exc}")

    await send_log(ctx.guild, CHRONICLE_CHANNEL_ID,
                   f"🏅 **Пакет наград выдан участнику {member.mention}**\n" + "\n".join(issued_lines)
                   + f"\nВыдал: **{actor_title}**\nПричина: {reason}")
    await ctx.reply(f"Участнику {member.mention} выдано наград: **{len(parsed)}**.\n" + "\n".join(issued_lines))


@bot.command(name="снятьнаграду", aliases=["снн"])
async def revoke_award(ctx, member: discord.Member, award_id: int, *, reason="Причина не указана"):
    if not can_manage_awards(ctx.author): return await ctx.reply("Недостаточно полномочий.")
    row=db.execute("SELECT award_name,emoji,degree FROM member_awards WHERE guild_id=? AND user_id=? AND award_id=?",(ctx.guild.id,member.id,award_id)).fetchone()
    if not row: return await ctx.reply("У участника нет этой активной награды.")
    actor_title=public_authority_title(ctx.author)
    db.execute("DELETE FROM member_awards WHERE guild_id=? AND user_id=? AND award_id=?",(ctx.guild.id,member.id,award_id))
    db.execute("INSERT INTO award_history(guild_id,user_id,award_id,award_name,emoji,degree,actor_id,actor_title,reason,action,created_at) VALUES(?,?,?,?,?,?,?,?,?,'removed',?)",(ctx.guild.id,member.id,award_id,row['award_name'],row['emoji'],row['degree'],ctx.author.id,actor_title,reason,now_iso())); db.commit()
    await send_log(ctx.guild,CHRONICLE_CHANNEL_ID,f"Награда снята с {member.mention}: {row['emoji']} **{row['award_name']}** ({row['degree']} степень). Выдал: **{actor_title}**. Причина: {reason}")
    await ctx.reply(f"Награда **{row['award_name']}** снята. История сохранена.")

@bot.command(name="историянаград", aliases=["истн"])
async def award_history(ctx, member: discord.Member):
    rows=db.execute("SELECT award_name,emoji,degree,actor_title,reason,action,created_at FROM award_history WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 20",(ctx.guild.id,member.id)).fetchall()
    lines=[f"**{i+1}.** {r['created_at'][:10]} — {r['emoji']} {r['award_name']} · {r['degree']} ст. · {'снята' if r['action']=='removed' else 'выдана/повышена'} · {r['actor_title']} · {r['reason'] or '—'}" for i,r in enumerate(rows)]
    await ctx.reply(embed=imperium_embed(title=f"📜 История наград • {member.display_name}",description="\n".join(lines) if lines else "История пуста.",color=IMPERIUM_GOLD))

# ----------------------------- BOT DIAGNOSTICS -------------------------

DIAGNOSTIC_CHANNELS = (
    (WELCOME_CHANNEL_ID, "Приветствия", "text"),
    (FAREWELL_CHANNEL_ID, "Прощания", "text"),
    (APPLICATION_CHANNEL_ID, "Заявки", "text"),
    (COMPLAINTS_CHANNEL_ID, "Жалобы", "text"),
    (TICKETS_CATEGORY_ID, "Категория тикетов", "category"),
    (INTERVIEW_HISTORY_CHANNEL_ID, "История собеседований", "text"),
    (ACCEPTED_APPLICATIONS_CHANNEL_ID, "Принятые заявки", "text"),
    (REJECTED_APPLICATIONS_CHANNEL_ID, "Отклонённые заявки", "text"),
    (NEWCOMER_CATEGORY_ID, "Категория новичков", "category"),
    (LOG_ROLE_CHANGES_ID, "Журнал ролей", "text"),
    (LOG_DELETED_MESSAGES_ID, "Журнал удалений", "text"),
    (LOG_EDITED_MESSAGES_ID, "Журнал изменений", "text"),
    (LOG_MOD_ACTIONS_ID, "Журнал модерации", "text"),
    (LOG_WARNINGS_ID, "Журнал предупреждений", "text"),
    (LOG_VOICE_ID, "Журнал голосовых событий", "text"),
    (LOG_SERVER_CHANGES_ID, "Журнал сервера", "text"),
    (LOG_STAFF_ACTIONS_ID, "Журнал персонала", "text"),
    (NEWCOMER_TOP_CHANNEL_ID, "Топ новичков", "text"),
    (REP_TOP_CHANNEL_ID, "Топ репутации", "text"),
    (MY_REP_CHANNEL_ID, "Канал репутации", "text"),
    (THANKS_CHANNEL_ID, "Благодарности", "text"),
    (REP_HISTORY_CHANNEL_ID, "История репутации", "text"),
    (SCHEDULE_CHANNEL_ID, "Расписание", "text"),
    (TOURNAMENTS_CHANNEL_ID, "Турниры", "text"),
    (SUGGESTIONS_CHANNEL_ID, "Предложения", "text"),
    (POLLS_CHANNEL_ID, "Опросы", "text"),
    (CHRONICLE_CHANNEL_ID, "Летопись", "text"),
    (GALLERY_CHANNEL_IDS[0], "Галерея 1", "text"),
    (GALLERY_CHANNEL_IDS[1], "Галерея 2", "text"),
    (TEMP_VOICE_TRIGGER_ID, "Триггер временных комнат соклановцев", "voice"),
    (NEWCOMER_TEMP_VOICE_TRIGGER_ID, "Триггер временных комнат новичков", "voice"),
)

DIAGNOSTIC_ROLES = (
    (NEWCOMER_ROLE_ID, "Новичок", True),
    (MEMBER_ROLE_ID, "Участник", True),
    (INTERVIEW_CREATE_ROLE_ID, "Создание собеседований", False),
    (INTERVIEW_ADMIN_ROLE_ID, "Администратор собеседований", False),
    (INTERVIEW_REVIEWER_ROLE_ID, "Проверяющий", False),
)
DIAGNOSTIC_ROLES += tuple((role_id, f"Звание: {name}", False) for _, name, role_id in RANK_ROLES)

DIAGNOSTIC_REQUIRED_COMMANDS = (
    "помощь", "панельзаявок", "картинказаявок", "панельжалоб",
    "выдатьпред", "предупреждения", "снятьнаказание", "репповысить",
    "репснять", "летопись", "записи", "задача", "статистикаперсонала",
    "резервнаякопия", "выдатьзвание", "снятьзвание", "списокзваний",
    "историязваний", "сброситьисториюзваний", "массовыйсбросисториизваний", "панельнаград", "выдатьнаграду", "выдатьнаграды", "снятьнаграду", "историянаград",
    "назватькомнату", "лимиткомнаты", "проверкабота",
)

DIAGNOSTIC_REQUIRED_COLUMNS = {
    "bot_settings": {"key", "value"},
    "applications": {"id", "guild_id", "user_id", "channel_id", "status", "answers"},
    "complaints": {"id", "guild_id", "user_id", "channel_id", "status"},
    "warnings": {"id", "guild_id", "user_id", "moderator_id", "reason", "active"},
    "moderation_events": {"id", "guild_id", "user_id", "moderator_id", "action", "event_type", "reason"},
    "xp": {"guild_id", "user_id", "points", "level"},
    "reputation": {"guild_id", "user_id", "points"},
    "rep_history": {"id", "guild_id", "user_id", "actor_id", "delta", "reason"},
    "events": {"id", "guild_id", "title", "event_time", "status"},
    "event_participants": {"event_id", "guild_id", "user_id", "status"},
    "tournaments": {"id", "guild_id", "title", "status"},
    "suggestions": {"id", "guild_id", "user_id", "text", "status"},
    "polls": {"id", "guild_id", "question", "options", "status"},
    "chronicle": {"id", "guild_id", "author_id", "title", "body"},
    "gallery": {"id", "guild_id", "author_id", "description", "image_url"},
    "staff_tasks": {"id", "guild_id", "staff_id", "description"},
    "staff_interviews": {"id", "guild_id", "staff_id", "application_id"},
    "temp_rooms": {"guild_id", "owner_id", "channel_id", "control_message_id"},
    "member_stats": {"guild_id", "user_id", "joined_at", "message_count"},
    "rank_history": {"id", "guild_id", "user_id", "rank_name", "rank_level", "actor_title", "action"},
    "member_ranks": {"guild_id", "user_id", "rank_name", "rank_level", "role_id"},
    "award_history": {"id", "guild_id", "user_id", "award_id", "award_name", "degree", "actor_title", "action"},
    "member_awards": {"guild_id", "user_id", "award_id", "award_name", "emoji", "degree"},
}


@bot.command(name="проверкабота", aliases=["диагностикабота", "проверитьбота", "проверить", "провбот"])
@is_admin()
async def bot_diagnostics(ctx, section: str = "всё"):
    """Read-only health report. It never executes moderation or destructive commands."""
    if ctx.guild is None:
        return await ctx.reply("Диагностика доступна только на сервере.")

    section = section.casefold().strip()
    aliases = {"все": "всё", "бота": "всё", "db": "база", "channels": "каналы", "views": "панели", "tasks": "задачи", "commands": "команды"}
    section = aliases.get(section, section)
    allowed_sections = {"всё", "команды", "база", "каналы", "панели", "задачи"}
    if section not in allowed_sections:
        return await ctx.reply(
            "Разделы диагностики: `всё`, `команды`, `база`, `каналы`, `панели`, `задачи`.\n"
            "Пример: `!проверкабота каналы`"
        )

    results = []
    def add(status, category, message):
        results.append((status, category, str(message)[:1000]))

    # 1. Registered commands: verify registration and callback shape without running actions.
    if section in ("всё", "команды"):
        registered = list(bot.walk_commands())
        command_names = {command.name for command in registered}
        missing = [name for name in DIAGNOSTIC_REQUIRED_COMMANDS if name not in command_names]
        invalid_callbacks = [command.name for command in registered if not inspect.iscoroutinefunction(command.callback)]
        add("ok", "Команды", f"Зарегистрировано команд: **{len(registered)}**. Команды и обработчики обнаружены.")

        # Static wiring check: rank assignment must explicitly publish to the chronicle.
        rank_command = bot.get_command("выдатьзвание")
        try:
            rank_source = inspect.getsource(rank_command.callback) if rank_command else ""
            rank_publishes_to_chronicle = (
                "send_log" in rank_source
                and "CHRONICLE_CHANNEL_ID" in rank_source
                and "chronicle_sent" in rank_source
            )
            if rank_publishes_to_chronicle:
                add("ok", "Выдача званий → летопись", "Обработчик `!выдатьзвание` содержит отправку записи через `send_log` в `CHRONICLE_CHANNEL_ID` и проверяет результат отправки.")
            else:
                add("fail", "Выдача званий → летопись", "В обработчике `!выдатьзвание` не найдена полная связка публикации в летопись с проверкой результата отправки.")
        except (OSError, TypeError) as exc:
            add("warn", "Выдача званий → летопись", f"Не удалось проверить исходный код обработчика: `{type(exc).__name__}`.")

        if missing:
            add("fail", "Команды", "Не найдены обязательные команды: " + ", ".join(f"`!{name}`" for name in missing))
        else:
            add("ok", "Команды", "Все ключевые команды из контрольного списка зарегистрированы.")
        if invalid_callbacks:
            add("warn", "Команды", "Обработчики, которые не выглядят асинхронными: " + ", ".join(f"`!{name}`" for name in invalid_callbacks))
        required_aliases = {
            "профиль": ("проф",), "панельнаград": ("награды",),
            "выдатьнаграду": ("выдн",), "выдатьнаграды": ("выднпакет", "массоваянаграда"),
            "снятьнаграду": ("снн",), "историянаград": ("истн",),
            "проверкабота": ("диагностикабота", "проверитьбота", "проверить", "провбот"),
        }
        missing_aliases = []
        for command_name, expected in required_aliases.items():
            command = bot.get_command(command_name)
            if command is None:
                missing_aliases.append(f"!{command_name}")
            else:
                missing_aliases.extend(f"!{alias} (для !{command_name})" for alias in expected if bot.get_command(alias) is not command)
        add("fail" if missing_aliases else "ok", "Короткие команды",
            "Не зарегистрированы: " + ", ".join(missing_aliases) if missing_aliases else "Все контрольные алиасы зарегистрированы и ведут к нужным командам.")
        names_text = " · ".join(f"!{command.name}" for command in sorted(registered, key=lambda item: item.name))
        add("info", "Список команд", names_text or "Команды не зарегистрированы.")

    # 2. Database: read-only integrity and schema checks.
    if section in ("всё", "база"):
        try:
            db.execute("SELECT 1").fetchone()
            quick_check = db.execute("PRAGMA quick_check").fetchone()
            integrity = quick_check[0] if quick_check else "нет результата"
            if integrity == "ok":
                add("ok", "База данных", f"SQLite доступна; `PRAGMA quick_check`: **{integrity}**.")
            else:
                add("fail", "База данных", f"Проверка целостности SQLite вернула: `{integrity}`.")
            existing_tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            missing_tables = sorted(set(DIAGNOSTIC_REQUIRED_COLUMNS) - existing_tables)
            if missing_tables:
                add("fail", "Схема БД", "Отсутствуют таблицы: " + ", ".join(f"`{name}`" for name in missing_tables))
            else:
                add("ok", "Схема БД", f"Все {len(DIAGNOSTIC_REQUIRED_COLUMNS)} основных таблиц существуют.")
            schema_issues = []
            for table, required in DIAGNOSTIC_REQUIRED_COLUMNS.items():
                if table not in existing_tables:
                    continue
                columns = {row[1] for row in db.execute(f'PRAGMA table_info("{table}")').fetchall()}
                missing_columns = sorted(required - columns)
                if missing_columns:
                    schema_issues.append(f"{table}: {', '.join(missing_columns)}")
            if schema_issues:
                add("fail", "Схема БД", "Не хватает столбцов: " + "; ".join(schema_issues))
            else:
                add("ok", "Схема БД", "Обязательные столбцы основных таблиц на месте.")

            # Check compatibility with legacy NOT NULL columns that are not
            # part of the current canonical schema (notably member_awards.actor_id).
            try:
                award_info = db.execute("PRAGMA table_info(member_awards)").fetchall()
                required_without_default = [r["name"] for r in award_info
                    if r["notnull"] and r["dflt_value"] is None and r["name"] not in
                    {"guild_id", "user_id", "award_id", "award_name", "emoji", "degree", "updated_at", "actor_id"}]
                if required_without_default:
                    add("fail", "Совместимость наград", "Есть обязательные неизвестные столбцы без DEFAULT: " + ", ".join(required_without_default))
                else:
                    add("ok", "Совместимость наград", "Схема member_awards совместима с выдачей наград, включая legacy actor_id.")
                db.execute("SELECT rank_name,rank_level,role_id FROM member_ranks WHERE guild_id=? AND user_id=? LIMIT 1", (ctx.guild.id, ctx.author.id)).fetchone()
                db.execute("SELECT emoji,award_name,degree FROM member_awards WHERE guild_id=? AND user_id=? ORDER BY award_id LIMIT 1", (ctx.guild.id, ctx.author.id)).fetchone()
                db.execute("SELECT id FROM warnings WHERE guild_id=? AND user_id=? AND active=1 ORDER BY id DESC LIMIT 1", (ctx.guild.id, ctx.author.id)).fetchone()
                add("ok", "Запросы профиля и наказаний", "SQL-запросы звания, наград и последнего активного предупреждения выполняются.")
            except sqlite3.Error as exc:
                add("fail", "Запросы профиля и наказаний", f"Ошибка SQL: `{type(exc).__name__}: {exc}`")
            try:
                db.execute("SAVEPOINT diagnostic_award_insert")
                award_info = db.execute("PRAGMA table_info(member_awards)").fetchall()
                test_values = {"guild_id": -1, "user_id": -1, "award_id": -1, "award_name": "Диагностическая запись",
                               "emoji": "🏅", "degree": 1, "updated_at": now_iso(), "awarded_at": now_iso(), "actor_id": -1}
                cols = [r["name"] for r in award_info if r["name"] in test_values]
                required = [r["name"] for r in award_info if r["notnull"] and r["dflt_value"] is None and r["name"] not in cols and r["pk"] == 0]
                if required:
                    raise sqlite3.OperationalError("не заполнены обязательные поля: " + ", ".join(required))
                marks = ",".join("?" for _ in cols)
                db.execute(f"INSERT OR REPLACE INTO member_awards({','.join(cols)}) VALUES({marks})", [test_values[c] for c in cols])
                db.execute("ROLLBACK TO diagnostic_award_insert")
                db.execute("RELEASE diagnostic_award_insert")
                add("ok", "Тест выдачи награды", "Пробная запись прошла и была полностью отменена; реальные данные не изменены.")
            except sqlite3.Error as exc:
                try:
                    db.execute("ROLLBACK TO diagnostic_award_insert")
                    db.execute("RELEASE diagnostic_award_insert")
                except sqlite3.Error:
                    pass
                add("fail", "Тест выдачи награды", f"Схема отклоняет запись награды: `{type(exc).__name__}: {exc}`")
            db_file = Path(DB_PATH).resolve()
            if db_file.exists():
                add("ok", "Файл БД", f"Файл найден: `{db_file.name}` · размер **{db_file.stat().st_size:,} байт**.")
            else:
                add("warn", "Файл БД", f"Файл `{db_file.name}` по текущему рабочему пути не найден. Проверьте, откуда запускается бот.")
        except sqlite3.Error as exc:
            add("fail", "База данных", f"Ошибка SQLite: `{type(exc).__name__}: {exc}`")

    if section in ("всё", "база", "команды"):
        add("ok" if len(RANK_ROLES) == 38 else "fail", "Каталог званий", f"Ролевых званий настроено: {len(RANK_ROLES)}/38.")
        add("ok" if len(AWARDS) == 50 else "fail", "Каталог наград", f"Наград настроено: {len(AWARDS)}/50.")
        add("ok", "Журнал действий персонала", f"Используется новый ID `{LOG_STAFF_ACTIONS_ID}`.")

    # 3. Channels, categories, roles and the bot's effective permissions.
    if section in ("всё", "каналы"):
        guild = ctx.guild
        me = guild.me or guild.get_member(bot.user.id)
        if me is None:
            add("fail", "Права", "Не удалось получить объект участника бота на этом сервере.")
        else:
            missing_permissions = []
            if not me.guild_permissions.manage_channels:
                missing_permissions.append("Управление каналами (создание/удаление тикетов и временных комнат)")
            if not me.guild_permissions.manage_roles:
                missing_permissions.append("Управление ролями (выдача/снятие ролей новичка и участника)")
            if missing_permissions:
                add("warn", "Права бота", "На уровне сервера не хватает: " + "; ".join(missing_permissions))
            else:
                add("ok", "Права бота", "Есть базовые серверные права на управление каналами и ролями.")

        welcome_banner_path = Path(__file__).resolve().parent / WELCOME_BANNER_FILENAME
        if welcome_banner_path.is_file():
            add("ok", "Баннер приветствия", f"Локальное изображение найдено: `{WELCOME_BANNER_FILENAME}`.")
        else:
            add("fail", "Баннер приветствия", f"Не найден `{WELCOME_BANNER_FILENAME}` рядом с файлом бота.")

        # Explicitly call out the destination used by rank and award announcements.
        chronicle_channel = guild.get_channel(CHRONICLE_CHANNEL_ID)
        if chronicle_channel is None:
            try:
                chronicle_channel = await guild.fetch_channel(CHRONICLE_CHANNEL_ID)
            except discord.NotFound:
                add("fail", "Канал публикации званий и наград", f"Летопись не найдена (`{CHRONICLE_CHANNEL_ID}`).")
            except discord.Forbidden:
                add("warn", "Канал публикации званий и наград", f"Нет доступа проверить летопись (`{CHRONICLE_CHANNEL_ID}`).")
            except discord.HTTPException as exc:
                add("warn", "Канал публикации званий и наград", f"Не удалось проверить летопись: `{type(exc).__name__}`.")
        if chronicle_channel is not None:
            if not isinstance(chronicle_channel, (discord.TextChannel, discord.Thread)):
                add("fail", "Канал публикации званий и наград", "Указанный ID летописи ведёт не в текстовый канал.")
            elif me is not None:
                chronicle_perms = chronicle_channel.permissions_for(me)
                chronicle_missing = [name for name in ("view_channel", "send_messages", "embed_links") if not getattr(chronicle_perms, name, False)]
                if chronicle_missing:
                    add("fail", "Канал публикации званий и наград", "В летописи не хватает прав: " + ", ".join(f"`{name}`" for name in chronicle_missing) + ".")
                else:
                    add("ok", "Канал публикации званий и наград", f"Летопись доступна для публикации званий и наград (`{CHRONICLE_CHANNEL_ID}`).")

        for channel_id, label, expected_type in DIAGNOSTIC_CHANNELS:
            channel = guild.get_channel(channel_id)
            if channel is None:
                try:
                    channel = await guild.fetch_channel(channel_id)
                except discord.NotFound:
                    add("fail", "Каналы", f"{label}: канал/категория не найдены (`{channel_id}`).")
                    continue
                except discord.Forbidden:
                    add("warn", "Каналы", f"{label}: Discord запретил проверить ID `{channel_id}`.")
                    continue
                except discord.HTTPException as exc:
                    add("warn", "Каналы", f"{label}: не удалось проверить ID `{channel_id}` ({type(exc).__name__}).")
                    continue
            type_ok = (
                (expected_type == "text" and isinstance(channel, (discord.TextChannel, discord.ForumChannel))) or
                (expected_type == "voice" and isinstance(channel, discord.VoiceChannel)) or
                (expected_type == "category" and isinstance(channel, discord.CategoryChannel))
            )
            if not type_ok:
                add("fail", "Каналы", f"{label}: найден объект неправильного типа (`{type(channel).__name__}`), ID `{channel_id}`.")
                continue
            if me is not None and expected_type in ("text", "category"):
                perms = channel.permissions_for(me)
                needed = [name for name in ("view_channel", "send_messages", "embed_links") if not getattr(perms, name, False)] if expected_type == "text" else []
                if needed:
                    add("fail", "Права каналов", f"{label}: не хватает прав **{', '.join(needed)}**.")
                elif expected_type == "text":
                    add("ok", "Каналы", f"{label}: найден, доступен для отправки сообщений и Embed.")
                else:
                    add("ok", "Каналы", f"{label}: категория найдена.")
            elif expected_type == "voice":
                perms = channel.permissions_for(me) if me is not None else None
                if perms is not None and (not perms.view_channel or not perms.connect):
                    add("fail", "Права каналов", f"{label}: не хватает `view_channel` и/или `connect`.")
                else:
                    add("ok", "Каналы", f"{label}: голосовой триггер найден.")

        for role_id, label, assignable in DIAGNOSTIC_ROLES:
            role = guild.get_role(role_id)
            if role is None:
                add("fail", "Роли", f"{label}: роль не найдена (`{role_id}`).")
            elif assignable and me is not None and me.top_role <= role:
                add("warn", "Роли", f"{label}: роль найдена, но находится выше или на одном уровне с высшей ролью бота; бот не сможет ею управлять.")
            else:
                add("ok", "Роли", f"{label}: роль найдена.")

    # 4. Persistent views and panels. Panel messages themselves are not stored by this code.
    if section in ("всё", "панели"):
        guild = ctx.guild
        me = guild.me or guild.get_member(bot.user.id)
        persistent_views = list(getattr(bot, "persistent_views", ()))
        view_names = {type(view).__name__ for view in persistent_views}
        for view_name in ("ApplyView", "TicketInterviewView", "ComplaintSubmitView"):
            if view_name in view_names:
                add("ok", "Интерактивные панели", f"Постоянная View `{view_name}` зарегистрирована.")
            elif bot.is_ready():
                add("fail", "Интерактивные панели", f"Постоянная View `{view_name}` не найдена среди зарегистрированных.")
            else:
                add("warn", "Интерактивные панели", f"`{view_name}` пока нельзя подтвердить: бот ещё не готов.")
        room_view_registered = any(type(view).__name__ == "TempRoomControlView" for view in getattr(bot, "persistent_views", ()))
        if room_view_registered:
            add("ok", "Меню временных комнат", "Постоянная View `TempRoomControlView` зарегистрирована: кнопки сохраняют работоспособность после перезапуска.")
        elif bot.is_ready():
            add("fail", "Меню временных комнат", "`TempRoomControlView` не зарегистрирована; кнопки меню не будут восстанавливаться после перезапуска.")
        else:
            add("warn", "Меню временных комнат", "Бот ещё не готов; регистрацию постоянной панели пока нельзя подтвердить.")
        room_view = globals().get("TempRoomControlView")
        if room_view is not None:
            custom_ids = {item.custom_id for item in room_view().children if getattr(item, "custom_id", None)}
            expected_ids = {"imperium:temp_room:raise", "imperium:temp_room:limit", "imperium:temp_room:rename", "imperium:temp_room:kick"}
            if expected_ids.issubset(custom_ids):
                add("ok", "Кнопки временных комнат", "Все 4 кнопки управления объявлены с постоянными custom_id.")
            else:
                add("fail", "Кнопки временных комнат", "Не найдены кнопки: " + ", ".join(sorted(expected_ids - custom_ids)))
        for trigger_id, trigger_label in (
            (TEMP_VOICE_TRIGGER_ID, "соклановцев"),
            (NEWCOMER_TEMP_VOICE_TRIGGER_ID, "новичков"),
        ):
            trigger = guild.get_channel(trigger_id)
            if trigger is None:
                try:
                    trigger = await guild.fetch_channel(trigger_id)
                except discord.NotFound:
                    add("fail", "Триггеры временных комнат", f"Триггер зоны {trigger_label} не найден (`{trigger_id}`).")
                    continue
                except discord.Forbidden:
                    add("warn", "Триггеры временных комнат", f"Нет доступа проверить триггер зоны {trigger_label} (`{trigger_id}`).")
                    continue
                except discord.HTTPException as exc:
                    add("warn", "Триггеры временных комнат", f"Не удалось проверить триггер зоны {trigger_label} (`{trigger_id}`): {type(exc).__name__}.")
                    continue
            if not isinstance(trigger, discord.VoiceChannel):
                add("fail", "Триггеры временных комнат", f"Объект зоны {trigger_label} (`{trigger_id}`) не является голосовым каналом.")
                continue
            if me is None:
                add("fail", "Триггеры временных комнат", f"Не удалось получить права бота для зоны {trigger_label}.")
                continue
            perms = trigger.permissions_for(me)
            trigger_missing = [name for name in ("view_channel", "connect") if not getattr(perms, name, False)]
            if trigger_missing:
                add("fail", "Права временных комнат", f"На триггере зоны {trigger_label} не хватает: " + ", ".join(f"`{name}`" for name in trigger_missing) + ".")
            category = trigger.category
            if category is None:
                add("fail", "Категории временных комнат", f"У триггера зоны {trigger_label} не задана категория, в которой создавать комнату.")
            else:
                category_perms = category.permissions_for(me)
                category_missing = [name for name in ("view_channel", "manage_channels") if not getattr(category_perms, name, False)]
                if category_missing:
                    add("fail", "Права временных комнат", f"В категории зоны {trigger_label} не хватает: " + ", ".join(f"`{name}`" for name in category_missing) + ".")
                else:
                    add("ok", "Категории временных комнат", f"Категория зоны {trigger_label} найдена; бот может создавать в ней каналы.")
            if not me.guild_permissions.move_members:
                add("fail", "Права временных комнат", f"У бота нет серверного права `move_members`, необходимого для переноса пользователя из триггера зоны {trigger_label}.")
            if not me.guild_permissions.manage_channels:
                add("fail", "Права временных комнат", "У бота нет серверного права `manage_channels`.")
            if not me.guild_permissions.move_members and not me.guild_permissions.manage_channels:
                pass
            if not trigger_missing and category is not None and not category_missing:
                add("ok", "Триггеры временных комнат", f"Триггер зоны {trigger_label} настроен для создания временных комнат.")
        if me is not None and not me.guild_permissions.move_members:
            add("fail", "Отключение участников", "Боту не выдано серверное право `move_members`; кнопка «Выгнать участника» не сможет отключать людей.")
        elif me is not None:
            add("ok", "Отключение участников", "У бота есть серверное право `move_members`; дополнительно проверяется иерархия ролей.")
        active_room_rows = db.execute(
            "SELECT channel_id,control_message_id FROM temp_rooms WHERE guild_id=?", (guild.id,)
        ).fetchall()
        checked_panels = 0
        missing_panels = []
        for room_row in active_room_rows:
            room = guild.get_channel(room_row["channel_id"])
            if not isinstance(room, discord.VoiceChannel):
                continue
            if not room_row["control_message_id"]:
                missing_panels.append(str(room.id))
                continue
            try:
                await room.fetch_message(room_row["control_message_id"])
                checked_panels += 1
            except discord.NotFound:
                missing_panels.append(str(room.id))
            except (discord.Forbidden, discord.HTTPException):
                add("warn", "Панели активных комнат", f"Не удалось проверить панель комнаты `{room.id}` из-за ограничений Discord.")
        if missing_panels:
            add("fail", "Панели активных комнат", "Не найдена сохранённая панель в комнатах: " + ", ".join(f"`{room_id}`" for room_id in missing_panels) + ". Перезапуск или повторное создание панели устранит это, если у бота есть нужные права.")
        else:
            add("ok", "Панели активных комнат", f"Проверено панелей активных временных комнат: **{checked_panels}**.")
        try:
            pending_apps = db.execute("SELECT COUNT(*) FROM applications WHERE guild_id=? AND status='pending'", (ctx.guild.id,)).fetchone()[0]
            active_complaints = db.execute("SELECT COUNT(*) FROM complaints WHERE guild_id=? AND status IN ('pending','in_progress')", (ctx.guild.id,)).fetchone()[0]
            open_events = db.execute("SELECT COUNT(*) FROM events WHERE guild_id=? AND status='open'", (ctx.guild.id,)).fetchone()[0]
            add("info", "Восстановление кнопок", f"Открытых заявок: **{pending_apps}** · активных жалоб: **{active_complaints}** · открытых событий: **{open_events}**. Для этих записей бот восстанавливает динамические View при запуске.")
        except sqlite3.Error as exc:
            add("fail", "Восстановление кнопок", f"Не удалось проверить записи для восстановления: `{exc}`")
        add("warn", "Публикация панелей", "Факт наличия уже отправленных сообщений-панелей нельзя надёжно подтвердить: их message_id не сохраняются в настройках. Проверьте в Discord, что панели заявок и жалоб действительно опубликованы.")

    # 5. Background loops and the XP worker.
    if section in ("всё", "задачи"):
        loop_checks = (
            ("refresh_xp_leaderboards", "Обновление рейтингов XP"),
            ("automatic_backup", "Автоматические резервные копии"),
            ("monthly_log_cleanup", "Очистка старых журналов"),
            ("anniversary_check", "Годовщины участников"),
            ("event_reminder_check", "Напоминания о событиях"),
            ("prune_anti_spam_state", "Очистка состояния антиспама"),
        )
        for attr, label in loop_checks:
            loop = globals().get(attr)
            if loop is None:
                add("fail", "Фоновые задачи", f"{label}: объект задачи не найден.")
            elif loop.is_running():
                add("ok", "Фоновые задачи", f"{label}: запущена.")
            else:
                add("fail", "Фоновые задачи", f"{label}: НЕ запущена.")
        worker = xp_worker_task
        if worker is not None and not worker.done():
            add("ok", "Фоновые задачи", "Обработчик очереди XP запущен.")
        else:
            add("fail", "Фоновые задачи", "Обработчик очереди XP не запущен или завершился.")

    failures = sum(1 for status, _, _ in results if status == "fail")
    warnings = sum(1 for status, _, _ in results if status == "warn")
    passed = sum(1 for status, _, _ in results if status == "ok")
    status_color = discord.Color.red() if failures else (discord.Color.orange() if warnings else discord.Color.green())
    status_label = "Обнаружены ошибки" if failures else ("Есть предупреждения" if warnings else "Критических проблем не найдено")
    summary = imperium_embed(
        title="⚙️ Диагностика Империум Майнкрафтус",
        description=(
            f"**Раздел:** `{section}`\n**Итог:** {status_label}\n\n"
            f"🟢 Успешно: **{passed}**\n🔴 Ошибки: **{failures}**\n🟠 Предупреждения: **{warnings}**\n\n"
            "Проверка безопасная: команды наказаний, удаления и изменения данных не запускаются."
        ),
        color=status_color,
    )
    summary.set_footer(text=f"Запросил: {ctx.author.display_name} • Диагностика не заменяет ручной тест кнопок")
    await ctx.reply(embed=summary)

    # Keep embeds below Discord's field and character limits.
    for start in range(0, len(results), 20):
        chunk = results[start:start + 20]
        page = imperium_embed(title=f"📋 Подробности проверки • {start // 20 + 1}", color=IMPERIUM_GOLD)
        for status, category, message in chunk:
            icon = {"ok": "🟢", "fail": "🔴", "warn": "🟠", "info": "ℹ️"}.get(status, "•")
            value = message[:1024] if message else "—"
            page.add_field(name=f"{icon} {category}"[:256], value=value, inline=False)
        await ctx.send(embed=page)


# ----------------------------- HELP / ERRORS --------------------------

HELP_CATEGORIES = {
    "participants": ("👤 Участникам", "`!уровень [@участник]` — посмотреть уровень и XP.\n`!топновичков` — таблица лидеров по XP.\n`!квесты` — ежедневные задания на опыт.\n`!опыт` — справка по системе опыта.\n`!реп @участник` — выдать репутацию (если доступно по лимиту).\n`!репутация [@участник]` — посмотреть репутацию (только в канале репутации).\n`!топрепутации` — обновить топ репутации.\n`!предложение текст` — отправить идею серверу.\n`!вгалерею описание` + изображение — опубликовать работу.\n`!моиработы [@участник]` — показать работы из галереи.\n`!записи` — список записей летописи."),
    "moderation": ("🛡️ Команда и модерация", "`!панельзаявок` — разместить панель набора.\n`!панельжалоб` — разместить панель подачи жалоб.\n`!картинказаявок URL` — сменить изображение панели.\n`!очистка 1–100` — удалить указанное число сообщений.\n`!очиститьлоги` — удалить записи бота старше 30 дней из каналов журналов.\n`!выдатьпред @участник причина` — выдать предупреждение.\n`!предупреждения @участник` — список активных предупреждений.\n`!снятьпред @участник` — снять последнее активное предупреждение участника (также `!снятьнаказание @участник`).\n`!модерация` — краткая справка по модерации.\n`!проверитьбота [раздел]` (также `!проверить бота` и `!провбот`) — диагностика команд, алиасов, БД, каналов, ролей, панелей временных комнат и фоновых задач.\n`!решениепредложения ID принято/отклонено` — обработать идею.\n`!репповысить @участник количество причина` — повысить репутацию.\n`!репснять @участник количество причина` — снять репутацию.\n`!обнулитьработы @участник` — очистить записи работ.\n`!номерработы СТАРЫЙ НОВЫЙ` — сменить номер работы."),
    "events": ("📅 События и турниры", "`!создатьсобытие ДД.ММ.ГГГГ ЧЧ:ММ название` — добавить событие в расписание.\n`!закрытьсобытие ID` — закрыть событие.\n`!создатьтурнир НОМЕР название` — создать турнир с выбранным номером.\n`!закрытьтурнир ID` — закрыть турнир.\n`!победитель НОМЕР @участник` — объявить победителя.\n`!расписание ДД.ММ.ГГГГ текст` — опубликовать расписание на дату.\n`!создатьопрос вопрос | вариант 1 | вариант 2` — создать опрос (2–5 вариантов).\n`!летопись Заголовок` + новая строка + текст — добавить запись."),
    "voice": ("🔊 Временные комнаты", "В чате каждой временной голосовой комнаты автоматически появляется меню с кнопками: поднять комнату, установить лимит, изменить название и выгнать участника. Первые три действия доступны владельцу комнаты. Выгнать можно участника, чья высшая роль равна вашей или ниже; более высокую роль выгнать нельзя.\n`!назватькомнату название` и `!лимиткомнаты 1–99` — также доступны как текстовые команды владельцу комнаты."),
    "profile": ("🪪 Профили и достижения", "`!профиль [@участник]` (коротко `!проф`) — карточка участника с XP, репутацией, активностью, званием и наградами.\n`!достижения [@участник]` — список открытых достижений.\n`!панельнаград` (коротко `!награды`) — каталог наград.\n`!выдатьнаграду @участник НОМЕР СТЕПЕНЬ причина` (коротко `!выдн`) — выдать одну награду.\n`!выдатьнаграды @участник 1:2,4:1 причина` (также `!выднпакет`) — выдать несколько наград за раз.\n`!снятьнаграду @участник НОМЕР причина` (коротко `!снн`) — снять награду.\n`!историянаград @участник` (коротко `!истн`) — история наград.\n`!списокзваний` — иерархия званий с номерами.\n`!выдатьзвание @участник НОМЕР/НАЗВАНИЕ причина` — выдать звание по номеру из списка или по названию.\n`!снятьзвание @участник причина` — снять звание.\n`!историязваний @участник` — история званий.\n`!сброситьисториюзваний @участник` — очистить только историю участника.\n`!массовыйсбросисториизваний` — массовая очистка истории, только Император."),
    "staff": ("🛡️ Работа персонала", "`!панельадминистрации` — интерактивная панель.\n`!задача описание` — записать выполненную задачу.\n`!статистикаперсонала [@сотрудник]` — статистика работы персонала.\n`!списоксобытия ID` — список записавшихся.\n`!отметитьпосещение ID @участник` — отметить присутствие.\n`!резервнаякопия` — создать копию базы."),
}

class HelpCategorySelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=title, value=key, description="Показать команды этой категории")
                   for key, (title, _) in HELP_CATEGORIES.items()]
        super().__init__(placeholder="Выберите категорию команд…", options=options, custom_id="imperium:help_category")

    async def callback(self, interaction: discord.Interaction):
        title, commands_text = HELP_CATEGORIES[self.values[0]]
        embed = imperium_embed(title=f"⚔️ Империум Майнкрафтус • {title}", description=commands_text, color=IMPERIUM_GOLD)
        embed.set_footer(text="Используйте ! перед командой • Выберите другую категорию в меню ниже")
        await interaction.response.edit_message(embed=embed, view=self.view)

class HelpCategoryView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)
        self.add_item(HelpCategorySelect())

@bot.command(name="помощь", aliases=["команды"])
async def help_command(ctx):
    title, commands_text = HELP_CATEGORIES["participants"]
    embed = imperium_embed(title=f"⚔️ Империум Майнкрафтус • {title}", description=commands_text, color=IMPERIUM_GOLD)
    embed.set_footer(text="Выберите категорию в меню ниже • Используйте ! перед командой")
    await ctx.reply(embed=embed, view=HelpCategoryView())

@tasks.loop(minutes=10)
async def prune_anti_spam_state():
    """Keep per-user anti-spam dictionaries from growing forever."""
    now = datetime.now(timezone.utc)
    for key, (_content, stamp) in list(recent_messages.items()):
        if (now - stamp).total_seconds() > 120:
            recent_messages.pop(key, None)
    for key, stamps in list(message_bursts.items()):
        fresh = [stamp for stamp in stamps if (now - stamp).total_seconds() <= 10]
        if fresh:
            message_bursts[key] = fresh
        else:
            message_bursts.pop(key, None)
            spam_strikes.pop(key, None)


@bot.event
async def on_ready():
    global startup_reconciled, xp_worker_task
    init_db()

    if xp_worker_task is None or xp_worker_task.done():
        xp_worker_task = asyncio.create_task(xp_queue_worker(), name="imperium-xp-worker")

    if not refresh_xp_leaderboards.is_running():
        refresh_xp_leaderboards.start()
    if not prune_anti_spam_state.is_running():
        prune_anti_spam_state.start()
    if not automatic_backup.is_running():
        automatic_backup.start()
    if not monthly_log_cleanup.is_running():
        monthly_log_cleanup.start()
    if not anniversary_check.is_running():
        anniversary_check.start()
    if not event_reminder_check.is_running():
        event_reminder_check.start()

    if startup_reconciled:
        print(f"Бот переподключён: {bot.user} (ID: {bot.user.id})")
        return

    bot.add_view(ApplyView())
    bot.add_view(TicketInterviewView())
    bot.add_view(ComplaintSubmitView())
    bot.add_view(TempRoomControlView())
    # Restore or publish exactly one control panel for every currently active temporary room.
    for room_row in db.execute("SELECT guild_id,channel_id,control_message_id FROM temp_rooms").fetchall():
        guild = bot.get_guild(room_row["guild_id"])
        room = guild.get_channel(room_row["channel_id"]) if guild else None
        if not isinstance(room, discord.VoiceChannel):
            continue
        panel_exists = False
        if room_row["control_message_id"]:
            try:
                await room.fetch_message(room_row["control_message_id"])
                panel_exists = True
            except discord.NotFound:
                panel_exists = False
            except (discord.Forbidden, discord.HTTPException):
                print(f"Не удалось проверить панель временной комнаты {room.id}; повторная публикация пропущена.")
                panel_exists = True
        if not panel_exists:
            try:
                await post_temp_room_panel(room)
            except (discord.Forbidden, discord.HTTPException) as exc:
                print(f"Не удалось опубликовать панель временной комнаты {room.id}: {exc!r}")
    # Restore persistent buttons only once per process startup.
    for event in db.execute("SELECT id FROM events WHERE status='open'").fetchall():
        bot.add_view(EventSignupView(event["id"]))
    for row in db.execute("SELECT id FROM applications WHERE status='pending'").fetchall():
        bot.add_view(ApplicationReviewView(row["id"]))
    for row in db.execute("SELECT id FROM complaints WHERE status IN ('pending','in_progress')").fetchall():
        bot.add_view(ComplaintReviewView(row["id"]))

    for guild in bot.guilds:
        # One bulk insert replaces repeated per-member INSERT/commit calls.
        member_rows = [
            (guild.id, member.id, (member.joined_at or datetime.now(timezone.utc)).isoformat())
            for member in guild.members if not member.bot
        ]
        if member_rows:
            db.executemany(
                "INSERT OR IGNORE INTO member_stats(guild_id,user_id,joined_at,message_count) VALUES(?,?,?,0)",
                member_rows
            )
            db.commit()

        await publish_xp_top(guild)
        await publish_rep_top(guild)

        for room in db.execute("SELECT channel_id FROM temp_rooms WHERE guild_id=?", (guild.id,)).fetchall():
            channel = guild.get_channel(room["channel_id"])
            if channel is None or (isinstance(channel, discord.VoiceChannel) and not channel.members):
                db.execute("DELETE FROM temp_rooms WHERE guild_id=? AND channel_id=?", (guild.id, room["channel_id"]))
                if channel is not None:
                    try:
                        await channel.delete(reason="Очистка пустой временной комнаты после перезапуска")
                    except discord.HTTPException:
                        pass
        db.commit()

    startup_reconciled = True
    print(f"Бот запущен: {bot.user} (ID: {bot.user.id})")
    print("База данных imperium.db подключена; существующие данные сохранены.")


def main():
    init_db()
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        token = getpass.getpass("Введите токен Discord-бота (ввод скрыт): ").strip()
    if not token:
        raise SystemExit("Токен не указан.")
    bot.run(token)


if __name__ == "__main__":
    main()
