import asyncio
import json
import logging
import os
import random
import string
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

import sqlite3

class _CursorShim:
    def __init__(self, cur):
        self._cur = cur
    @property
    def lastrowid(self):
        return self._cur.lastrowid
    async def fetchone(self):
        return self._cur.fetchone()
    async def fetchall(self):
        return self._cur.fetchall()

class _ConnShim:
    def __init__(self, path):
        self._path = path
        self._conn = None
    async def __aenter__(self):
        self._conn = sqlite3.connect(self._path, check_same_thread=False)
        return self
    async def __aexit__(self, exc_type, exc, tb):
        if self._conn:
            self._conn.close()
    @property
    def row_factory(self):
        return self._conn.row_factory
    @row_factory.setter
    def row_factory(self, val):
        self._conn.row_factory = val
    async def execute(self, sql, params=()):
        return _CursorShim(self._conn.execute(sql, params))
    async def executescript(self, sql):
        return _CursorShim(self._conn.executescript(sql))
    async def commit(self):
        self._conn.commit()

class _AioSqliteFallback:
    Row = sqlite3.Row
    @staticmethod
    def connect(path):
        return _ConnShim(path)

aiosqlite = _AioSqliteFallback()
from aiohttp import WSMsgType, web
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

# =============================================================================
# CONFIG
# =============================================================================
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("pauk_archa")

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://your-app.onrender.com").rstrip("/")
_raw_admins = os.getenv("ADMIN_IDS") or os.getenv("ADMIN_ID") or "123456789"
ADMIN_IDS: Set[int] = {
    int(x.strip())
    for x in _raw_admins.replace(" ", ",").split(",")
    if x.strip().isdigit()
}
PORT = int(os.getenv("PORT", "8080"))
DB_PATH = os.getenv("DB_PATH", "pauk_archa.db")
BASE_DIR = Path(__file__).resolve().parent
TZ_UZ = timezone(timedelta(hours=5))

DAILY_REWARDS = [50, 100, 150, 250, 400, 600, 1000]
BOT_USERNAME = ""

# =============================================================================
# DATABASE (SQLite via aiosqlite)
# =============================================================================
async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT '',
                full_name TEXT DEFAULT 'Foydalanuvchi',
                coins INTEGER DEFAULT 150,
                xp INTEGER DEFAULT 0,
                games_played INTEGER DEFAULT 0,
                daily_streak INTEGER DEFAULT 0,
                last_daily TEXT DEFAULT '',
                referred_by INTEGER DEFAULT 0,
                referrals_count INTEGER DEFAULT 0,
                tree_theme TEXT DEFAULT 'pauk_neon',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS ornaments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                item_type TEXT NOT NULL,
                color TEXT NOT NULL,
                x REAL NOT NULL,
                y REAL NOT NULL,
                z REAL NOT NULL,
                label TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                game_id TEXT NOT NULL,
                section INTEGER DEFAULT 2,
                best_score INTEGER DEFAULT 0,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, game_id)
            );

            CREATE TABLE IF NOT EXISTS secret_letters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                to_user_id INTEGER NOT NULL,
                from_user_id INTEGER DEFAULT 0,
                from_name TEXT DEFAULT 'Sirli do''st',
                message TEXT NOT NULL,
                is_read INTEGER DEFAULT 0,
                revealed INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                author_name TEXT NOT NULL,
                category TEXT NOT NULL,
                text TEXT NOT NULL,
                votes INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS suggestion_votes (
                suggestion_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                PRIMARY KEY (suggestion_id, user_id)
            );

            CREATE TABLE IF NOT EXISTS quiz_trees (
                user_id INTEGER PRIMARY KEY,
                owner_name TEXT NOT NULL,
                answers_json TEXT NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                guest_id INTEGER NOT NULL,
                guest_name TEXT NOT NULL,
                score INTEGER NOT NULL,
                ornament_color TEXT DEFAULT '#ffd166',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(owner_id, guest_id)
            );

            CREATE TABLE IF NOT EXISTS promocodes (
                code TEXT PRIMARY KEY,
                reward INTEGER NOT NULL,
                max_uses INTEGER DEFAULT 100,
                used_count INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS promo_uses (
                code TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                PRIMARY KEY (code, user_id)
            );

            CREATE TABLE IF NOT EXISTS user_extras (
                user_id INTEGER PRIMARY KEY,
                owned_skins TEXT DEFAULT '["classic"]',
                active_skin TEXT DEFAULT 'classic',
                last_wheel_date TEXT DEFAULT '',
                wheel_spins_today INTEGER DEFAULT 0,
                quests_claimed TEXT DEFAULT '{}'
            );
            """
        )
        await db.executescript(
            """
            CREATE TABLE IF NOT EXISTS clans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                tag TEXT DEFAULT '🕷',
                owner_id INTEGER NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS clan_members (
                user_id INTEGER PRIMARY KEY,
                clan_id INTEGER NOT NULL,
                joined_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS user_gifts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                to_user_id INTEGER NOT NULL,
                from_name TEXT NOT NULL,
                gift_icon TEXT NOT NULL,
                gift_name TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                author_name TEXT NOT NULL,
                is_pro INTEGER DEFAULT 0,
                text TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS pro_subs (
                user_id INTEGER PRIMARY KEY,
                expires_at TEXT NOT NULL,
                last_pro_claim TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS score_bank (
                user_id INTEGER PRIMARY KEY,
                pending_points INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS banned_users (
                user_id INTEGER PRIMARY KEY,
                reason TEXT DEFAULT 'Admin tomonidan bloklangan',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS extra_admins (
                user_id INTEGER PRIMARY KEY,
                added_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        await db.execute(
            "INSERT OR IGNORE INTO promocodes (code, reward, max_uses) VALUES ('PAUK2027', 300, 1000)"
        )
        await db.commit()


async def ensure_user(user_id: int, full_name: str = "Mehmon", username: str = "", ref_by: int = 0) -> Dict[str, Any]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = await cur.fetchone()
        if not row:
            valid_ref = ref_by if (ref_by and ref_by != user_id) else 0
            start_coins = 200 if valid_ref else 150
            await db.execute(
                "INSERT INTO users (user_id, username, full_name, coins, referred_by) VALUES (?, ?, ?, ?, ?)",
                (user_id, username or "", full_name or "Foydalanuvchi", start_coins, valid_ref),
            )
            if valid_ref:
                await db.execute(
                    "UPDATE users SET coins = coins + 100, referrals_count = referrals_count + 1 WHERE user_id = ?",
                    (valid_ref,),
                )
            await db.commit()
            cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            row = await cur.fetchone()
        else:
            if full_name and full_name != "Mehmon" and (row["full_name"] != full_name or row["username"] != (username or "")):
                await db.execute(
                    "UPDATE users SET full_name = ?, username = ? WHERE user_id = ?",
                    (full_name, username or "", user_id),
                )
                await db.commit()
                cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
                row = await cur.fetchone()
        return dict(row)


# =============================================================================
# SECTION 1: TELEGRAM GROUP GAMES (Mafia, So'z zanjiri, Viktorina)
# =============================================================================
router = Router()

# In-memory group game states
MAFIA_GAMES: Dict[int, Dict[str, Any]] = {}
WORD_CHAINS: Dict[int, Dict[str, Any]] = {}
GROUP_QUIZZES: Dict[int, Dict[str, Any]] = {}

GROUP_QUIZ_QUESTIONS = [
    ("O'zbekiston poytaxti qaysi shahar?", ["Toshkent", "Samarqand", "Buxoro", "Xiva"], 0),
    ("Yangi yil qaysi oyda nishonlanadi?", ["Dekabr", "Yanvar", "Fevral", "Mart"], 1),
    ("O'rgimchakning nechta oyog'i bor?", ["6 ta", "8 ta", "10 ta", "4 ta"], 1),
    ("Quyosh tizimidagi eng katta sayyora qaysi?", ["Mars", "Saturn", "Yupiter", "Venera"], 2),
    ("Suvning kimyoviy formulasi qanday?", ["CO2", "H2O", "O2", "NaCl"], 1),
    ("Amir Temur qaysi shaharda tug'ilgan?", ["Samarqand", "Shahrisabz", "Toshkent", "Termiz"], 1),
    ("1 soatda nechta soniya bor?", ["600", "1800", "3600", "7200"], 2),
    ("Eng tez yuguradigan quruqlik hayvoni?", ["Sher", "Gepard", "Bo'ri", "Ot"], 1),
    ("Dunyodagi eng baland cho'qqi?", ["Elbrus", "Everest", "Kilimanjaro", "K2"], 1),
    ("Telegram asoschisi kim?", ["Ilon Mask", "Mark Sukerberg", "Pavel Durov", "Bill Geyts"], 2),
    ("Python dasturlash tili qaysi yilda yaratilgan?", ["1991", "2001", "1985", "2010"], 0),
    ("Eng katta okean qaysi?", ["Atlantika", "Hind", "Tinch", "Shimoliy Muz"], 2),
]


def get_webapp_keyboard(start_param: str = "") -> InlineKeyboardMarkup:
    sep0 = "&" if "?" in WEBAPP_URL else "?"
    url = f"{WEBAPP_URL}{sep0}v=7"
    if start_param:
        url = f"{url}&startapp={start_param}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎄🕷 PAUK ARCHA ni ochish", web_app=WebAppInfo(url=url))],
            [
                InlineKeyboardButton(
                    text="👥 Guruhga qo'shish (Guruh o'yinlari)",
                    url=f"https://t.me/{BOT_USERNAME}?startgroup=true" if BOT_USERNAME else "https://t.me",
                )
            ],
        ]
    )


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    args = (message.text or "").split(maxsplit=1)
    payload = args[1].strip() if len(args) > 1 else ""
    ref_by = 0
    start_param = ""
    if payload.startswith("ref_") and payload[4:].isdigit():
        ref_by = int(payload[4:])
    elif payload.startswith("letter_") or payload.startswith("room_") or payload.startswith("tree_"):
        start_param = payload

    user = message.from_user
    if user:
        await ensure_user(user.id, user.full_name, user.username or "", ref_by=ref_by)

    if message.chat.type in ("group", "supergroup"):
        await message.answer(
            "🎄🕷 <b>PAUK ARCHA — Guruh o'yinlari tayyor!</b>\n\n"
            "Guruhda o'ynash uchun buyruqlar:\n"
            "• /mafia — 🕵️‍♂️ Mafiya o'yini (rollar shaxsiy chatga boradi)\n"
            "• /soz — 🔤 So'z zanjiri (oxirgi harfdan yangi so'z)\n"
            "• /viktorina — 🧠 Guruh viktorinasi (tezkor bellashuv)\n"
            "• /stopgame — ⛔ Joriy o'yinni to'xtatish",
            parse_mode=ParseMode.HTML,
        )
        return

    text = (
        f"🎄🕷 <b>Salom, {user.full_name if user else 'do‘stim'}! PAUK ARCHA Ultimate'ga xush kelibsiz!</b>\n\n"
        "Bu yerda sizni kutmoqda:\n"
        "• 🌲 <b>3D Archa</b> — o'z archangizni bezang\n"
        "• 🎮 <b>73 ta o'yin</b> — Rekord, 2 kishilik, 4 fasl, Solo, Online duel va Guruh o'yinlari\n"
        "• ✉️ <b>Yashirin xatlar</b> — do'stlardan anonim Yangi yil tilaklari\n"
        "• 🎁 <b>Kunlik sovg'alar</b> va 🏆 <b>Umumiy reyting</b>\n\n"
        "Pastdagi tugmani bosib ilovani oching 👇"
    )
    await message.answer(text, reply_markup=get_webapp_keyboard(start_param), parse_mode=ParseMode.HTML)


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        uid = message.from_user.id if message.from_user else 0
        await message.answer(
            f"⛔ Bu buyruq faqat adminlar uchun.\n\n"
            f"🆔 Sizning Telegram ID: <code>{uid}</code>\n"
            f"Admin bo'lish uchun shu raqamni Render → Environment → <b>ADMIN_IDS</b> ga kiriting!",
            parse_mode=ParseMode.HTML,
        )
        return
    async with aiosqlite.connect(DB_PATH) as db:
        u_cnt = (await (await db.execute("SELECT COUNT(*) FROM users")).fetchone())[0]
        l_cnt = (await (await db.execute("SELECT COUNT(*) FROM secret_letters")).fetchone())[0]
        s_cnt = (await (await db.execute("SELECT COUNT(*) FROM suggestions")).fetchone())[0]
    await message.answer(
        f"🛡 <b>PAUK ARCHA Admin Statistikasi</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{u_cnt}</b>\n"
        f"✉️ Yashirin xatlar: <b>{l_cnt}</b>\n"
        f"💡 O'yin takliflari: <b>{s_cnt}</b>\n\n"
        "Pastdagi Admin tugmalari yoki Mini App ichidagi <b>Profil → Admin Panel</b> dan foydalaning!",
        reply_markup=get_admin_reply_kb(),
        parse_mode=ParseMode.HTML,
    )
ADMIN_STATE: Dict[int, str] = {}
SPONSOR_CHANNELS: List[str] = []


def get_admin_reply_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Statistika"), KeyboardButton(text="📣 Reklama")],
            [KeyboardButton(text="📢 Kanallar"), KeyboardButton(text="🤖 Botlar")],
            [KeyboardButton(text="🎄 Archa"), KeyboardButton(text="⬅️ Asosiy menyu")],
        ],
        resize_keyboard=True,
    )


@router.message(F.text == "📊 Statistika")
async def btn_admin_stats(message: Message) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        u_cnt = (await (await db.execute("SELECT COUNT(*) FROM users")).fetchone())[0]
        l_cnt = (await (await db.execute("SELECT COUNT(*) FROM secret_letters")).fetchone())[0]
        s_cnt = (await (await db.execute("SELECT COUNT(*) FROM suggestions")).fetchone())[0]
        o_cnt = (await (await db.execute("SELECT COUNT(*) FROM ornaments")).fetchone())[0]
    await message.answer(
        f"📊 <b>PAUK ARCHA — Jonli Statistika</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{u_cnt}</b>\n"
        f"🎄 Archadagi o'yinchoqlar: <b>{o_cnt}</b>\n"
        f"✉️ Yashirin xatlar: <b>{l_cnt}</b>\n"
        f"💡 O'yin takliflari: <b>{s_cnt}</b>\n"
        f"🌐 Faol online xonalar: <b>{len(ONLINE_ROOMS)}</b>",
        reply_markup=get_admin_reply_kb(),
        parse_mode=ParseMode.HTML,
    )


@router.message(F.text == "📣 Reklama")
async def btn_admin_broadcast(message: Message) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        return
    ADMIN_STATE[message.from_user.id] = "broadcast"
    await message.answer(
        "📣 <b>Reklama / Xabar yuborish</b>\n\n"
        "Barcha foydalanuvchilarga yuboriladigan matnni yozing (bekor qilish: /admin):",
        parse_mode=ParseMode.HTML,
    )


@router.message(F.text == "📢 Kanallar")
async def btn_admin_channels(message: Message) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        return
    ADMIN_STATE[message.from_user.id] = "add_channel"
    ch_list = "\n".join(f"• {c}" for c in SPONSOR_CHANNELS) or "Hozircha kanallar yo'q."
    await message.answer(
        f"📢 <b>Kanallar boshqaruvi</b>\n\n{ch_list}\n\n"
        "Yangi kanal qo'shish uchun <code>@kanal_nomi</code> yuboring (tozalash uchun <code>clear</code> yozing):",
        parse_mode=ParseMode.HTML,
    )


@router.message(F.text == "🤖 Botlar")
async def btn_admin_bots(message: Message) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        return
    await message.answer(
        f"🤖 <b>Bot ma'lumotlari</b>\n\n"
        f"Username: @{BOT_USERNAME or 'noma_lum'}\n"
        f"WebApp URL: <code>{WEBAPP_URL}</code>\n"
        f"Admin IDs: <code>{', '.join(str(x) for x in ADMIN_IDS)}</code>",
        parse_mode=ParseMode.HTML,
    )


@router.message(F.text == "🎄 Archa")
async def btn_admin_archa(message: Message) -> None:
    await message.answer("🎄🕷 <b>PAUK ARCHA Ultimate</b> ni oching:", reply_markup=get_webapp_keyboard(), parse_mode=ParseMode.HTML)


@router.message(F.text == "⬅️ Asosiy menyu")
async def btn_back_main(message: Message) -> None:
    if message.from_user:
        ADMIN_STATE.pop(message.from_user.id, None)
    await cmd_start(message)


@router.message(F.chat.type == "private", F.text)
async def handle_admin_input(message: Message, bot: Bot) -> None:
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        return
    state = ADMIN_STATE.get(message.from_user.id)
    if not state or (message.text or "").startswith("/"):
        return
    ADMIN_STATE.pop(message.from_user.id, None)
    text = (message.text or "").strip()
    if state == "broadcast":
        async with aiosqlite.connect(DB_PATH) as db:
            uids = [r[0] for r in await (await db.execute("SELECT user_id FROM users")).fetchall()]
        sent = 0
        for u in uids:
            try:
                await bot.send_message(u, text, parse_mode=ParseMode.HTML)
                sent += 1
            except Exception:
                pass
        await message.answer(f"✅ Xabar <b>{sent}</b> ta foydalanuvchiga yuborildi!", reply_markup=get_admin_reply_kb(), parse_mode=ParseMode.HTML)
    elif state == "add_channel":
        if text.lower() == "clear":
            SPONSOR_CHANNELS.clear()
            await message.answer("🧹 Kanallar ro'yxati tozalandi.", reply_markup=get_admin_reply_kb())
        else:
            SPONSOR_CHANNELS.append(text)
            await message.answer(f"✅ Kanal qo'shildi: <b>{text}</b>", reply_markup=get_admin_reply_kb(), parse_mode=ParseMode.HTML)



# ---------------- 1. MAFIA (Telegram Group) ----------------
@router.message(Command("mafia"))
async def cmd_mafia(message: Message) -> None:
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("🕵️‍♂️ Mafiya faqat Telegram guruhlarida o'ynaladi! Botni guruhga qo'shib /mafia yozing.")
        return
    chat_id = message.chat.id
    if chat_id in MAFIA_GAMES and MAFIA_GAMES[chat_id]["status"] != "finished":
        await message.answer("🕵️‍♂️ Bu guruhda Mafiya o'yini allaqachon ketmoqda! To'xtatish: /stopgame")
        return

    MAFIA_GAMES[chat_id] = {
        "status": "lobby",
        "players": {},  # uid: name
        "roles": {},
        "alive": set(),
        "night_actions": {},
        "votes": {},
        "host": message.from_user.id if message.from_user else 0,
    }
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Qo'shilish", callback_data=f"mafia_join:{chat_id}")],
            [InlineKeyboardButton(text="▶️ O'yinni boshlash (min 4 kishi)", callback_data=f"mafia_start:{chat_id}")],
        ]
    )
    await message.answer(
        "🕵️‍♂️ <b>MAFIYA O'YINI BOSHLANMOQDA!</b>\n\n"
        "Ishtirok etish uchun <b>Qo'shilish</b> tugmasini bosing (kamida 4 kishi kerak).\n"
        "⚠️ Rollarni olish uchun botga shaxsiy chatda /start bosgan bo'lishingiz kerak!",
        reply_markup=kb,
        parse_mode=ParseMode.HTML,
    )


@router.callback_query(F.data.startswith("mafia_join:"))
async def cb_mafia_join(call: CallbackQuery) -> None:
    chat_id = int(call.data.split(":")[1])
    game = MAFIA_GAMES.get(chat_id)
    if not game or game["status"] != "lobby":
        await call.answer("O'yin yig'ilishi tugagan.", show_alert=True)
        return
    u = call.from_user
    if u.id in game["players"]:
        await call.answer("Siz allaqachon ro'yxatdasiz!", show_alert=True)
        return
    game["players"][u.id] = u.full_name
    names = "\n".join(f"{i+1}. {n}" for i, n in enumerate(game["players"].values()))
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"➕ Qo'shilish ({len(game['players'])})", callback_data=f"mafia_join:{chat_id}")],
            [InlineKeyboardButton(text="▶️ O'yinni boshlash", callback_data=f"mafia_start:{chat_id}")],
        ]
    )
    await call.message.edit_text(
        f"🕵️‍♂️ <b>MAFIYA O'YINI — RO'YXAT</b>\n\n{names}\n\nKamida 4 kishi yig'ilgach boshlang!",
        reply_markup=kb,
        parse_mode=ParseMode.HTML,
    )
    await call.answer("Qo'shildingiz!")


@router.callback_query(F.data.startswith("mafia_start:"))
async def cb_mafia_start(call: CallbackQuery, bot: Bot) -> None:
    chat_id = int(call.data.split(":")[1])
    game = MAFIA_GAMES.get(chat_id)
    if not game or game["status"] != "lobby":
        await call.answer("O'yin topilmadi.", show_alert=True)
        return
    uids = list(game["players"].keys())
    if len(uids) < 4:
        await call.answer("Kamida 4 nafar o'yinchi kerak!", show_alert=True)
        return

    random.shuffle(uids)
    mafia_count = max(1, len(uids) // 4)
    roles = ["Mafiya"] * mafia_count + ["Doktor", "Komissar"]
    while len(roles) < len(uids):
        roles.append("Tinch aholi")
    random.shuffle(roles)

    game["status"] = "night"
    game["alive"] = set(uids)
    for uid, role in zip(uids, roles):
        game["roles"][uid] = role
        try:
            await bot.send_message(
                uid,
                f"🕵️‍♂️ <b>Mafiya o'yini boshlandi!</b>\nSizning rolingiz: <b>{role}</b>",
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass

    await call.message.edit_text(
        f"🌙 <b>TUN TUSHDI!</b>\nO'yinchilar soni: {len(uids)}.\n"
        "Mafiya, Doktor va Komissar shaxsiy chatda harakatini tanlasin!\n"
        "Shahar uxlamoqda...",
        parse_mode=ParseMode.HTML,
    )
    await send_mafia_night_prompts(chat_id, bot)
    await call.answer("O'yin boshlandi!")


async def send_mafia_night_prompts(chat_id: int, bot: Bot) -> None:
    game = MAFIA_GAMES.get(chat_id)
    if not game:
        return
    game["night_actions"] = {}
    alive = list(game["alive"])
    for uid in alive:
        role = game["roles"][uid]
        if role in ("Mafiya", "Doktor", "Komissar"):
            action = {"Mafiya": "kill", "Doktor": "heal", "Komissar": "check"}[role]
            buttons = [
                [InlineKeyboardButton(text=game["players"][t], callback_data=f"mafia_act:{chat_id}:{action}:{t}")]
                for t in alive
                if (role == "Doktor" or t != uid)
            ]
            try:
                await bot.send_message(
                    uid,
                    f"🌙 <b>{role}</b>, kimni tanlaysiz?",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                pass
    asyncio.create_task(resolve_mafia_night_later(chat_id, bot))


@router.callback_query(F.data.startswith("mafia_act:"))
async def cb_mafia_act(call: CallbackQuery) -> None:
    _, chat_id_s, action, target_s = call.data.split(":")
    chat_id, target = int(chat_id_s), int(target_s)
    game = MAFIA_GAMES.get(chat_id)
    if not game or game["status"] != "night":
        await call.answer("Tun tugagan.", show_alert=True)
        return
    game["night_actions"][action] = target
    if action == "check":
        role = game["roles"].get(target, "Tinch aholi")
        res = "🔴 MAFIYA!" if role == "Mafiya" else "🟢 Tinch aholi"
        await call.message.edit_text(f"🔍 Tekshiruv natijasi ({game['players'][target]}): <b>{res}</b>", parse_mode=ParseMode.HTML)
    else:
        await call.message.edit_text(f"✅ Tanlovingiz qabul qilindi: <b>{game['players'][target]}</b>", parse_mode=ParseMode.HTML)
    await call.answer("Qabul qilindi!")


async def resolve_mafia_night_later(chat_id: int, bot: Bot) -> None:
    await asyncio.sleep(25)
    game = MAFIA_GAMES.get(chat_id)
    if not game or game["status"] != "night":
        return
    kill = game["night_actions"].get("kill")
    heal = game["night_actions"].get("heal")
    if kill and kill != heal and kill in game["alive"]:
        game["alive"].remove(kill)
        msg = f"☀️ <b>TONG OTDI!</b>\nKechasi <b>{game['players'][kill]}</b> mafiya qurboni bo'ldi..."
    elif kill and kill == heal:
        msg = "☀️ <b>TONG OTDI!</b>\nDoktor qurbonni saqlab qoldi! Hech kim halok bo'lmadi."
    else:
        msg = "☀️ <b>TONG OTDI!</b>\nTun tinch o'tdi."

    if await check_mafia_winner(chat_id, bot, msg):
        return

    game["status"] = "day"
    game["votes"] = {}
    buttons = [
        [InlineKeyboardButton(text=f"🗳 {game['players'][u]}", callback_data=f"mafia_vote:{chat_id}:{u}")]
        for u in game["alive"]
    ]
    await bot.send_message(
        chat_id,
        f"{msg}\n\n🗣 <b>Muhokama va ovoz berish (30 soniya)!</b> Kim mafiya?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode=ParseMode.HTML,
    )
    asyncio.create_task(resolve_mafia_day_later(chat_id, bot))


@router.callback_query(F.data.startswith("mafia_vote:"))
async def cb_mafia_vote(call: CallbackQuery) -> None:
    _, chat_id_s, target_s = call.data.split(":")
    chat_id, target = int(chat_id_s), int(target_s)
    game = MAFIA_GAMES.get(chat_id)
    if not game or game["status"] != "day" or call.from_user.id not in game["alive"]:
        await call.answer("Hozir ovoz bera olmaysiz.", show_alert=True)
        return
    game["votes"][call.from_user.id] = target
    await call.answer(f"Ovozingiz: {game['players'][target]}")


async def resolve_mafia_day_later(chat_id: int, bot: Bot) -> None:
    await asyncio.sleep(30)
    game = MAFIA_GAMES.get(chat_id)
    if not game or game["status"] != "day":
        return
    if game["votes"]:
        counts: Dict[int, int] = {}
        for t in game["votes"].values():
            counts[t] = counts.get(t, 0) + 1
        eliminated = max(counts, key=counts.get)
        if eliminated in game["alive"]:
            game["alive"].remove(eliminated)
            msg = f"⚖️ Shahar qarori bilan <b>{game['players'][eliminated]}</b> ({game['roles'][eliminated]}) o'yindan chetlatildi!"
        else:
            msg = "⚖️ Hech kim chetlatilmadi."
    else:
        msg = "⚖️ Ovoz berilmadi, hech kim chetlatilmadi."

    if await check_mafia_winner(chat_id, bot, msg):
        return

    game["status"] = "night"
    await bot.send_message(chat_id, f"{msg}\n\n🌙 <b>Yana tun tushdi...</b>", parse_mode=ParseMode.HTML)
    await send_mafia_night_prompts(chat_id, bot)


async def check_mafia_winner(chat_id: int, bot: Bot, prefix: str) -> bool:
    game = MAFIA_GAMES[chat_id]
    mafias = [u for u in game["alive"] if game["roles"][u] == "Mafiya"]
    civs = [u for u in game["alive"] if game["roles"][u] != "Mafiya"]
    if not mafias:
        game["status"] = "finished"
        await bot.send_message(chat_id, f"{prefix}\n\n🏆 <b>TINCH AHOLI G'ALABA QOZONDI!</b>", parse_mode=ParseMode.HTML)
        return True
    if len(mafias) >= len(civs):
        game["status"] = "finished"
        await bot.send_message(chat_id, f"{prefix}\n\n🩸 <b>MAFIYA G'ALABA QOZONDI!</b>", parse_mode=ParseMode.HTML)
        return True
    return False


# ---------------- 2. SO'Z ZANJIRI (Word Chain) ----------------
@router.message(Command("soz"))
async def cmd_word_chain(message: Message) -> None:
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("🔤 So'z zanjiri guruhlarda o'ynaladi! Botni guruhga qo'shib /soz yozing.")
        return
    start_word = random.choice(["archa", "qorbobo", "yulduz", "toshkent", "pauk", "kitob", "quyosh"])
    WORD_CHAINS[message.chat.id] = {
        "used": {start_word},
        "last_char": start_word[-1],
        "last_user": 0,
        "scores": {},
    }
    await message.answer(
        f"🔤 <b>SO'Z ZANJIRI BOSHLANDI!</b>\n\n"
        f"Birinchi so'z: <b>{start_word.upper()}</b>\n"
        f"Keyingi so'z <b>«{start_word[-1].upper()}»</b> harfidan boshlansin! (To'xtatish: /stopgame)",
        parse_mode=ParseMode.HTML,
    )


# ---------------- 3. VIKTORINA (Group Quiz) ----------------
@router.message(Command("viktorina"))
async def cmd_group_quiz(message: Message, bot: Bot) -> None:
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("🧠 Guruh viktorinasi guruhlarda o'ynaladi! Botni guruhga qo'shib /viktorina yozing.")
        return
    chat_id = message.chat.id
    if chat_id in GROUP_QUIZZES:
        await message.answer("🧠 Viktorina allaqachon ketmoqda! To'xtatish: /stopgame")
        return
    qs = random.sample(GROUP_QUIZ_QUESTIONS, min(7, len(GROUP_QUIZ_QUESTIONS)))
    GROUP_QUIZZES[chat_id] = {"qs": qs, "idx": 0, "scores": {}, "names": {}, "answered": set()}
    await message.answer("🧠 <b>GURUH VIKTORINASI BOSHLANDI!</b> (7 ta savol, har biriga 15 soniya)", parse_mode=ParseMode.HTML)
    asyncio.create_task(run_group_quiz(chat_id, bot))


async def run_group_quiz(chat_id: int, bot: Bot) -> None:
    while chat_id in GROUP_QUIZZES:
        qdata = GROUP_QUIZZES[chat_id]
        idx = qdata["idx"]
        if idx >= len(qdata["qs"]):
            ranking = sorted(qdata["scores"].items(), key=lambda x: x[1], reverse=True)
            board = "\n".join(
                f"{i+1}. {qdata['names'].get(u, 'O‘yinchi')} — <b>{s} ball</b>"
                for i, (u, s) in enumerate(ranking[:10])
            ) or "Hech kim javob bermadi."
            await bot.send_message(chat_id, f"🏆 <b>VIKTORINA YAKUNLANDI!</b>\n\n{board}", parse_mode=ParseMode.HTML)
            GROUP_QUIZZES.pop(chat_id, None)
            return

        q_text, opts, correct = qdata["qs"][idx]
        qdata["answered"] = set()
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=opt, callback_data=f"gquiz:{chat_id}:{idx}:{i}")]
                for i, opt in enumerate(opts)
            ]
        )
        await bot.send_message(
            chat_id,
            f"❓ <b>Savol {idx+1}/{len(qdata['qs'])}:</b>\n{q_text}",
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
        )
        await asyncio.sleep(15)
        if chat_id in GROUP_QUIZZES:
            await bot.send_message(chat_id, f"✅ To'g'ri javob: <b>{opts[correct]}</b>", parse_mode=ParseMode.HTML)
            GROUP_QUIZZES[chat_id]["idx"] += 1


@router.callback_query(F.data.startswith("gquiz:"))
async def cb_group_quiz(call: CallbackQuery) -> None:
    _, chat_id_s, idx_s, opt_s = call.data.split(":")
    chat_id, idx, opt = int(chat_id_s), int(idx_s), int(opt_s)
    qdata = GROUP_QUIZZES.get(chat_id)
    if not qdata or qdata["idx"] != idx:
        await call.answer("Bu savol vaqti tugagan.", show_alert=True)
        return
    u = call.from_user
    if u.id in qdata["answered"]:
        await call.answer("Siz allaqachon javob berdingiz!", show_alert=True)
        return
    qdata["answered"].add(u.id)
    qdata["names"][u.id] = u.full_name
    correct = qdata["qs"][idx][2]
    if opt == correct:
        bonus = 15 if len(qdata["answered"]) == 1 else 10
        qdata["scores"][u.id] = qdata["scores"].get(u.id, 0) + bonus
        await call.answer(f"✅ To'g'ri! +{bonus} ball!")
    else:
        await call.answer("❌ Noto'g'ri javob!")


@router.message(Command("stopgame"))
async def cmd_stopgame(message: Message) -> None:
    cid = message.chat.id
    stopped = False
    for store in (MAFIA_GAMES, WORD_CHAINS, GROUP_QUIZZES):
        if cid in store:
            store.pop(cid, None)
            stopped = True
    await message.answer("⛔ Guruh o'yini to'xtatildi." if stopped else "Hozir faol o'yin yo'q.")


@router.message(F.chat.type.in_({"group", "supergroup"}), F.text)
async def handle_word_chain_msg(message: Message) -> None:
    cid = message.chat.id
    chain = WORD_CHAINS.get(cid)
    if not chain or not message.text or message.text.startswith("/"):
        return
    word = message.text.strip().lower().split()[0]
    word_clean = "".join(ch for ch in word if ch.isalpha() or ch in ("'", "‘", "’"))
    if len(word_clean) < 2:
        return
    uid = message.from_user.id if message.from_user else 0
    if word_clean[0] != chain["last_char"]:
        return
    if word_clean in chain["used"]:
        await message.reply("♻️ Bu so'z avval aytilgan! Boshqa so'z yozing.")
        return
    if uid == chain["last_user"]:
        await message.reply("⏳ Navbat boshqa o'yinchida!")
        return

    chain["used"].add(word_clean)
    chain["last_user"] = uid
    last_ch = word_clean[-1] if word_clean[-1].isalpha() else word_clean[-2]
    chain["last_char"] = last_ch
    name = message.from_user.full_name if message.from_user else "O'yinchi"
    chain["scores"][name] = chain["scores"].get(name, 0) + 10
    await ensure_user(uid, name, message.from_user.username if message.from_user else "")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET coins = coins + 5, xp = xp + 10 WHERE user_id = ?", (uid,))
        await db.commit()
    await message.reply(
        f"✅ <b>{word_clean.upper()}</b> (+10 ball, +5 🪙)\n"
        f"Keyingi harf: <b>«{last_ch.upper()}»</b>",
        parse_mode=ParseMode.HTML,
    )


# =============================================================================
# SECTION 6: ONLINE MULTIPLAYER ROOMS (WebSocket + Invite Links)
# =============================================================================
ONLINE_ROOMS: Dict[str, Dict[str, Any]] = {}


def gen_room_code() -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


async def api_create_room(request: web.Request) -> web.Response:
    data = await request.json()
    game_id = str(data.get("game_id", "online_ttt"))
    host_id = int(data.get("user_id", 0))
    host_name = str(data.get("full_name", "O'yinchi 1"))
    code = gen_room_code()
    ONLINE_ROOMS[code] = {
        "code": code,
        "game_id": game_id,
        "host_id": host_id,
        "players": [{"id": host_id, "name": host_name, "slot": 1}],
        "sockets": {},
        "state": {},
        "created_at": time.time(),
    }
    invite_url = (
        f"https://t.me/{BOT_USERNAME}?startapp=room_{code}"
        if BOT_USERNAME
        else f"{WEBAPP_URL}?startapp=room_{code}"
    )
    return web.json_response({"ok": True, "code": code, "game_id": game_id, "invite_url": invite_url})


async def api_get_room(request: web.Request) -> web.Response:
    code = request.match_info["code"].upper()
    room = ONLINE_ROOMS.get(code)
    if not room:
        return web.json_response({"ok": False, "error": "Xona topilmadi"}, status=404)
    return web.json_response(
        {"ok": True, "code": code, "game_id": room["game_id"], "players": room["players"]}
    )


async def ws_room_handler(request: web.Request) -> web.WebSocketResponse:
    code = request.match_info["code"].upper()
    uid = int(request.query.get("uid", "0") or 0)
    name = request.query.get("name", "O'yinchi")
    ws = web.WebSocketResponse(heartbeat=25)
    await ws.prepare(request)

    room = ONLINE_ROOMS.get(code)
    if not room:
        await ws.send_json({"type": "error", "message": "Xona topilmadi"})
        await ws.close()
        return ws

    existing = [p for p in room["players"] if p["id"] == uid]
    if existing:
        slot = existing[0]["slot"]
    elif len(room["players"]) < 2:
        slot = 2
        room["players"].append({"id": uid, "name": name, "slot": 2})
    else:
        slot = 0  # spectator

    room["sockets"][uid] = ws
    join_payload = {
        "type": "room_update",
        "code": code,
        "game_id": room["game_id"],
        "players": room["players"],
        "state": room["state"],
        "your_slot": slot,
    }
    await ws.send_json(join_payload)
    for other_uid, other_ws in list(room["sockets"].items()):
        if other_uid != uid and not other_ws.closed:
            await other_ws.send_json(
                {"type": "room_update", "code": code, "game_id": room["game_id"], "players": room["players"], "state": room["state"]}
            )

    try:
        async for msg in ws:
            if msg.type == WSMsgType.TEXT:
                payload = json.loads(msg.data)
                if payload.get("type") == "state_sync":
                    room["state"] = payload.get("state", {})
                for other_uid, other_ws in list(room["sockets"].items()):
                    if other_uid != uid and not other_ws.closed:
                        await other_ws.send_json(payload)
    finally:
        room["sockets"].pop(uid, None)
        if not room["sockets"] and time.time() - room["created_at"] > 300:
            ONLINE_ROOMS.pop(code, None)
    return ws


# =============================================================================
# MINI APP REST API
# =============================================================================
async def api_init(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 100001))
    full_name = str(data.get("full_name", "PAUK Mehmon"))
    username = str(data.get("username", ""))
    user = await ensure_user(uid, full_name, username)

    today = datetime.now(TZ_UZ).strftime("%Y-%m-%d")
    can_claim_daily = user["last_daily"] != today

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        orn_cur = await db.execute("SELECT * FROM ornaments WHERE user_id = ? ORDER BY id ASC", (uid,))
        ornaments = [dict(r) for r in await orn_cur.fetchall()]
        unread_cur = await db.execute(
            "SELECT COUNT(*) AS c FROM secret_letters WHERE to_user_id = ? AND is_read = 0", (uid,)
        )
        unread_letters = (await unread_cur.fetchone())["c"]
        is_adm = await is_admin_db(db, uid)
        is_ban = bool(await (await db.execute("SELECT 1 FROM banned_users WHERE user_id = ?", (uid,))).fetchone())

    return web.json_response(
        {
            "ok": True,
            "user": user,
            "is_admin": is_adm,
            "is_banned": is_ban,
            "bot_username": BOT_USERNAME,
            "can_claim_daily": can_claim_daily,
            "daily_rewards": DAILY_REWARDS,
            "ornaments": ornaments,
            "unread_letters": unread_letters,
            "countdown_target": "2027-01-01T00:00:00+05:00",
        }
    )


async def api_tree_add(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    item_type = str(data.get("item_type", "ball"))
    color = str(data.get("color", "#ff2a4b"))
    x, y, z = float(data.get("x", 0)), float(data.get("y", 1)), float(data.get("z", 0))
    cost = int(data.get("cost", 20))
    label = str(data.get("label", ""))[:40]

    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, uid)
        cur = await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))
        row = await cur.fetchone()
        if not adm and (not row or row[0] < cost):
            return web.json_response({"ok": False, "error": "Tanga yetarli emas!"}, status=400)
        if not adm:
            await db.execute("UPDATE users SET coins = coins - ?, xp = xp + 15 WHERE user_id = ?", (cost, uid))
        await db.execute(
            "INSERT INTO ornaments (user_id, item_type, color, x, y, z, label) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (uid, item_type, color, x, y, z, label),
        )
        await db.commit()
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
    return web.json_response({"ok": True, "coins": coins})


async def api_tree_clear(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM ornaments WHERE user_id = ?", (uid,))
        await db.commit()
    return web.json_response({"ok": True})


async def api_daily_claim(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    today = datetime.now(TZ_UZ).strftime("%Y-%m-%d")
    yesterday = (datetime.now(TZ_UZ) - timedelta(days=1)).strftime("%Y-%m-%d")

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM users WHERE user_id = ?", (uid,))).fetchone()
        if not row:
            return web.json_response({"ok": False, "error": "Foydalanuvchi topilmadi"}, status=404)
        if row["last_daily"] == today:
            return web.json_response({"ok": False, "error": "Bugungi sovg'ani allaqachon oldingiz!"}, status=400)

        streak = (row["daily_streak"] % 7) + 1 if row["last_daily"] == yesterday else 1
        reward = DAILY_REWARDS[streak - 1]
        await db.execute(
            "UPDATE users SET coins = coins + ?, xp = xp + 30, daily_streak = ?, last_daily = ? WHERE user_id = ?",
            (reward, streak, today, uid),
        )
        await db.commit()
        new_coins = row["coins"] + reward
    return web.json_response({"ok": True, "reward": reward, "streak": streak, "coins": new_coins})


async def api_score_submit(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    game_id = str(data.get("game_id", "unknown"))
    section = int(data.get("section", 2))
    score = max(0, int(data.get("score", 0)))

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO scores (user_id, game_id, section, best_score)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, game_id) DO UPDATE SET
                best_score = MAX(best_score, excluded.best_score),
                updated_at = CURRENT_TIMESTAMP
            """,
            (uid, game_id, section, score),
        )
        row = await (await db.execute("SELECT pending_points FROM score_bank WHERE user_id = ?", (uid,))).fetchone()
        prev_pts = row[0] if row else 0
        total_pts = prev_pts + score
        coins_earned = total_pts // 1000
        rem_pts = total_pts % 1000
        await db.execute(
            "INSERT INTO score_bank (user_id, pending_points) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET pending_points = ?",
            (uid, rem_pts, rem_pts),
        )
        await db.execute(
            "UPDATE users SET coins = coins + ?, xp = xp + ?, games_played = games_played + 1 WHERE user_id = ?",
            (coins_earned, min(100, score // 10 + 5), uid),
        )
        await db.commit()
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
    return web.json_response({
        "ok": True,
        "coins_earned": coins_earned,
        "pending_points": rem_pts,
        "coins": coins,
    })


async def api_leaderboard(request: web.Request) -> web.Response:
    mode = request.query.get("mode", "records")  # records | coins | <game_id>
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if mode == "coins":
            cur = await db.execute(
                "SELECT user_id, full_name, username, coins AS score, games_played FROM users ORDER BY coins DESC LIMIT 30"
            )
        elif mode == "records":
            cur = await db.execute(
                """
                SELECT u.user_id, u.full_name, u.username, COALESCE(SUM(s.best_score), 0) AS score, u.games_played
                FROM users u
                LEFT JOIN scores s ON u.user_id = s.user_id AND s.section = 2
                GROUP BY u.user_id
                ORDER BY score DESC, u.coins DESC
                LIMIT 30
                """
            )
        else:
            cur = await db.execute(
                """
                SELECT u.user_id, u.full_name, u.username, s.best_score AS score, u.games_played
                FROM scores s
                JOIN users u ON u.user_id = s.user_id
                WHERE s.game_id = ?
                ORDER BY s.best_score DESC
                LIMIT 30
                """,
                (mode,),
            )
        rows = [dict(r) for r in await cur.fetchall()]
    return web.json_response({"ok": True, "mode": mode, "items": rows})


async def api_letters_list(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT id, from_name, message, is_read, revealed, created_at FROM secret_letters WHERE to_user_id = ? ORDER BY id DESC LIMIT 50",
            (uid,),
        )
        items = []
        for r in await cur.fetchall():
            d = dict(r)
            if not d["revealed"]:
                d["from_name"] = "🎭 Sirli do'st"
            items.append(d)
        await db.execute("UPDATE secret_letters SET is_read = 1 WHERE to_user_id = ?", (uid,))
        await db.commit()
    return web.json_response({"ok": True, "items": items})


async def api_letters_send(request: web.Request) -> web.Response:
    data = await request.json()
    to_uid = int(data.get("to_user_id", 0))
    from_uid = int(data.get("from_user_id", 0))
    from_name = str(data.get("from_name", "Sirli do'st"))[:50]
    message = str(data.get("message", "")).strip()[:500]
    if not to_uid or not message:
        return web.json_response({"ok": False, "error": "Qabul qiluvchi ID va matn kiriting!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO secret_letters (to_user_id, from_user_id, from_name, message) VALUES (?, ?, ?, ?)",
            (to_uid, from_uid, from_name, message),
        )
        await db.commit()
    return web.json_response({"ok": True})


async def api_letters_reveal(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    lid = int(data.get("letter_id", 0))
    cost = 50
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, uid)
        cur = await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))
        row = await cur.fetchone()
        if not adm and (not row or row[0] < cost):
            return web.json_response({"ok": False, "error": "Muallifni ochish uchun 50 tanga kerak!"}, status=400)
        if not adm:
            await db.execute("UPDATE users SET coins = coins - ? WHERE user_id = ?", (cost, uid))
        await db.execute("UPDATE secret_letters SET revealed = 1 WHERE id = ? AND to_user_id = ?", (lid, uid))
        await db.commit()
        sender = (await (await db.execute("SELECT from_name FROM secret_letters WHERE id = ?", (lid,))).fetchone())[0]
        coins = row[0] - cost
    return web.json_response({"ok": True, "from_name": sender, "coins": coins})


# ---------------- SECTION 7: SUGGESTIONS & VOTING ----------------
async def api_suggestions_list(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT s.*, EXISTS(
                SELECT 1 FROM suggestion_votes v WHERE v.suggestion_id = s.id AND v.user_id = ?
            ) AS voted
            FROM suggestions s
            ORDER BY s.votes DESC, s.id DESC
            LIMIT 50
            """,
            (uid,),
        )
        items = [dict(r) for r in await cur.fetchall()]
    return web.json_response({"ok": True, "items": items})


async def api_suggestions_create(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    author = str(data.get("author_name", "Foydalanuvchi"))[:50]
    category = str(data.get("category", "Solo o'yinlar"))[:50]
    text = str(data.get("text", "")).strip()[:400]
    if not text:
        return web.json_response({"ok": False, "error": "Taklif matnini yozing!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO suggestions (user_id, author_name, category, text, votes) VALUES (?, ?, ?, ?, 1)",
            (uid, author, category, text),
        )
        sid = cur.lastrowid
        await db.execute("INSERT OR IGNORE INTO suggestion_votes (suggestion_id, user_id) VALUES (?, ?)", (sid, uid))
        await db.commit()
    return web.json_response({"ok": True, "id": sid})


async def api_suggestions_vote(request: web.Request) -> web.Response:
    sid = int(request.match_info["id"])
    data = await request.json()
    uid = int(data.get("user_id", 0))
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT 1 FROM suggestion_votes WHERE suggestion_id = ? AND user_id = ?", (sid, uid)
        )
        exists = await cur.fetchone()
        if exists:
            await db.execute("DELETE FROM suggestion_votes WHERE suggestion_id = ? AND user_id = ?", (sid, uid))
            await db.execute("UPDATE suggestions SET votes = MAX(0, votes - 1) WHERE id = ?", (sid,))
            voted = False
        else:
            await db.execute("INSERT INTO suggestion_votes (suggestion_id, user_id) VALUES (?, ?)", (sid, uid))
            await db.execute("UPDATE suggestions SET votes = votes + 1 WHERE id = ?", (sid,))
            voted = True
        await db.commit()
        votes = (await (await db.execute("SELECT votes FROM suggestions WHERE id = ?", (sid,))).fetchone())[0]
    return web.json_response({"ok": True, "voted": voted, "votes": votes})


# ---------------- ADMIN PANEL API ----------------
async def api_admin_stats(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    if uid not in ADMIN_IDS:
        return web.json_response({"ok": False, "error": "Ruxsat yo'q"}, status=403)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        users_count = (await (await db.execute("SELECT COUNT(*) FROM users")).fetchone())[0]
        letters_count = (await (await db.execute("SELECT COUNT(*) FROM secret_letters")).fetchone())[0]
        sugg_count = (await (await db.execute("SELECT COUNT(*) FROM suggestions")).fetchone())[0]
        top_users = [
            dict(r)
            for r in await (
                await db.execute("SELECT user_id, full_name, coins, games_played FROM users ORDER BY coins DESC LIMIT 15")
            ).fetchall()
        ]
    return web.json_response(
        {
            "ok": True,
            "users_count": users_count,
            "letters_count": letters_count,
            "suggestions_count": sugg_count,
            "active_rooms": len(ONLINE_ROOMS),
            "top_users": top_users,
        }
    )


async def api_admin_coins(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id = int(data.get("admin_id", 0))
    if admin_id not in ADMIN_IDS:
        return web.json_response({"ok": False, "error": "Ruxsat yo'q"}, status=403)
    target_id = int(data.get("target_id", 0))
    amount = int(data.get("amount", 0))
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET coins = MAX(0, coins + ?) WHERE user_id = ?", (amount, target_id))
        await db.commit()
    return web.json_response({"ok": True})


async def api_admin_broadcast(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id = int(data.get("admin_id", 0))
    if admin_id not in ADMIN_IDS:
        return web.json_response({"ok": False, "error": "Ruxsat yo'q"}, status=403)
    text = str(data.get("text", "")).strip()
    if not text:
        return web.json_response({"ok": False, "error": "Xabar bo'sh"}, status=400)
    bot: Optional[Bot] = request.app.get("bot")
    sent = 0
    if bot:
        async with aiosqlite.connect(DB_PATH) as db:
            uids = [r[0] for r in await (await db.execute("SELECT user_id FROM users")).fetchall()]
        for u in uids:
            try:
                await bot.send_message(u, f"📢 <b>PAUK ARCHA xabari:</b>\n\n{text}", parse_mode=ParseMode.HTML)
                sent += 1
            except Exception:
                pass
    return web.json_response({"ok": True, "sent": sent})


async def api_admin_delete_suggestion(request: web.Request) -> web.Response:
    sid = int(request.match_info["id"])
    admin_id = int(request.query.get("admin_id", "0") or 0)
    if admin_id not in ADMIN_IDS:
        return web.json_response({"ok": False, "error": "Ruxsat yo'q"}, status=403)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM suggestions WHERE id = ?", (sid,))
        await db.execute("DELETE FROM suggestion_votes WHERE suggestion_id = ?", (sid,))
        await db.commit()
    return web.json_response({"ok": True})




# ---------------- 10-SAVOLLIK DO'STLAR TESTI (ESKI ARCHA-BOT MEXANIKASI) ----------------
QUIZ_TREE_QUESTIONS = [
    {"q": "Mening eng sevimli faslim qaysi?", "opts": ["❄️ Qish", "🌸 Bahor", "☀️ Yoz", "🍂 Kuz"]},
    {"q": "Yangi yil kechasida nima qilishni ko'proq yoqtiraman?", "opts": ["🎆 Mushakbozlik ko'rish", "🍽 Oilaviy dasturxon", "🎮 O'yin o'ynash", "🎬 Kino ko'rish"]},
    {"q": "Mening eng sevimli taomim qaysi?", "opts": ["🍛 Osh (Palov)", "🥟 Manti / Somsa", "🍕 Pitsa / Burger", "🍢 Shashlik"]},
    {"q": "Bo'sh vaqtimda ko'proq nima qilaman?", "opts": ["📱 Telefon / o'yin", "🎧 Musiqa tinglash", "⚽ Sport / sayr", "😴 Uxlash"]},
    {"q": "Mening eng sevimli ichimligim?", "opts": ["☕ Choy / Kofe", "🥤 Kola / Gazli", "🧃 Tabiiy sharbat", "💧 Oddiy suv"]},
    {"q": "Qaysi rang menga eng ko'p yoqadi?", "opts": ["🔴 Qizil", "🔵 Ko'k", "⚫ Qora", "🟢 Yashil"]},
    {"q": "Qaysi davlatga sayohat qilishni orzu qilaman?", "opts": ["🇹🇷 Turkiya", "🇦🇪 Dubay", "🇯🇵 Yaponiya", "🇺🇸 AQSh / Yevropa"]},
    {"q": "Mening xarakterimga qaysi so'z ko'proq mos?", "opts": ["😎 Quvnoq va hazilkash", "🧠 Jiddiy va bosiq", "⚡ Faol va tezkor", "❤️ Mehribon va sodiq"]},
    {"q": "Menga qanday sovg'a eng ko'p yoqadi?", "opts": ["📱 Gadjet / texnika", "👕 Kiyim / krossovka", "💸 Naqd pul", "🎁 Kutilmagan syurpriz"]},
    {"q": "2027-yilda eng katta maqsadim nima?", "opts": ["💼 Katta daromad", "🎓 O'qish / bilim", "✈️ Sayohat", "🏆 O'z loyihamni rivojlantirish"]},
]


async def api_quiztree_save(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    owner_name = str(data.get("owner_name", "Foydalanuvchi"))[:50]
    answers = data.get("answers", [])
    if not uid or not isinstance(answers, list) or len(answers) != 10:
        return web.json_response({"ok": False, "error": "Barcha 10 ta savolga javob bering!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        ex = await (await db.execute("SELECT 1 FROM quiz_trees WHERE user_id = ?", (uid,))).fetchone()
        await db.execute(
            """
            INSERT INTO quiz_trees (user_id, owner_name, answers_json, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                owner_name = excluded.owner_name,
                answers_json = excluded.answers_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (uid, owner_name, json.dumps(answers)),
        )
        bonus = 0
        if not ex:
            bonus = 50
            await db.execute("UPDATE users SET coins = coins + 50, xp = xp + 40 WHERE user_id = ?", (uid,))
        await db.commit()
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
    share_url = (
        f"https://t.me/{BOT_USERNAME}?start=tree_{uid}"
        if BOT_USERNAME
        else f"{WEBAPP_URL}?startapp=tree_{uid}"
    )
    return web.json_response({"ok": True, "bonus": bonus, "coins": coins, "share_url": share_url})


async def api_quiztree_get(request: web.Request) -> web.Response:
    owner_id = int(request.match_info["owner_id"])
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM quiz_trees WHERE user_id = ?", (owner_id,))).fetchone()
        att_cur = await db.execute(
            "SELECT guest_id, guest_name, score, ornament_color, created_at FROM quiz_attempts WHERE owner_id = ? ORDER BY score DESC, id DESC LIMIT 50",
            (owner_id,),
        )
        attempts = [dict(r) for r in await att_cur.fetchall()]
    return web.json_response(
        {
            "ok": True,
            "exists": bool(row),
            "owner_id": owner_id,
            "owner_name": row["owner_name"] if row else "",
            "questions": QUIZ_TREE_QUESTIONS,
            "attempts": attempts,
        }
    )


async def api_quiztree_guess(request: web.Request) -> web.Response:
    import math
    data = await request.json()
    owner_id = int(data.get("owner_id", 0))
    guest_id = int(data.get("guest_id", 0))
    guest_name = str(data.get("guest_name", "Do'st"))[:50]
    guesses = data.get("guesses", [])
    if not owner_id or not guest_id or len(guesses) != 10:
        return web.json_response({"ok": False, "error": "Barcha 10 ta savolga javob bering!"}, status=400)

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM quiz_trees WHERE user_id = ?", (owner_id,))).fetchone()
        if not row:
            return web.json_response({"ok": False, "error": "Bu foydalanuvchi hali 10 savollik archa yaratmagan!"}, status=404)
        correct_answers = json.loads(row["answers_json"])
        score = sum(1 for a, b in zip(correct_answers, guesses) if int(a) == int(b))
        color = "#ffd166" if score >= 8 else ("#38bdf8" if score >= 5 else "#ff2a4b")

        await db.execute(
            """
            INSERT INTO quiz_attempts (owner_id, guest_id, guest_name, score, ornament_color)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(owner_id, guest_id) DO UPDATE SET
                guest_name = excluded.guest_name,
                score = MAX(score, excluded.score),
                ornament_color = excluded.ornament_color
            """,
            (owner_id, guest_id, guest_name, score, color),
        )
        # Hang ornament higher on owner's 3D tree based on score (0..10)
        y = 0.95 + (score / 10.0) * 2.75
        radius = max(0.22, (3.85 - y) * 0.48)
        ang = random.uniform(0, math.tau)
        x = round(math.cos(ang) * radius, 3)
        z = round(math.sin(ang) * radius, 3)
        item_type = "star" if score >= 8 else "ball"
        await db.execute(
            "INSERT INTO ornaments (user_id, item_type, color, x, y, z, label) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (owner_id, item_type, color, x, y, z, f"{guest_name} ({score}/10)"),
        )
        reward = score * 5 + 10
        await db.execute("UPDATE users SET coins = coins + ?, xp = xp + 25 WHERE user_id = ?", (reward, guest_id))
        await db.commit()
        g_row = await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (guest_id,))).fetchone()
        guest_coins = g_row["coins"] if g_row else 0

    return web.json_response(
        {
            "ok": True,
            "score": score,
            "reward": reward,
            "coins": guest_coins,
            "height_pct": int((score / 10.0) * 100),
            "owner_name": row["owner_name"],
        }
    )




# ---------------- V2 MEGA FEATURES: WHEEL, PROMOCODES, SKINS, QUESTS ----------------
TREE_SKINS = {
    "classic": {"name": "🌲 Klassik Yashil", "cost": 0},
    "ice": {"name": "❄️ Muzli Oq", "cost": 250},
    "pauk": {"name": "🕷 PAUK Neon", "cost": 400},
    "gold": {"name": "👑 Oltin Qirollik", "cost": 600},
}

WHEEL_PRIZES = [
    {"label": "50 🪙", "coins": 50},
    {"label": "100 🪙", "coins": 100},
    {"label": "200 🪙", "coins": 200},
    {"label": "75 🪙", "coins": 75},
    {"label": "350 🪙", "coins": 350},
    {"label": "150 🪙", "coins": 150},
    {"label": "500 🪙", "coins": 500},
    {"label": "1000 🪙 JACKPOT", "coins": 1000},
]


async def get_user_extras(db, uid: int) -> Dict[str, Any]:
    db.row_factory = aiosqlite.Row
    row = await (await db.execute("SELECT * FROM user_extras WHERE user_id = ?", (uid,))).fetchone()
    if not row:
        await db.execute("INSERT OR IGNORE INTO user_extras (user_id) VALUES (?)", (uid,))
        await db.commit()
        row = await (await db.execute("SELECT * FROM user_extras WHERE user_id = ?", (uid,))).fetchone()
    d = dict(row)
    d["owned_skins"] = json.loads(d.get("owned_skins") or '["classic"]')
    d["quests_claimed"] = json.loads(d.get("quests_claimed") or "{}")
    return d


async def api_extras_get(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    today = datetime.now(TZ_UZ).strftime("%Y-%m-%d")
    async with aiosqlite.connect(DB_PATH) as db:
        ext = await get_user_extras(db, uid)
        u_row = await (await db.execute("SELECT * FROM users WHERE user_id = ?", (uid,))).fetchone()
        orn_cnt = (await (await db.execute("SELECT COUNT(*) FROM ornaments WHERE user_id = ?", (uid,))).fetchone())[0]
        let_cnt = (await (await db.execute("SELECT COUNT(*) FROM secret_letters WHERE from_user_id = ?", (uid,))).fetchone())[0]
        u = dict(u_row) if u_row else {"coins": 0, "games_played": 0, "referrals_count": 0}
        free_spin = ext["last_wheel_date"] != today
        claimed_today = ext["quests_claimed"].get(today, [])
        quests = [
            {"id": "q_games", "title": "🎮 3 ta o'yin o'yna", "reward": 120, "done": u["games_played"] >= 3, "claimed": "q_games" in claimed_today},
            {"id": "q_orn", "title": "🎄 3D Archaga o'yinchoq os", "reward": 80, "done": orn_cnt >= 1, "claimed": "q_orn" in claimed_today},
            {"id": "q_wheel", "title": "🎡 Omad g'ildiragini aylantir", "reward": 60, "done": not free_spin, "claimed": "q_wheel" in claimed_today},
            {"id": "q_letter", "title": "✉️ Do'stga yashirin xat yubor", "reward": 100, "done": let_cnt >= 1, "claimed": "q_letter" in claimed_today},
        ]
        badges = [
            {"icon": "🌱", "name": "Yangi a'zo", "unlocked": True},
            {"icon": "🎮", "name": "Geymer (5+ o'yin)", "unlocked": u["games_played"] >= 5},
            {"icon": "🎄", "name": "Dizayner (3+ bezak)", "unlocked": orn_cnt >= 3},
            {"icon": "💎", "name": "Boyvachcha (1000+ 🪙)", "unlocked": u["coins"] >= 1000},
            {"icon": "🤝", "name": "Lider (3+ do'st)", "unlocked": (u.get("referrals_count") or 0) >= 3},
        ]
    return web.json_response({
        "ok": True,
        "owned_skins": ext["owned_skins"],
        "active_skin": ext["active_skin"],
        "free_spin": free_spin,
        "quests": quests,
        "badges": badges,
    })


async def api_wheel_spin(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    today = datetime.now(TZ_UZ).strftime("%Y-%m-%d")
    async with aiosqlite.connect(DB_PATH) as db:
        ext = await get_user_extras(db, uid)
        adm = await is_admin_db(db, uid)
        is_free = adm or (ext["last_wheel_date"] != today)
        cost = 0 if is_free else 100
        u_coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
        if not adm and u_coins < cost:
            return web.json_response({"ok": False, "error": "Qo'shimcha aylantirish uchun 100 tanga kerak!"}, status=400)
        weights = [24, 22, 16, 16, 10, 7, 4, 1]
        idx = random.choices(range(len(WHEEL_PRIZES)), weights=weights, k=1)[0]
        prize = WHEEL_PRIZES[idx]
        new_coins = u_coins - cost + prize["coins"]
        await db.execute("UPDATE users SET coins = ?, xp = xp + 20 WHERE user_id = ?", (new_coins, uid))
        await db.execute(
            "UPDATE user_extras SET last_wheel_date = ?, wheel_spins_today = wheel_spins_today + 1 WHERE user_id = ?",
            (today, uid),
        )
        await db.commit()
    return web.json_response({"ok": True, "index": idx, "prize": prize, "coins": new_coins, "was_free": is_free})


async def api_tree_skin(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    skin = str(data.get("skin", "classic"))
    if skin not in TREE_SKINS:
        return web.json_response({"ok": False, "error": "Skin topilmadi"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        ext = await get_user_extras(db, uid)
        owned = ext["owned_skins"]
        u_coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
        adm = await is_admin_db(db, uid)
        if skin not in owned:
            cost = 0 if adm else TREE_SKINS[skin]["cost"]
            if not adm and u_coins < cost:
                return web.json_response({"ok": False, "error": f"Bu skin uchun {cost} tanga kerak!"}, status=400)
            if not adm:
                u_coins -= cost
                await db.execute("UPDATE users SET coins = ? WHERE user_id = ?", (u_coins, uid))
            owned.append(skin)
        await db.execute(
            "UPDATE user_extras SET owned_skins = ?, active_skin = ? WHERE user_id = ?",
            (json.dumps(owned), skin, uid),
        )
        await db.commit()
    return web.json_response({"ok": True, "active_skin": skin, "owned_skins": owned, "coins": u_coins})


async def api_promo_redeem(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    code = str(data.get("code", "")).strip().upper()
    if not code:
        return web.json_response({"ok": False, "error": "Promokodni kiriting!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM promocodes WHERE code = ?", (code,))).fetchone()
        if not row:
            return web.json_response({"ok": False, "error": "Bunday promokod topilmadi!"}, status=404)
        if row["used_count"] >= row["max_uses"]:
            return web.json_response({"ok": False, "error": "Bu promokod limiti tugagan!"}, status=400)
        used = await (await db.execute("SELECT 1 FROM promo_uses WHERE code = ? AND user_id = ?", (code, uid))).fetchone()
        if used:
            return web.json_response({"ok": False, "error": "Siz bu promokoddan avval foydalangansiz!"}, status=400)
        await db.execute("INSERT INTO promo_uses (code, user_id) VALUES (?, ?)", (code, uid))
        await db.execute("UPDATE promocodes SET used_count = used_count + 1 WHERE code = ?", (code,))
        await db.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (row["reward"], uid))
        await db.commit()
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
    return web.json_response({"ok": True, "reward": row["reward"], "coins": coins})


async def api_admin_promo_create(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id = int(data.get("admin_id", 0))
    if admin_id not in ADMIN_IDS:
        return web.json_response({"ok": False, "error": "Ruxsat yo'q"}, status=403)
    code = str(data.get("code", "")).strip().upper()
    reward = max(10, int(data.get("reward", 100)))
    max_uses = max(1, int(data.get("max_uses", 50)))
    if not code:
        return web.json_response({"ok": False, "error": "Kod yozing!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO promocodes (code, reward, max_uses, used_count) VALUES (?, ?, ?, 0)",
            (code, reward, max_uses),
        )
        await db.commit()
    return web.json_response({"ok": True, "code": code, "reward": reward})


async def api_quests_claim(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    qid = str(data.get("quest_id", ""))
    rewards = {"q_games": 120, "q_orn": 80, "q_wheel": 60, "q_letter": 100}
    if qid not in rewards:
        return web.json_response({"ok": False, "error": "Topshiriq topilmadi"}, status=400)
    today = datetime.now(TZ_UZ).strftime("%Y-%m-%d")
    async with aiosqlite.connect(DB_PATH) as db:
        ext = await get_user_extras(db, uid)
        claimed = ext["quests_claimed"].get(today, [])
        if qid in claimed:
            return web.json_response({"ok": False, "error": "Allaqachon olingan!"}, status=400)
        claimed.append(qid)
        ext["quests_claimed"][today] = claimed
        await db.execute("UPDATE user_extras SET quests_claimed = ? WHERE user_id = ?", (json.dumps(ext["quests_claimed"]), uid))
        await db.execute("UPDATE users SET coins = coins + ?, xp = xp + 25 WHERE user_id = ?", (rewards[qid], uid))
        await db.commit()
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
    return web.json_response({"ok": True, "reward": rewards[qid], "coins": coins})




# ---------------- V3.0: PRO OBUNA, CLANS, GIFTS/TRANSFER, CASES, LIVE CHAT ----------------
GLOBAL_CHAT_SOCKETS: Set[web.WebSocketResponse] = set()

GIFT_CATALOG = {
    "cake": {"icon": "🎂", "name": "Yangi yil Torti", "cost": 50},
    "bear": {"icon": "🧸", "name": "Yumshoq Ayiqcha", "cost": 80},
    "pauk": {"icon": "🕷", "name": "PAUK Nişoni", "cost": 150},
    "crown": {"icon": "👑", "name": "Oltin Toj", "cost": 300},
}

CASES_CATALOG = {
    "basic": {"name": "📦 Oddiy Sandiq", "cost": 100, "rewards": [40, 75, 110, 150, 220]},
    "gold": {"name": "🏆 Oltin Sandiq", "cost": 300, "rewards": [120, 220, 320, 480, 700]},
    "pauk_vip": {"name": "🕷 PAUK VIP Sandiq", "cost": 600, "rewards": [250, 450, 650, 1000, 1800]},
}


async def is_user_pro(db, uid: int) -> Dict[str, Any]:
    db.row_factory = aiosqlite.Row
    row = await (await db.execute("SELECT * FROM pro_subs WHERE user_id = ?", (uid,))).fetchone()
    if not row:
        return {"is_pro": False, "expires_at": "", "can_claim_pro": False}
    today = datetime.now(TZ_UZ).strftime("%Y-%m-%d")
    active = row["expires_at"] >= today
    return {
        "is_pro": active,
        "expires_at": row["expires_at"],
        "can_claim_pro": active and (row["last_pro_claim"] != today),
    }


async def api_pro_status(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    async with aiosqlite.connect(DB_PATH) as db:
        st = await is_user_pro(db, uid)
        gifts = [
            dict(r)
            for r in await (
                await db.execute("SELECT * FROM user_gifts WHERE to_user_id = ? ORDER BY id DESC LIMIT 30", (uid,))
            ).fetchall()
        ]
        bank = await (await db.execute("SELECT pending_points FROM score_bank WHERE user_id = ?", (uid,))).fetchone()
    return web.json_response({"ok": True, **st, "gifts": gifts, "pending_points": bank[0] if bank else 0})


async def api_pro_buy(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    cost = 1500
    expires = (datetime.now(TZ_UZ) + timedelta(days=30)).strftime("%Y-%m-%d")
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, uid)
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
        if not adm and coins < cost:
            return web.json_response({"ok": False, "error": f"PRO obuna uchun {cost} tanga kerak (yoki admindan so‘rang)!"}, status=400)
        if not adm:
            await db.execute("UPDATE users SET coins = coins - ? WHERE user_id = ?", (cost, uid))
        await db.execute(
            "INSERT INTO pro_subs (user_id, expires_at, last_pro_claim) VALUES (?, ?, '') ON CONFLICT(user_id) DO UPDATE SET expires_at = ?",
            (uid, expires, expires),
        )
        await db.commit()
    return web.json_response({"ok": True, "expires_at": expires, "coins": coins - cost})


async def api_pro_claim(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    today = datetime.now(TZ_UZ).strftime("%Y-%m-%d")
    async with aiosqlite.connect(DB_PATH) as db:
        st = await is_user_pro(db, uid)
        if not st["is_pro"]:
            return web.json_response({"ok": False, "error": "Sizda faol PRO obuna yo‘q!"}, status=403)
        if not st["can_claim_pro"]:
            return web.json_response({"ok": False, "error": "Bugungi 100 PRO tangani allaqachon oldingiz!"}, status=400)
        await db.execute("UPDATE pro_subs SET last_pro_claim = ? WHERE user_id = ?", (today, uid))
        await db.execute("UPDATE users SET coins = coins + 100 WHERE user_id = ?", (uid,))
        await db.commit()
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
    return web.json_response({"ok": True, "reward": 100, "coins": coins})


async def api_admin_grant_pro(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id = int(data.get("admin_id", 0))
    if admin_id not in ADMIN_IDS:
        return web.json_response({"ok": False, "error": "Ruxsat yo‘q"}, status=403)
    target_id = int(data.get("target_id", 0))
    days = max(1, int(data.get("days", 30)))
    expires = (datetime.now(TZ_UZ) + timedelta(days=days)).strftime("%Y-%m-%d")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO pro_subs (user_id, expires_at, last_pro_claim) VALUES (?, ?, '') ON CONFLICT(user_id) DO UPDATE SET expires_at = ?",
            (target_id, expires, expires),
        )
        await db.commit()
    return web.json_response({"ok": True, "expires_at": expires})


# ---------------- CLANS ----------------
async def api_clans_list(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT c.id, c.name, c.tag, COUNT(cm.user_id) AS members, COALESCE(SUM(u.coins), 0) AS total_coins
            FROM clans c
            LEFT JOIN clan_members cm ON c.id = cm.clan_id
            LEFT JOIN users u ON cm.user_id = u.user_id
            GROUP BY c.id
            ORDER BY total_coins DESC
            LIMIT 25
            """
        )
        clans = [dict(r) for r in await cur.fetchall()]
        my = await (await db.execute("SELECT clan_id FROM clan_members WHERE user_id = ?", (uid,))).fetchone()
    return web.json_response({"ok": True, "clans": clans, "my_clan_id": my["clan_id"] if my else 0})


async def api_clans_create(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    name = str(data.get("name", "")).strip()[:28]
    tag = str(data.get("tag", "🕷")).strip()[:4] or "🕷"
    if len(name) < 2:
        return web.json_response({"ok": False, "error": "Klan nomini yozing!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            cur = await db.execute("INSERT INTO clans (name, tag, owner_id) VALUES (?, ?, ?)", (name, tag, uid))
            cid = cur.lastrowid
            await db.execute("INSERT OR REPLACE INTO clan_members (user_id, clan_id) VALUES (?, ?)", (uid, cid))
            await db.commit()
        except Exception:
            return web.json_response({"ok": False, "error": "Bu nomdagi klan allaqachon bor!"}, status=400)
    return web.json_response({"ok": True, "clan_id": cid})


async def api_clans_join(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    cid = int(data.get("clan_id", 0))
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR REPLACE INTO clan_members (user_id, clan_id) VALUES (?, ?)", (uid, cid))
        await db.commit()
    return web.json_response({"ok": True})


# ---------------- P2P TRANSFER & GIFTS ----------------
async def api_transfer_coins(request: web.Request) -> web.Response:
    data = await request.json()
    from_uid = int(data.get("from_user_id", 0))
    to_uid = int(data.get("to_user_id", 0))
    amount = int(data.get("amount", 0))
    if not to_uid or to_uid == from_uid or amount < 10:
        return web.json_response({"ok": False, "error": "Kamida 10 tanga va to‘g‘ri ID kiriting!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, from_uid)
        bal = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (from_uid,))).fetchone())[0]
        if not adm and bal < amount:
            return web.json_response({"ok": False, "error": "Tangangiz yetarli emas!"}, status=400)
        target = await (await db.execute("SELECT 1 FROM users WHERE user_id = ?", (to_uid,))).fetchone()
        if not target:
            return web.json_response({"ok": False, "error": "Bu ID dagi foydalanuvchi botga kirmagan!"}, status=404)
        if not adm:
            await db.execute("UPDATE users SET coins = coins - ? WHERE user_id = ?", (amount, from_uid))
        await db.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (amount, to_uid))
        await db.commit()
    return web.json_response({"ok": True, "coins": bal - amount})


async def api_send_gift(request: web.Request) -> web.Response:
    data = await request.json()
    from_uid = int(data.get("from_user_id", 0))
    from_name = str(data.get("from_name", "Do'st"))[:40]
    to_uid = int(data.get("to_user_id", 0))
    gift_id = str(data.get("gift_id", "cake"))
    gift = GIFT_CATALOG.get(gift_id)
    if not gift or not to_uid:
        return web.json_response({"ok": False, "error": "Sovg‘a va do‘stingiz ID sini tanlang!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, from_uid)
        bal = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (from_uid,))).fetchone())[0]
        if not adm and bal < gift["cost"]:
            return web.json_response({"ok": False, "error": f"Bu sovg‘a uchun {gift['cost']} tanga kerak!"}, status=400)
        if not adm:
            await db.execute("UPDATE users SET coins = coins - ? WHERE user_id = ?", (gift["cost"], from_uid))
        await db.execute(
            "INSERT INTO user_gifts (to_user_id, from_name, gift_icon, gift_name) VALUES (?, ?, ?, ?)",
            (to_uid, from_name, gift["icon"], gift["name"]),
        )
        await db.commit()
    return web.json_response({"ok": True, "coins": bal - gift["cost"]})


# ---------------- MYSTERY CASES ----------------
async def api_open_case(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    cid = str(data.get("case_id", "basic"))
    case = CASES_CATALOG.get(cid)
    if not case:
        return web.json_response({"ok": False, "error": "Sandiq topilmadi"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, uid)
        bal = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
        if not adm and bal < case["cost"]:
            return web.json_response({"ok": False, "error": f"Sandiq ochish uchun {case['cost']} tanga kerak!"}, status=400)
        won = random.choices(case["rewards"], weights=[35, 30, 20, 11, 4], k=1)[0]
        new_bal = bal if adm else (bal - case["cost"] + won)
        await db.execute("UPDATE users SET coins = ?, xp = xp + 30 WHERE user_id = ?", (new_bal, uid))
        await db.commit()
    return web.json_response({"ok": True, "won": won, "coins": new_bal, "case_name": case["name"]})


# ---------------- GLOBAL LIVE CHAT ----------------
async def api_chat_history(request: web.Request) -> web.Response:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM chat_messages ORDER BY id DESC LIMIT 40")
        msgs = [dict(r) for r in reversed(await cur.fetchall())]
    return web.json_response({"ok": True, "messages": msgs})


async def ws_global_chat(request: web.Request) -> web.WebSocketResponse:
    ws = web.WebSocketResponse(heartbeat=25)
    await ws.prepare(request)
    GLOBAL_CHAT_SOCKETS.add(ws)
    try:
        async for msg in ws:
            if msg.type == WSMsgType.TEXT:
                data = json.loads(msg.data)
                uid = int(data.get("user_id", 0))
                author = str(data.get("author_name", "Mehmon"))[:40]
                text = str(data.get("text", "")).strip()[:280]
                if not text:
                    continue
                async with aiosqlite.connect(DB_PATH) as db:
                    if await (await db.execute("SELECT 1 FROM banned_users WHERE user_id = ?", (uid,))).fetchone():
                        continue
                    pro = (await is_user_pro(db, uid))["is_pro"]
                    cur = await db.execute(
                        "INSERT INTO chat_messages (user_id, author_name, is_pro, text) VALUES (?, ?, ?, ?)",
                        (uid, author, 1 if pro else 0, text),
                    )
                    mid = cur.lastrowid
                    await db.commit()
                out = {"id": mid, "user_id": uid, "author_name": author, "is_pro": 1 if pro else 0, "text": text}
                for s in list(GLOBAL_CHAT_SOCKETS):
                    if not s.closed:
                        try:
                            await s.send_json(out)
                        except Exception:
                            pass
    finally:
        GLOBAL_CHAT_SOCKETS.discard(ws)
    return ws




# ---------------- EXTRA ADMIN POWERS: BAN/UNBAN, CLEAR CHAT, ADD ADMIN ----------------
async def is_admin_db(db, uid: int) -> bool:
    if uid in ADMIN_IDS:
        return True
    row = await (await db.execute("SELECT 1 FROM extra_admins WHERE user_id = ?", (uid,))).fetchone()
    return bool(row)


async def api_admin_ban(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id = int(data.get("admin_id", 0))
    target_id = int(data.get("target_id", 0))
    action = str(data.get("action", "ban"))  # ban | unban
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, admin_id):
            return web.json_response({"ok": False, "error": "Ruxsat yo'q"}, status=403)
        if target_id in ADMIN_IDS:
            return web.json_response({"ok": False, "error": "Asosiy adminni bloklab bo'lmaydi!"}, status=400)
        if action == "unban":
            await db.execute("DELETE FROM banned_users WHERE user_id = ?", (target_id,))
        else:
            await db.execute("INSERT OR REPLACE INTO banned_users (user_id) VALUES (?)", (target_id,))
        await db.commit()
    return web.json_response({"ok": True, "action": action, "target_id": target_id})


async def api_admin_clear_chat(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id = int(data.get("admin_id", 0))
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, admin_id):
            return web.json_response({"ok": False, "error": "Ruxsat yo'q"}, status=403)
        await db.execute("DELETE FROM chat_messages")
        await db.commit()
    return web.json_response({"ok": True})


async def api_admin_manage_admins(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id = int(data.get("admin_id", 0))
    target_id = int(data.get("target_id", 0))
    action = str(data.get("action", "add"))  # add | remove
    if admin_id not in ADMIN_IDS:
        return web.json_response({"ok": False, "error": "Faqat asosiy admin yangi admin qo'sha oladi!"}, status=403)
    async with aiosqlite.connect(DB_PATH) as db:
        if action == "remove":
            await db.execute("DELETE FROM extra_admins WHERE user_id = ?", (target_id,))
        else:
            await db.execute("INSERT OR IGNORE INTO extra_admins (user_id) VALUES (?)", (target_id,))
        await db.commit()
    return web.json_response({"ok": True, "action": action})


# ---------------- STATIC SERVING ----------------
async def serve_index(request: web.Request) -> web.FileResponse:
    return web.FileResponse(
        BASE_DIR / "index.html",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
    )


async def serve_games_js(request: web.Request) -> web.FileResponse:
    return web.FileResponse(
        BASE_DIR / "games.js",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
    )


def create_web_app(bot: Optional[Bot]) -> web.Application:
    app = web.Application()
    app["bot"] = bot
    app.router.add_get("/", serve_index)
    app.router.add_get("/index.html", serve_index)
    app.router.add_get("/games.js", serve_games_js)
    app.router.add_get("/health", lambda _: web.json_response({"status": "ok"}))

    app.router.add_post("/api/init", api_init)
    app.router.add_post("/api/tree/add", api_tree_add)
    app.router.add_post("/api/tree/clear", api_tree_clear)
    app.router.add_post("/api/quiztree/save", api_quiztree_save)
    app.router.add_get("/api/quiztree/{owner_id}", api_quiztree_get)
    app.router.add_post("/api/quiztree/guess", api_quiztree_guess)
    app.router.add_post("/api/daily/claim", api_daily_claim)
    app.router.add_post("/api/score", api_score_submit)
    app.router.add_get("/api/leaderboard", api_leaderboard)
    app.router.add_get("/api/letters", api_letters_list)
    app.router.add_post("/api/letters/send", api_letters_send)
    app.router.add_post("/api/letters/reveal", api_letters_reveal)
    app.router.add_get("/api/suggestions", api_suggestions_list)
    app.router.add_post("/api/suggestions", api_suggestions_create)
    app.router.add_post("/api/suggestions/{id}/vote", api_suggestions_vote)
    app.router.add_post("/api/rooms/create", api_create_room)
    app.router.add_get("/api/rooms/{code}", api_get_room)
    app.router.add_get("/ws/room/{code}", ws_room_handler)

    app.router.add_get("/api/admin/stats", api_admin_stats)
    app.router.add_post("/api/admin/coins", api_admin_coins)
    app.router.add_post("/api/admin/broadcast", api_admin_broadcast)
    app.router.add_get("/api/extras", api_extras_get)
    app.router.add_post("/api/wheel/spin", api_wheel_spin)
    app.router.add_post("/api/tree/skin", api_tree_skin)
    app.router.add_post("/api/promo/redeem", api_promo_redeem)
    app.router.add_post("/api/admin/promo/create", api_admin_promo_create)
    app.router.add_post("/api/quests/claim", api_quests_claim)
    app.router.add_get("/api/pro/status", api_pro_status)
    app.router.add_post("/api/pro/buy", api_pro_buy)
    app.router.add_post("/api/pro/claim", api_pro_claim)
    app.router.add_post("/api/admin/pro", api_admin_grant_pro)
    app.router.add_get("/api/clans", api_clans_list)
    app.router.add_post("/api/clans/create", api_clans_create)
    app.router.add_post("/api/clans/join", api_clans_join)
    app.router.add_post("/api/transfer", api_transfer_coins)
    app.router.add_post("/api/gifts/send", api_send_gift)
    app.router.add_post("/api/cases/open", api_open_case)
    app.router.add_get("/api/chat/history", api_chat_history)
    app.router.add_get("/ws/chat", ws_global_chat)
    app.router.add_post("/api/admin/ban", api_admin_ban)
    app.router.add_post("/api/admin/chat/clear", api_admin_clear_chat)
    app.router.add_post("/api/admin/manage", api_admin_manage_admins)
    app.router.add_delete("/api/admin/suggestions/{id}", api_admin_delete_suggestion)
    return app


async def main() -> None:
    global BOT_USERNAME
    await init_db()

    bot: Optional[Bot] = None
    dp = Dispatcher()
    dp.include_router(router)

    if BOT_TOKEN and BOT_TOKEN != "YOUR_BOT_TOKEN_HERE":
        bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
        me = await bot.get_me()
        BOT_USERNAME = me.username or ""
        logger.info("Bot ulandi: @%s", BOT_USERNAME)
    else:
        logger.warning("BOT_TOKEN o'rnatilmagan! Faqat Web Mini App serveri ishga tushmoqda.")

    app = create_web_app(bot)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logger.info("PAUK ARCHA Web Server ishga tushdi: http://0.0.0.0:%s", PORT)

    if bot:
        await dp.start_polling(bot)
    else:
        while True:
            await asyncio.sleep(3600)


if __name__ == "__main__":
    asyncio.run(main())
