import asyncio
import base64
import json
import logging
import math
import os
import random
import sqlite3
import string
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from aiohttp import WSMsgType, web
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

# =============================================================================
# BUILT-IN SQLITE ASYNC SHIM (100% Render-safe, zero external DB driver issues)
# =============================================================================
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
    def __init__(self, path: str):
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

    async def execute(self, sql: str, params=()):
        return _CursorShim(self._conn.execute(sql, params))

    async def executescript(self, sql: str):
        return _CursorShim(self._conn.executescript(sql))

    async def commit(self):
        self._conn.commit()


class _AioSqliteFallback:
    Row = sqlite3.Row

    @staticmethod
    def connect(path: str):
        return _ConnShim(path)


aiosqlite = _AioSqliteFallback()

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
PAYMENT_CARD = os.getenv("PAYMENT_CARD", "8600 0000 0000 0000 (PAUK PAY)")

# =============================================================================
# BAND 2: 44 QUIZ QUESTIONS (11 Default + 33 Reserve)
# =============================================================================
QUIZ_TREE_QUESTIONS: List[Dict[str, Any]] = [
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
    {"q": "Qaysi hayvon menga ko'proq yoqadi?", "opts": ["🐱 Mushuk", "🐶 Kuchuk", "🦁 Sher", "🦅 Burgut"]},
    # 33 Reserve Questions
    {"q": "Ertalab soat nechada uyg'onishni yoqtiraman?", "opts": ["🌅 6:00 - 7:00", "☀️ 8:00 - 9:00", "🕙 10:00 - 11:00", "🌙 Tushdan keyin"]},
    {"q": "Qaysi sport turini ko'proq yoqtiraman?", "opts": ["⚽ Futbol", "🥊 Boks / UFC", "🏀 Basketbol", "🏊 Suzish"]},
    {"q": "Qanday kino janrini ko'proq ko'raman?", "opts": ["💥 Jangari / Fantastika", "😂 Komediya", "👻 Qo'rqinchli", "🎭 Drama / Tarixiy"]},
    {"q": "Mening eng sevimli shirinligim?", "opts": ["🍫 Shokolad", "🍰 Tort / Pirojniy", "🍦 Muzqaymoq", "🍯 Asal / Halvo"]},
    {"q": "Qaysi ijtimoiy tarmoqda ko'proq o'tiraman?", "opts": ["✈️ Telegram", "📸 Instagram", "🎵 TikTok", "▶️ YouTube"]},
    {"q": "Qanday musiqa uslubini tinglayman?", "opts": ["🎤 Rep / Hip-Hop", "🎸 Pop / Estrada", "🎧 Phonk / Elektron", "🎻 Klassik / Milliy"]},
    {"q": "Qaysi mashina brendini orzu qilaman?", "opts": ["🖤 Mercedes-Benz", "💙 BMW", "⚡ Tesla", "🏎 Porsche / Lamborghini"]},
    {"q": "Menga qaysi meva ko'proq yoqadi?", "opts": ["🍉 Tarvuz", "🍓 Qulupnay", "🥭 Mango / Banan", "🍎 Olma / Uzum"]},
    {"q": "Telefonimda qaysi o'yinni ko'proq o'ynayman?", "opts": ["🔫 PUBG / Shooter", "⚽ FIFA / eFootball", "🏎 Poyga", "🧩 Mantiqiy / Boshqotirma"]},
    {"q": "Menga ko'proq qaysi ob-havo yoqadi?", "opts": ["❄️ Qor yog'ishi", "🌧 Yomg'ir", "☀️ Quyoshli iliq kun", "🌬 Salqin shamol"]},
    {"q": "Men qanday odamlar bilan tez til topishaman?", "opts": ["😄 Hazilkash", "🤝 Samimiy va ochiq", "🧠 Aqlli va bosiq", "🔥 Energiyali"]},
    {"q": "Kechki payt nima qilishni afzal ko'raman?", "opts": ["🚶 Ko'chada sayr", "☕ Kafe / do'stlar bilan", "🏠 Uyda dam olish", "💻 Ish / o'qish"]},
    {"q": "Mening eng kuchli tomonim nima?", "opts": ["⚡ Tez qaror qabul qilish", "💡 Yangi g'oyalar", "🛡 Sabr va matonat", "🗣 Odamlarni ishontirish"]},
    {"q": "Agar 1 million dollar yutsam, birinchi nima qilardim?", "opts": ["🏢 Biznes ochardim", "🏠 Uy / mashina olardim", "✈️ Dunyo kezardim", "🤲 Oila va ehson"]},
    {"q": "Qaysi o'quv fani menga yoqqan?", "opts": ["📐 Matematika / IT", "🌍 Tarix / Geografiya", "📚 Adabiyot / Tillar", "🧪 Fizika / Kimyo"]},
    {"q": "Qahva yoki choyni qanday ichaman?", "opts": ["🍬 Shirin (shakarli)", "🍵 Shakarsiz", "🍋 Limonli", "🥛 Sutli"]},
    {"q": "Men ko'proq qanday kiyinganman?", "opts": ["👟 Sport uslubida", "👔 Klassik uslubda", "🖤 Streetwear / Oversize", "😌 Oddiy va qulay"]},
    {"q": "Do'stlikda men uchun eng muhimi nima?", "opts": ["🛡 Sadoqat", "🗣 Rostgo'ylik", "🤝 Yordamga tayyorlik", "😂 Birga kulish"]},
    {"q": "Qaysi super qahramon menga ko'proq yoqadi?", "opts": ["🕷 O'rgimchak odam", "🦇 Betmen", "🦾 Temir odam", "⚡ Tor / Doktor Strenj"]},
    {"q": "Bayramlarda qayerga borishni yoqtiraman?", "opts": ["🏔 Tog'larga", "🎡 Park / saylgohga", "🏡 Uyda yaqinlar bilan", "🍽 Restoranga"]},
    {"q": "Men nimadan ko'proq qo'rqaman / yoqtirmayman?", "opts": ["🤥 Yolg'onchilikdan", "⏳ Kutishdan", "🕷 Hasharotlardan", "❄️ Qattiq sovuqdan"]},
    {"q": "Mening uyqu rejimim qanday?", "opts": ["🦉 Boyqush (kech uxlayman)", "🐦 Erta turuvchi", "😴 Istalgan payt uxlayman", "⚡ Kam uxlayman"]},
    {"q": "Qaysi shahar menga ko'proq yoqadi?", "opts": ["🌆 Toshkent", "🕌 Samarqand / Buxoro", "🌳 Farg'ona / Marg'ilon", "🏔 Chimyon / Zomin"]},
    {"q": "Men biror ish boshlasam...", "opts": ["🚀 Darhol kirishaman", "📋 Avval reja tuzaman", "🤝 Jamoa yig'aman", "⏳ Oxirigacha o'ylayman"]},
    {"q": "Menga qaysi gul ko'proq yoqadi?", "opts": ["🌹 Atirgul", "🌷 Lola", "🌻 Kungaboqar", "🌸 Sakura"]},
    {"q": "Agar vaqt mashinam bo'lsa, qayerga uchardim?", "opts": ["🚀 Kelajakka", "🏛 O'tmishga", "👶 Bolaligimga", "⏸ Vaqtni to'xtatardim"]},
    {"q": "Men uchun ideal dam olish kuni qanday?", "opts": ["🏕 Tabiat qo'ynida", "🛋 Divanda kino va pitsa", "🛍 Shopping va sayr", "🎮 Kuni bo'yi o'yin"]},
    {"q": "Qaysi tilni o'rganishni xohlayman?", "opts": ["🇬🇧 Ingliz tili", "🇸🇦 Arab tili", "🇰🇷 Koreys / Yapon", "🇪🇸 Ispan / Fransuz"]},
    {"q": "Menga qaysi raqam omad keltiradi deb o'ylayman?", "opts": ["7️⃣ 7", "1️⃣ 1", "9️⃣ 9", "🍀 Farqi yo'q"]},
    {"q": "Sovuq kunda meni nima isitadi?", "opts": ["☕ Issiq choy / kofe", "🍲 Issiq sho'rva", "🔥 Kamin / pechka", "🤗 Yaqinlar mehri"]},
    {"q": "Men haqimda ko'pchilik bilmaydigan jihat?", "opts": ["🎨 Ijodkorligim", "🧠 Juda sezgirligim", "🔥 Juda qat'iyatliligim", "🤫 Sir saqlashim"]},
    {"q": "Yangi yil archasiga birinchi nimani osardim?", "opts": ["⭐ Katta Yulduz", "🕷 PAUK bezagi", "🎁 Sovg'a qutisi", "💡 Chiroqlar"]},
    {"q": "2027-yildan eng katta kutishim?", "opts": ["❤️ Baxt va tinchlik", "💰 Moliyaviy erkinlik", "🏆 Katta g'alabalar", "✨ Mo'jizalar"]},
]

# =============================================================================
# BAND 5, 6, 8: PRO BADGES, AVATARS, SKINS, ATMOSPHERES, SHOP, 77 PREMIUM EMOJIS
# =============================================================================
PRO_BADGES = [
    {"id": "b1", "icon": "💎", "name": "Olmos Qiroli"},
    {"id": "b2", "icon": "👑", "name": "Imperator"},
    {"id": "b3", "icon": "🕷", "name": "PAUK Boss"},
    {"id": "b4", "icon": "⚡", "name": "Chaqmoq"},
    {"id": "b5", "icon": "🔥", "name": "Olovli"},
    {"id": "b6", "icon": "🐉", "name": "Ajdaho"},
    {"id": "b7", "icon": "❄️", "name": "Muz Lordi"},
    {"id": "b8", "icon": "🦅", "name": "Burgut"},
    {"id": "b9", "icon": "🌟", "name": "Super Yulduz"},
    {"id": "b10", "icon": "🎭", "name": "Sirli Niqob"},
    {"id": "b11", "icon": "🏆", "name": "Chempion"},
]

AVATARS = [
    {"id": "av1", "icon": "🧑‍🎄", "name": "Santa", "pro": False},
    {"id": "av2", "icon": "⛄", "name": "Qorbobo", "pro": False},
    {"id": "av3", "icon": "🐱", "name": "Mushukcha", "pro": False},
    {"id": "av4", "icon": "🕷", "name": "PAUK Agent", "pro": True},
    {"id": "av5", "icon": "👑", "name": "Qirol", "pro": True},
    {"id": "av6", "icon": "🥷", "name": "Kiber Ninja", "pro": True},
    {"id": "av7", "icon": "🐉", "name": "Oltin Ajdaho", "pro": True},
]

TREE_SKINS = {
    "classic": {"name": "🌲 Klassik Qishki", "pro": False, "cost": 0},
    "ice_silver": {"name": "❄️ Muzli Kumush", "pro": False, "cost": 0},
    "pauk_neon": {"name": "🕷 PAUK Neon", "pro": True, "cost": 12},
    "gold_royal": {"name": "👑 Oltin Qirollik", "pro": True, "cost": 15},
    "cyberpunk": {"name": "🔮 Kiberpunk", "pro": True, "cost": 14},
    "phoenix": {"name": "🔥 Olovli Feniks", "pro": True, "cost": 16},
    "sakura": {"name": "🌸 Sakurali Archa", "pro": True, "cost": 14},
    "diamond": {"name": "💎 Kristall Olmos", "pro": True, "cost": 20},
    "galaxy": {"name": "🌌 Galaktika", "pro": True, "cost": 22},
}

ATMOSPHERES = {
    "snow": {"name": "❄️ Qishki Qor", "pro": False, "diamond_cost": 0},
    "gold": {"name": "✨ Oltin Uchqun", "pro": True, "diamond_cost": 17},
    "aurora": {"name": "🌌 Shimoliy Yog‘du", "pro": True, "diamond_cost": 19},
}

SHOP_PACKAGES = {
    "dia_25": {"title": "💎 25 Olmos", "price": "15 000 so'm", "diamonds": 25, "coins": 0, "pro_days": 0},
    "dia_60": {"title": "💎 60 Olmos", "price": "32 000 so'm", "diamonds": 60, "coins": 0, "pro_days": 0},
    "dia_150": {"title": "💎 150 Olmos", "price": "70 000 so'm", "diamonds": 150, "coins": 0, "pro_days": 0},
    "coin_500": {"title": "🪙 500 Tanga", "price": "10 000 so'm", "diamonds": 0, "coins": 500, "pro_days": 0},
    "coin_2000": {"title": "🪙 2000 Tanga", "price": "35 000 so'm", "diamonds": 0, "coins": 2000, "pro_days": 0},
    "pro_30": {"title": "👑 PRO Obuna (30 kun)", "price": "25 000 so'm", "diamonds": 10, "coins": 200, "pro_days": 30},
}

# 77 Premium Collectible Emojis
_RAW_EMOJIS_77 = [
    ("🧸", "Yumshoq Ayiqcha", 5, "Oddiy"), ("💝", "Yurakcha Quti", 6, "Oddiy"), ("💍", "Olmos Uzuk", 25, "Epik"),
    ("🌹", "Qizil Atirgul", 7, "Oddiy"), ("👑", "Qirol Toji", 45, "Afsonaviy"), ("🚀", "Kosmik Raketa", 30, "Epik"),
    ("🕷", "Oltin Pauk", 50, "Afsonaviy"), ("💎", "Sof Olmos", 40, "Afsonaviy"), ("🎂", "Bayram Torti", 8, "Oddiy"),
    ("🍾", "Shampan", 10, "Oddiy"), ("🎁", "Sirli Sovg‘a", 9, "Oddiy"), ("🎀", "Pushti Bantik", 5, "Oddiy"),
    ("🍭", "Shirinlik", 5, "Oddiy"), ("🍫", "Shokolad", 6, "Oddiy"), ("🍓", "Qulupnay", 6, "Oddiy"),
    ("🍒", "Olcha", 6, "Oddiy"), ("🦋", "Moviy Kapalak", 12, "Noyob"), ("🦄", "Yakkashox", 28, "Epik"),
    ("🐉", "Oltin Ajdaho", 60, "Afsonaviy"), ("🦅", "Burgut", 20, "Noyob"), ("🦁", "Sher", 24, "Epik"),
    ("🐺", "Bo‘ri", 18, "Noyob"), ("🦊", "Tulki", 14, "Noyob"), ("🐼", "Panda", 15, "Noyob"),
    ("🐯", "Yo‘lbars", 22, "Epik"), ("🐸", "Omad Qurbaqasi", 11, "Noyob"), ("🐝", "Asalari", 8, "Oddiy"),
    ("🐢", "Toshbaqa", 9, "Oddiy"), ("🐬", "Delfin", 16, "Noyob"), ("🦈", "Akula", 25, "Epik"),
    ("🔥", "Olov", 15, "Noyob"), ("⚡", "Chaqmoq", 18, "Noyob"), ("❄️", "Qor Parchasi", 10, "Oddiy"),
    ("🌈", "Kamalak", 14, "Noyob"), ("☀️", "Quyosh", 16, "Noyob"), ("🌙", "Yarim Oy", 18, "Noyob"),
    ("⭐", "Oltin Yulduz", 12, "Noyob"), ("🌟", "Porloq Yulduz", 20, "Epik"), ("💫", "Kometalar", 22, "Epik"),
    ("🎇", "Mushakbozlik", 15, "Noyob"), ("🎆", "Yangi Yil Saluti", 18, "Noyob"), ("🎄", "Bayram Archasi", 15, "Noyob"),
    ("⛄", "Qorbobo", 12, "Noyob"), ("🎅", "Santa", 20, "Epik"), ("🎭", "Teatr Niqobi", 16, "Noyob"),
    ("🎨", "Rassom Palitrasi", 12, "Noyob"), ("🎸", "Elektro Gitara", 22, "Epik"), ("🎧", "Pro Quloqchin", 20, "Epik"),
    ("🎮", "Geympad", 24, "Epik"), ("🕹️", "Retro Joystik", 18, "Noyob"), ("🏆", "Chempion Kubogi", 55, "Afsonaviy"),
    ("🥇", "Oltin Medal", 35, "Epik"), ("🎖️", "Faxriy Orden", 32, "Epik"), ("🎗️", "Oltin Lenta", 10, "Oddiy"),
    ("🔮", "Sehrli Shar", 28, "Epik"), ("🪄", "Sehrli Tayoqcha", 26, "Epik"), ("🧿", "Ko‘zmunchoq", 19, "Noyob"),
    ("🪩", "Disko Shar", 22, "Epik"), ("🏎️", "Sportkar", 65, "Afsonaviy"), ("🛸", "Uchar Likopcha", 45, "Afsonaviy"),
    ("✈️", "Samolyot", 30, "Epik"), ("🛥️", "Yaxta", 70, "Afsonaviy"), ("🏰", "Qirollik Qal'asi", 80, "Afsonaviy"),
    ("🗽", "Ozodlik Haykali", 40, "Afsonaviy"), ("🗼", "Eyfel Minorasi", 35, "Epik"), ("⌚", "Oltin Soat", 50, "Afsonaviy"),
    ("📱", "Flagman Smartfon", 45, "Afsonaviy"), ("💻", "Pro Noutbuk", 55, "Afsonaviy"), ("📸", "Kamera", 22, "Epik"),
    ("💰", "Pul Qopi", 60, "Afsonaviy"), ("💵", "Dollar", 30, "Epik"), ("🪙", "Oltin Tanga", 12, "Noyob"),
    ("⚔️", "Ikki Qilich", 28, "Epik"), ("🛡️", "Qalqon", 24, "Epik"), ("🧬", "DNK", 20, "Noyob"),
    ("🥷", "Ninja", 35, "Epik"), ("👽", "O‘zga Sayyoralik", 32, "Epik"),
]
PREMIUM_EMOJIS_77 = [
    {"id": f"pe_{i+1}", "icon": ic, "name": nm, "price": pr, "rarity": rar}
    for i, (ic, nm, pr, rar) in enumerate(_RAW_EMOJIS_77)
]
PREMIUM_EMOJIS_MAP = {e["id"]: e for e in PREMIUM_EMOJIS_77}

# =============================================================================
# DATABASE INIT + SAFE MIGRATIONS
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
                diamonds INTEGER DEFAULT 5,
                xp INTEGER DEFAULT 0,
                games_played INTEGER DEFAULT 0,
                daily_streak INTEGER DEFAULT 0,
                last_daily TEXT DEFAULT '',
                referred_by INTEGER DEFAULT 0,
                referrals_count INTEGER DEFAULT 0,
                tree_theme TEXT DEFAULT 'classic',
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
                questions_json TEXT DEFAULT '[]',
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
                owned_skins TEXT DEFAULT '["classic","ice_silver"]',
                active_skin TEXT DEFAULT 'classic',
                owned_atmos TEXT DEFAULT '["snow"]',
                active_atmos TEXT DEFAULT 'snow',
                avatar TEXT DEFAULT '🧑‍🎄',
                pro_badge TEXT DEFAULT '💎',
                status_emoji TEXT DEFAULT '',
                owned_emojis TEXT DEFAULT '[]',
                last_wheel_date TEXT DEFAULT '',
                wheel_spins_today INTEGER DEFAULT 0,
                quests_claimed TEXT DEFAULT '{}'
            );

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
                badge TEXT DEFAULT '',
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

            CREATE TABLE IF NOT EXISTS shop_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                package_id TEXT NOT NULL,
                package_title TEXT NOT NULL,
                price TEXT NOT NULL,
                receipt_b64 TEXT DEFAULT '',
                note TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        # Safe migrations if upgrading from v1-v3 DB
        for alter_sql in [
            "ALTER TABLE users ADD COLUMN diamonds INTEGER DEFAULT 5",
            "ALTER TABLE quiz_trees ADD COLUMN questions_json TEXT DEFAULT '[]'",
            "ALTER TABLE user_extras ADD COLUMN owned_atmos TEXT DEFAULT '[\"snow\"]'",
            "ALTER TABLE user_extras ADD COLUMN active_atmos TEXT DEFAULT 'snow'",
            "ALTER TABLE user_extras ADD COLUMN avatar TEXT DEFAULT '🧑‍🎄'",
            "ALTER TABLE user_extras ADD COLUMN pro_badge TEXT DEFAULT '💎'",
            "ALTER TABLE user_extras ADD COLUMN status_emoji TEXT DEFAULT ''",
            "ALTER TABLE user_extras ADD COLUMN owned_emojis TEXT DEFAULT '[]'",
            "ALTER TABLE chat_messages ADD COLUMN badge TEXT DEFAULT ''",
        ]:
            try:
                await db.execute(alter_sql)
            except Exception:
                pass
        await db.execute("INSERT OR IGNORE INTO promocodes (code, reward, max_uses) VALUES ('PAUK2027', 300, 1000)")
        await db.commit()


async def is_admin_db(db, uid: int) -> bool:
    if uid in ADMIN_IDS:
        return True
    row = await (await db.execute("SELECT 1 FROM extra_admins WHERE user_id = ?", (uid,))).fetchone()
    return bool(row)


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


async def ensure_user(user_id: int, full_name: str = "Mehmon", username: str = "", ref_by: int = 0) -> Dict[str, Any]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))).fetchone()
        if not row:
            valid_ref = ref_by if (ref_by and ref_by != user_id) else 0
            start_coins = 200 if valid_ref else 150
            await db.execute(
                "INSERT INTO users (user_id, username, full_name, coins, diamonds, referred_by) VALUES (?, ?, ?, ?, 5, ?)",
                (user_id, username or "", full_name or "Foydalanuvchi", start_coins, valid_ref),
            )
            if valid_ref:
                await db.execute(
                    "UPDATE users SET coins = coins + 100, referrals_count = referrals_count + 1 WHERE user_id = ?",
                    (valid_ref,),
                )
            await db.commit()
            row = await (await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))).fetchone()
        else:
            if full_name and full_name != "Mehmon" and (row["full_name"] != full_name or row["username"] != (username or "")):
                await db.execute(
                    "UPDATE users SET full_name = ?, username = ? WHERE user_id = ?",
                    (full_name, username or "", user_id),
                )
                await db.commit()
                row = await (await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))).fetchone()
        return dict(row)


# =============================================================================
# TELEGRAM BOT: KEYBOARDS, INLINE SHARE CARD (BAND 3), GROUP GAMES (BAND 7 MAFIA)
# =============================================================================
router = Router()

MAFIA_GAMES: Dict[int, Dict[str, Any]] = {}
WORD_CHAINS: Dict[int, Dict[str, Any]] = {}
GROUP_QUIZZES: Dict[int, Dict[str, Any]] = {}
ADMIN_STATE: Dict[int, str] = {}
SPONSOR_CHANNELS: List[str] = []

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
]


def get_webapp_keyboard(start_param: str = "") -> InlineKeyboardMarkup:
    sep0 = "&" if "?" in WEBAPP_URL else "?"
    url = f"{WEBAPP_URL}{sep0}v=8"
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


def get_admin_reply_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Statistika"), KeyboardButton(text="📣 Reklama")],
            [KeyboardButton(text="📢 Kanallar"), KeyboardButton(text="🤖 Botlar")],
            [KeyboardButton(text="🎄 Archa"), KeyboardButton(text="⬅️ Asosiy menyu")],
        ],
        resize_keyboard=True,
    )


def get_tree_invite_kb(owner_id: int) -> InlineKeyboardMarkup:
    sep0 = "&" if "?" in WEBAPP_URL else "?"
    url = f"{WEBAPP_URL}{sep0}v=8&startapp=tree_{owner_id}"
    btn = (
        InlineKeyboardButton(text="🎄 Archaga kirish", url=f"https://t.me/{BOT_USERNAME}?start=tree_{owner_id}")
        if BOT_USERNAME
        else InlineKeyboardButton(text="🎄 Archaga kirish", web_app=WebAppInfo(url=url))
    )
    return InlineKeyboardMarkup(inline_keyboard=[[btn]])


@router.inline_query()
async def inline_tree_share(query: InlineQuery) -> None:
    q = (query.query or "").strip()
    uid = query.from_user.id
    name = query.from_user.full_name
    if q.startswith("tree_") and q[5:].isdigit():
        uid = int(q[5:])
    kb = get_tree_invite_kb(uid)
    banner = f"{WEBAPP_URL}/tree_card.svg"
    results = [
        InlineQueryResultArticle(
            id=f"tree_{uid}_{int(time.time())}",
            title="🎄 Mening 11 savollik Archamni beza!",
            description="Chiroyli rasm va 'Archaga kirish' tugmasi bilan yuborish",
            input_message_content=InputTextMessageContent(
                message_text=(
                    f"🎄✨ <b>{name}</b> sizni o‘zining Yangi Yil 3D Archasiga taklif qildi!\n\n"
                    f"❓ <i>«Meni qanchalik yaxshi bilasan? 11 ta savolga javob berib sinab ko‘r — "
                    f"qancha ko‘p topsang, isming archada shuncha balandga osiladi!»</i> 👇"
                ),
                parse_mode=ParseMode.HTML,
            ),
            reply_markup=kb,
            thumbnail_url=banner if WEBAPP_URL.startswith("https://") else None,
        )
    ]
    await query.answer(results, cache_time=5, is_personal=True)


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
            "• /mafia — 🕵️‍♂️ Kengaytirilgan Mafiya (10 ta rol: Don, Manyak, Go'zal, Qo'riqchi, Kamikadze, Jurnalist!)\n"
            "• /soz — 🔤 So'z zanjiri\n"
            "• /viktorina — 🧠 Guruh viktorinasi\n"
            "• /stopgame — ⛔ To'xtatish",
            parse_mode=ParseMode.HTML,
        )
        return

    if start_param.startswith("tree_"):
        await message.answer(
            "🎄✨ <b>Do‘stingiz sizni 11 savollik Archasiga taklif qildi!</b>\n\n"
            "Savollarga javob bering — qancha ko‘p topsangiz, ismingiz uning 3D archasida shuncha balandroqqa osiladi!",
            reply_markup=get_webapp_keyboard(start_param),
            parse_mode=ParseMode.HTML,
        )
        return

    text = (
        f"🎄🕷 <b>Salom, {user.full_name if user else 'do‘stim'}! PAUK ARCHA v4.0 ga xush kelibsiz!</b>\n\n"
        "• 🌲 <b>Premium 3D Archa</b> — 9 xil dizayn, 3 atmosfera, ismli do‘st o‘yinchoqlari\n"
        "• 📝 <b>11 + 33 Savol</b> — do‘stlar testi va chiroyli taklif kartochkasi\n"
        "• 💎 <b>Olmos & 77 Premium Emoji</b> — PRO obuna, 11 ta nishon, 7 ta avatarka\n"
        "• 🎮 <b>73 ta o'yin</b> — Rekord, 2 kishilik, 4 fasl, Solo, Online va Guruh Mafiyasi\n\n"
        "Pastdagi tugmani bosib ilovani oching 👇"
    )
    await message.answer(text, reply_markup=get_webapp_keyboard(start_param), parse_mode=ParseMode.HTML)


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    uid = message.from_user.id if message.from_user else 0
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, uid):
            await message.answer(
                f"⛔ Bu buyruq faqat adminlar uchun.\n\n"
                f"🆔 Sizning Telegram ID: <code>{uid}</code>\n"
                f"Admin bo'lish uchun shu raqamni Render → Environment → <b>ADMIN_IDS</b> ga kiriting!",
                parse_mode=ParseMode.HTML,
            )
            return
        u_cnt = (await (await db.execute("SELECT COUNT(*) FROM users")).fetchone())[0]
        p_cnt = (await (await db.execute("SELECT COUNT(*) FROM shop_orders WHERE status = 'pending'")).fetchone())[0]
    await message.answer(
        f"🛡 <b>PAUK ARCHA Admin Panel</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{u_cnt}</b>\n"
        f"🧾 Kutilayotgan cheklar: <b>{p_cnt}</b>\n"
        f"♾️ Admin balansi: <b>Cheksiz 🪙 & 💎</b>",
        reply_markup=get_admin_reply_kb(),
        parse_mode=ParseMode.HTML,
    )


@router.message(F.text == "📊 Statistika")
async def btn_admin_stats(message: Message) -> None:
    if not message.from_user:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, message.from_user.id):
            return
        u_cnt = (await (await db.execute("SELECT COUNT(*) FROM users")).fetchone())[0]
        l_cnt = (await (await db.execute("SELECT COUNT(*) FROM secret_letters")).fetchone())[0]
        s_cnt = (await (await db.execute("SELECT COUNT(*) FROM suggestions")).fetchone())[0]
        o_cnt = (await (await db.execute("SELECT COUNT(*) FROM ornaments")).fetchone())[0]
        p_cnt = (await (await db.execute("SELECT COUNT(*) FROM shop_orders WHERE status = 'pending'")).fetchone())[0]
    await message.answer(
        f"📊 <b>PAUK ARCHA — Jonli Statistika</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{u_cnt}</b>\n"
        f"🎄 O'yinchoqlar: <b>{o_cnt}</b>\n"
        f"✉️ Yashirin xatlar: <b>{l_cnt}</b>\n"
        f"💡 Takliflar: <b>{s_cnt}</b>\n"
        f"🧾 Kutilayotgan cheklar: <b>{p_cnt}</b>",
        reply_markup=get_admin_reply_kb(),
        parse_mode=ParseMode.HTML,
    )


@router.message(F.text == "📣 Reklama")
async def btn_admin_broadcast(message: Message) -> None:
    if not message.from_user:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, message.from_user.id):
            return
    ADMIN_STATE[message.from_user.id] = "broadcast"
    await message.answer("📣 Barcha foydalanuvchilarga yuboriladigan matnni yozing:")


@router.message(F.text == "📢 Kanallar")
async def btn_admin_channels(message: Message) -> None:
    if not message.from_user:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, message.from_user.id):
            return
    ADMIN_STATE[message.from_user.id] = "add_channel"
    ch_list = "\n".join(f"• {c}" for c in SPONSOR_CHANNELS) or "Hozircha kanallar yo'q."
    await message.answer(f"📢 <b>Kanallar:</b>\n{ch_list}\n\nYangi kanal qo'shish: <code>@kanal</code> (tozalash: <code>clear</code>)", parse_mode=ParseMode.HTML)


@router.message(F.text == "🤖 Botlar")
async def btn_admin_bots(message: Message) -> None:
    if not message.from_user:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, message.from_user.id):
            return
    await message.answer(f"🤖 @{BOT_USERNAME or 'bot'}\n🌐 <code>{WEBAPP_URL}</code>", parse_mode=ParseMode.HTML)


@router.message(F.text == "🎄 Archa")
async def btn_admin_archa(message: Message) -> None:
    await message.answer("🎄🕷 <b>PAUK ARCHA</b>:", reply_markup=get_webapp_keyboard(), parse_mode=ParseMode.HTML)


@router.message(F.text == "⬅️ Asosiy menyu")
async def btn_back_main(message: Message) -> None:
    if message.from_user:
        ADMIN_STATE.pop(message.from_user.id, None)
    await cmd_start(message)


# Shop receipt approve/reject inline callbacks in Bot Chat
@router.callback_query(F.data.startswith("order_ok:") | F.data.startswith("order_no:"))
async def cb_shop_order(call: CallbackQuery, bot: Bot) -> None:
    action, oid_s = call.data.split(":")
    oid = int(oid_s)
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, call.from_user.id):
            await call.answer("Faqat admin!", show_alert=True)
            return
        db.row_factory = aiosqlite.Row
        order = await (await db.execute("SELECT * FROM shop_orders WHERE id = ?", (oid,))).fetchone()
        if not order or order["status"] != "pending":
            await call.answer("Bu buyurtma allaqachon ko'rib chiqilgan.", show_alert=True)
            return
        if action == "order_ok":
            pkg = SHOP_PACKAGES.get(order["package_id"], {})
            await db.execute(
                "UPDATE users SET coins = coins + ?, diamonds = diamonds + ? WHERE user_id = ?",
                (pkg.get("coins", 0), pkg.get("diamonds", 0), order["user_id"]),
            )
            if pkg.get("pro_days", 0) > 0:
                expires = (datetime.now(TZ_UZ) + timedelta(days=pkg["pro_days"])).strftime("%Y-%m-%d")
                await db.execute(
                    "INSERT INTO pro_subs (user_id, expires_at, last_pro_claim) VALUES (?, ?, '') ON CONFLICT(user_id) DO UPDATE SET expires_at = ?",
                    (order["user_id"], expires, expires),
                )
            await db.execute("UPDATE shop_orders SET status = 'approved' WHERE id = ?", (oid,))
            await db.commit()
            try:
                await bot.send_message(order["user_id"], f"✅ <b>To'lovingiz tasdiqlandi!</b>\n📦 {order['package_title']} hisobingizga o'tkazildi!", parse_mode=ParseMode.HTML)
            except Exception:
                pass
            await call.message.edit_caption(caption=(call.message.caption or "") + "\n\n✅ <b>TASDIQLANDI!</b>", parse_mode=ParseMode.HTML) if call.message.photo else await call.message.edit_text((call.message.text or "") + "\n\n✅ <b>TASDIQLANDI!</b>", parse_mode=ParseMode.HTML)
        else:
            await db.execute("UPDATE shop_orders SET status = 'rejected' WHERE id = ?", (oid,))
            await db.commit()
            try:
                await bot.send_message(order["user_id"], f"❌ <b>Chekingiz rad etildi</b> ({order['package_title']}). Iltimos, to'g'ri chek yuboring.", parse_mode=ParseMode.HTML)
            except Exception:
                pass
            await call.message.edit_caption(caption=(call.message.caption or "") + "\n\n❌ <b>RAD ETILDI</b>", parse_mode=ParseMode.HTML) if call.message.photo else await call.message.edit_text((call.message.text or "") + "\n\n❌ <b>RAD ETILDI</b>", parse_mode=ParseMode.HTML)
    await call.answer("Bajarildi!")


@router.message(F.chat.type == "private", F.text)
async def handle_admin_input(message: Message, bot: Bot) -> None:
    if not message.from_user:
        return
    state = ADMIN_STATE.get(message.from_user.id)
    if not state or (message.text or "").startswith("/"):
        return
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, message.from_user.id):
            return
        ADMIN_STATE.pop(message.from_user.id, None)
        text = (message.text or "").strip()
        if state == "broadcast":
            uids = [r[0] for r in await (await db.execute("SELECT user_id FROM users")).fetchall()]
            sent = 0
            for u in uids:
                try:
                    await bot.send_message(u, text, parse_mode=ParseMode.HTML)
                    sent += 1
                except Exception:
                    pass
            await message.answer(f"✅ Xabar <b>{sent}</b> kishiga yuborildi!", reply_markup=get_admin_reply_kb(), parse_mode=ParseMode.HTML)
        elif state == "add_channel":
            if text.lower() == "clear":
                SPONSOR_CHANNELS.clear()
                await message.answer("🧹 Tozalandi.", reply_markup=get_admin_reply_kb())
            else:
                SPONSOR_CHANNELS.append(text)
                await message.answer(f"✅ Qo'shildi: {text}", reply_markup=get_admin_reply_kb())


# =============================================================================
# BAND 7: ENHANCED MAFIA WITH 10 ROLES (+6 NEW ROLES!)
# =============================================================================
ROLE_DESCRIPTIONS = {
    "Don": "🎩 Mafiya boshlig'i. Kechasi o'lja tanlaysiz; Komissarga tinch aholi bo'lib ko'rinasiz!",
    "Mafiya": "🩸 Mafiya a'zosi. Kechasi qurbon tanlaysiz.",
    "Manyak": "🔪 Yolg'iz qotil! Har kecha mustaqil ravishda 1 kishini o'ldirasiz. Oxirida yolg'iz qolsangiz yutasiz!",
    "Doktor": "💉 Shifokor. Kechasi 1 kishini (yoki o'zingizni) o'limdan saqlab qolasiz.",
    "Komissar": "🔍 Tergovchi. Kechasi 1 kishini tekshirib Mafiya/Manyakligini bilib olasiz (Don ko'rinmaydi!).",
    "Go'zal": "💋 Kecha mehmoni. Tanlagan o'yinchingizni chalg'itib, tungi harakatini bloklaysiz!",
    "Qo'riqchi": "🛡 Tan-soqchi. Tanlagan odamingizga hujum bo'lsa, o'zingiz jon fido qilib uni qutqarasiz!",
    "Jurnalist": "🕵️‍♀️ Kechasi 2 kishini tekshirasiz — ular bir jamoadami yoki yo'qligini bilib olasiz!",
    "Kamikadze": "💣 Kunduzi ovoz berishda sizni haydashsa, o'zingiz bilan bitta o'yinchini portlatib ketasiz!",
    "Tinch aholi": "🧑 Oddiy shahar fuqarosi. Kunduzi mafiyani topishga yordam bering!",
}


@router.message(Command("mafia"))
async def cmd_mafia(message: Message) -> None:
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("🕵️‍♂️ Mafiya guruhlarda o'ynaladi! Botni guruhga qo'shib /mafia yozing.")
        return
    cid = message.chat.id
    if cid in MAFIA_GAMES and MAFIA_GAMES[cid]["status"] != "finished":
        await message.answer("🕵️‍♂️ Guruhda Mafiya ketmoqda! To'xtatish: /stopgame")
        return
    MAFIA_GAMES[cid] = {"status": "lobby", "players": {}, "roles": {}, "alive": set(), "night_actions": {}, "votes": {}, "journal": []}
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Qo'shilish", callback_data=f"mafia_join:{cid}")],
        [InlineKeyboardButton(text="▶️ Boshlash (min 4 kishi)", callback_data=f"mafia_start:{cid}")],
    ])
    await message.answer(
        "🕵️‍♂️ <b>KENGAYTIRILGAN MAFIYA (10 TA ROL)!</b>\n\n"
        "Rollar: 🎩 Don, 🩸 Mafiya, 🔪 Manyak, 💉 Doktor, 🔍 Komissar, 💋 Go'zal, 🛡 Qo'riqchi, 🕵️‍♀️ Jurnalist, 💣 Kamikadze, 🧑 Tinch aholi.\n"
        "⚠️ Rollarni olish uchun botga shaxsiy chatda /start bosgan bo'ling!",
        reply_markup=kb, parse_mode=ParseMode.HTML,
    )


@router.callback_query(F.data.startswith("mafia_join:"))
async def cb_mafia_join(call: CallbackQuery) -> None:
    cid = int(call.data.split(":")[1])
    g = MAFIA_GAMES.get(cid)
    if not g or g["status"] != "lobby":
        await call.answer("Yig'ilish tugagan.", show_alert=True)
        return
    u = call.from_user
    if u.id in g["players"]:
        await call.answer("Siz ro'yxatdasiz!", show_alert=True)
        return
    g["players"][u.id] = u.full_name
    names = "\n".join(f"{i+1}. {n}" for i, n in enumerate(g["players"].values()))
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"➕ Qo'shilish ({len(g['players'])})", callback_data=f"mafia_join:{cid}")],
        [InlineKeyboardButton(text="▶️ Boshlash", callback_data=f"mafia_start:{cid}")],
    ])
    await call.message.edit_text(f"🕵️‍♂️ <b>MAFIYA — RO'YXAT</b>\n\n{names}", reply_markup=kb, parse_mode=ParseMode.HTML)
    await call.answer("Qo'shildingiz!")


@router.callback_query(F.data.startswith("mafia_start:"))
async def cb_mafia_start(call: CallbackQuery, bot: Bot) -> None:
    cid = int(call.data.split(":")[1])
    g = MAFIA_GAMES.get(cid)
    if not g or g["status"] != "lobby":
        return
    uids = list(g["players"].keys())
    if len(uids) < 4:
        await call.answer("Kamida 4 kishi kerak!", show_alert=True)
        return
    random.shuffle(uids)
    n = len(uids)
    pool = ["Don", "Doktor", "Komissar", "Go'zal"]
    if n >= 5:
        pool.append("Qo'riqchi")
    if n >= 6:
        pool.append("Manyak")
    if n >= 7:
        pool.append("Jurnalist")
    if n >= 8:
        pool.append("Kamikadze")
    if n >= 9:
        pool.append("Mafiya")
    while len(pool) < n:
        pool.append("Tinch aholi")
    random.shuffle(pool)

    g["status"] = "night"
    g["alive"] = set(uids)
    for uid, role in zip(uids, pool):
        g["roles"][uid] = role
        try:
            await bot.send_message(uid, f"🕵️‍♂️ <b>Sizning rolingiz: {role}</b>\n\n{ROLE_DESCRIPTIONS[role]}", parse_mode=ParseMode.HTML)
        except Exception:
            pass
    await call.message.edit_text(f"🌙 <b>TUN TUSHDI!</b> ({n} o'yinchi)\nRollar shaxsiy chatga yuborildi. Tungi harakatlar boshlandi...", parse_mode=ParseMode.HTML)
    await send_mafia_night_prompts(cid, bot)


async def send_mafia_night_prompts(cid: int, bot: Bot) -> None:
    g = MAFIA_GAMES.get(cid)
    if not g:
        return
    g["night_actions"] = {}
    g["journal"] = []
    alive = list(g["alive"])
    act_map = {
        "Don": "mafia_kill", "Mafiya": "mafia_kill", "Manyak": "maniac_kill",
        "Doktor": "heal", "Komissar": "check", "Go'zal": "block",
        "Qo'riqchi": "guard", "Jurnalist": "journal",
    }
    for uid in alive:
        role = g["roles"][uid]
        act = act_map.get(role)
        if not act:
            continue
        btns = [
            [InlineKeyboardButton(text=g["players"][t], callback_data=f"mafia_act:{cid}:{act}:{t}")]
            for t in alive if (role == "Doktor" or t != uid)
        ]
        try:
            await bot.send_message(uid, f"🌙 <b>{role}</b> — kimni tanlaysiz?", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns), parse_mode=ParseMode.HTML)
        except Exception:
            pass
    asyncio.create_task(resolve_mafia_night_later(cid, bot))


@router.callback_query(F.data.startswith("mafia_act:"))
async def cb_mafia_act(call: CallbackQuery) -> None:
    _, cid_s, act, target_s = call.data.split(":")
    cid, target = int(cid_s), int(target_s)
    g = MAFIA_GAMES.get(cid)
    if not g or g["status"] != "night":
        await call.answer("Tun tugagan.", show_alert=True)
        return
    if act == "journal":
        if target not in g["journal"]:
            g["journal"].append(target)
        if len(g["journal"]) < 2:
            await call.answer("1-kishi tanlandi, endi 2-kishini tanlang!")
            return
        u1, u2 = g["journal"][0], g["journal"][1]
        r1 = "bad" if g["roles"][u1] in ("Don", "Mafiya") else ("maniac" if g["roles"][u1] == "Manyak" else "good")
        r2 = "bad" if g["roles"][u2] in ("Don", "Mafiya") else ("maniac" if g["roles"][u2] == "Manyak" else "good")
        same = "✅ Bir jamoada!" if r1 == r2 else "❌ Turli jamoalarda!"
        await call.message.edit_text(f"🕵️‍♀️ <b>{g['players'][u1]}</b> va <b>{g['players'][u2]}</b>: {same}", parse_mode=ParseMode.HTML)
        return

    g["night_actions"][act] = (call.from_user.id, target)
    if act == "check":
        role = g["roles"].get(target, "Tinch aholi")
        res = "🔴 XAVFLI (Mafiya/Manyak)!" if role in ("Mafiya", "Manyak") else "🟢 Tinch aholi (yoki Don)"
        await call.message.edit_text(f"🔍 {g['players'][target]}: <b>{res}</b>", parse_mode=ParseMode.HTML)
    else:
        await call.message.edit_text(f"✅ Tanlandi: <b>{g['players'][target]}</b>", parse_mode=ParseMode.HTML)
    await call.answer("Qabul qilindi!")


async def resolve_mafia_night_later(cid: int, bot: Bot) -> None:
    await asyncio.sleep(25)
    g = MAFIA_GAMES.get(cid)
    if not g or g["status"] != "night":
        return
    acts = g["night_actions"]
    blocked = acts.get("block", (0, 0))[1]
    heal = acts.get("heal", (0, 0))[1] if acts.get("heal", (0, 0))[0] != blocked else 0
    guard_pair = acts.get("guard", (0, 0))
    guard_uid, guarded = (guard_pair if guard_pair[0] != blocked else (0, 0))

    deaths = []
    for k in ("mafia_kill", "maniac_kill"):
        actor, target = acts.get(k, (0, 0))
        if not target or actor == blocked or target not in g["alive"]:
            continue
        if target == heal:
            continue
        if target == guarded and guard_uid in g["alive"]:
            deaths.append((guard_uid, f"🛡 Qo'riqchi <b>{g['players'][guard_uid]}</b> o'z tanasi bilan <b>{g['players'][target]}</b>ni qutqarib halok bo'ldi!"))
        else:
            deaths.append((target, f"💀 Kechasi <b>{g['players'][target]}</b> halok bo'ldi..."))

    msgs = []
    for uid, txt in deaths:
        if uid in g["alive"]:
            g["alive"].remove(uid)
            msgs.append(txt)
    summary = "☀️ <b>TONG OTDI!</b>\n" + ("\n".join(msgs) if msgs else "Tun tinch o'tdi, hech kim halok bo'lmadi!")
    if await check_mafia_winner(cid, bot, summary):
        return

    g["status"] = "day"
    g["votes"] = {}
    btns = [[InlineKeyboardButton(text=f"🗳 {g['players'][u]}", callback_data=f"mafia_vote:{cid}:{u}")] for u in g["alive"]]
    await bot.send_message(cid, f"{summary}\n\n🗣 <b>Ovoz berish (30 soniya):</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns), parse_mode=ParseMode.HTML)
    asyncio.create_task(resolve_mafia_day_later(cid, bot))


@router.callback_query(F.data.startswith("mafia_vote:"))
async def cb_mafia_vote(call: CallbackQuery) -> None:
    _, cid_s, target_s = call.data.split(":")
    cid, target = int(cid_s), int(target_s)
    g = MAFIA_GAMES.get(cid)
    if not g or g["status"] != "day" or call.from_user.id not in g["alive"]:
        await call.answer("Ovoz bera olmaysiz.", show_alert=True)
        return
    g["votes"][call.from_user.id] = target
    await call.answer(f"Ovozingiz: {g['players'][target]}")


async def resolve_mafia_day_later(cid: int, bot: Bot) -> None:
    await asyncio.sleep(30)
    g = MAFIA_GAMES.get(cid)
    if not g or g["status"] != "day":
        return
    msg = "⚖️ Hech kim haydalmadi."
    if g["votes"]:
        cnt: Dict[int, int] = {}
        for t in g["votes"].values():
            cnt[t] = cnt.get(t, 0) + 1
        elim = max(cnt, key=cnt.get)
        if elim in g["alive"]:
            g["alive"].remove(elim)
            msg = f"⚖️ Shahar qarori bilan <b>{g['players'][elim]}</b> ({g['roles'][elim]}) chiqarildi!"
            if g["roles"][elim] == "Kamikadze" and g["alive"]:
                boom = random.choice(list(g["alive"]))
                g["alive"].remove(boom)
                msg += f"\n💣 <b>Kamikadze</b> o'zi bilan <b>{g['players'][boom]}</b>ni ham olib ketdi!"
    if await check_mafia_winner(cid, bot, msg):
        return
    g["status"] = "night"
    await bot.send_message(cid, f"{msg}\n\n🌙 <b>Yana tun tushdi...</b>", parse_mode=ParseMode.HTML)
    await send_mafia_night_prompts(cid, bot)


async def check_mafia_winner(cid: int, bot: Bot, prefix: str) -> bool:
    g = MAFIA_GAMES[cid]
    maf = [u for u in g["alive"] if g["roles"][u] in ("Don", "Mafiya")]
    man = [u for u in g["alive"] if g["roles"][u] == "Manyak"]
    civ = [u for u in g["alive"] if g["roles"][u] not in ("Don", "Mafiya", "Manyak")]
    if not maf and not man:
        g["status"] = "finished"
        await bot.send_message(cid, f"{prefix}\n\n🏆 <b>TINCH AHOLI G'ALABA QOZONDI!</b>", parse_mode=ParseMode.HTML)
        return True
    if man and len(g["alive"]) <= 2 and not maf:
        g["status"] = "finished"
        await bot.send_message(cid, f"{prefix}\n\n🔪 <b>MANYAK G'ALABA QOZONDI!</b>", parse_mode=ParseMode.HTML)
        return True
    if maf and len(maf) >= len(civ) + len(man):
        g["status"] = "finished"
        await bot.send_message(cid, f"{prefix}\n\n🩸 <b>MAFIYA G'ALABA QOZONDI!</b>", parse_mode=ParseMode.HTML)
        return True
    return False


# ---------------- WORD CHAIN & GROUP QUIZ ----------------
@router.message(Command("soz"))
async def cmd_word_chain(message: Message) -> None:
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("🔤 So'z zanjiri guruhlarda o'ynaladi!")
        return
    w = random.choice(["archa", "qorbobo", "yulduz", "toshkent", "pauk", "kitob", "quyosh"])
    WORD_CHAINS[message.chat.id] = {"used": {w}, "last_char": w[-1], "last_user": 0}
    await message.answer(f"🔤 <b>SO'Z ZANJIRI!</b>\nBirinchi so'z: <b>{w.upper()}</b>\nKeyingi harf: <b>«{w[-1].upper()}»</b>", parse_mode=ParseMode.HTML)


@router.message(Command("viktorina"))
async def cmd_group_quiz(message: Message, bot: Bot) -> None:
    if message.chat.type not in ("group", "supergroup"):
        return
    cid = message.chat.id
    if cid in GROUP_QUIZZES:
        return
    GROUP_QUIZZES[cid] = {"qs": random.sample(GROUP_QUIZ_QUESTIONS, 7), "idx": 0, "scores": {}, "names": {}, "answered": set()}
    await message.answer("🧠 <b>GURUH VIKTORINASI BOSHLANDI!</b>", parse_mode=ParseMode.HTML)
    asyncio.create_task(run_group_quiz(cid, bot))


async def run_group_quiz(cid: int, bot: Bot) -> None:
    while cid in GROUP_QUIZZES:
        qd = GROUP_QUIZZES[cid]
        idx = qd["idx"]
        if idx >= len(qd["qs"]):
            ranking = sorted(qd["scores"].items(), key=lambda x: x[1], reverse=True)
            board = "\n".join(f"{i+1}. {qd['names'].get(u, 'O‘yinchi')} — <b>{s} ball</b>" for i, (u, s) in enumerate(ranking[:10])) or "Javob yo'q"
            await bot.send_message(cid, f"🏆 <b>VIKTORINA YAKUNLANDI!</b>\n\n{board}", parse_mode=ParseMode.HTML)
            GROUP_QUIZZES.pop(cid, None)
            return
        qt, opts, cor = qd["qs"][idx]
        qd["answered"] = set()
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=o, callback_data=f"gquiz:{cid}:{idx}:{i}")] for i, o in enumerate(opts)])
        await bot.send_message(cid, f"❓ <b>{idx+1}/{len(qd['qs'])}:</b> {qt}", reply_markup=kb, parse_mode=ParseMode.HTML)
        await asyncio.sleep(15)
        if cid in GROUP_QUIZZES:
            GROUP_QUIZZES[cid]["idx"] += 1


@router.callback_query(F.data.startswith("gquiz:"))
async def cb_group_quiz(call: CallbackQuery) -> None:
    _, cid_s, idx_s, opt_s = call.data.split(":")
    cid, idx, opt = int(cid_s), int(idx_s), int(opt_s)
    qd = GROUP_QUIZZES.get(cid)
    if not qd or qd["idx"] != idx or call.from_user.id in qd["answered"]:
        await call.answer("Javob qabul qilinmadi.", show_alert=True)
        return
    qd["answered"].add(call.from_user.id)
    qd["names"][call.from_user.id] = call.from_user.full_name
    if opt == qd["qs"][idx][2]:
        qd["scores"][call.from_user.id] = qd["scores"].get(call.from_user.id, 0) + 10
        await call.answer("✅ To'g'ri! +10")
    else:
        await call.answer("❌ Noto'g'ri!")


@router.message(Command("stopgame"))
async def cmd_stopgame(message: Message) -> None:
    cid = message.chat.id
    for s in (MAFIA_GAMES, WORD_CHAINS, GROUP_QUIZZES):
        s.pop(cid, None)
    await message.answer("⛔ Guruh o'yini to'xtatildi.")


@router.message(F.chat.type.in_({"group", "supergroup"}), F.text)
async def handle_word_chain_msg(message: Message) -> None:
    ch = WORD_CHAINS.get(message.chat.id)
    if not ch or not message.text or message.text.startswith("/"):
        return
    w = "".join(c for c in message.text.strip().lower().split()[0] if c.isalpha())
    if len(w) < 2 or w[0] != ch["last_char"] or w in ch["used"]:
        return
    uid = message.from_user.id if message.from_user else 0
    if uid == ch["last_user"]:
        return
    ch["used"].add(w)
    ch["last_user"] = uid
    ch["last_char"] = w[-1]
    await message.reply(f"✅ <b>{w.upper()}</b> → Keyingi harf: <b>«{w[-1].upper()}»</b>", parse_mode=ParseMode.HTML)


# =============================================================================
# ONLINE ROOMS (WEBSOCKET) & GLOBAL CHAT
# =============================================================================
ONLINE_ROOMS: Dict[str, Dict[str, Any]] = {}
GLOBAL_CHAT_SOCKETS: Set[web.WebSocketResponse] = set()


async def api_create_room(request: web.Request) -> web.Response:
    data = await request.json()
    code = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    ONLINE_ROOMS[code] = {
        "code": code, "game_id": str(data.get("game_id", "on_ttt")),
        "players": [{"id": int(data.get("user_id", 0)), "name": str(data.get("full_name", "O'yinchi 1")), "slot": 1}],
        "sockets": {}, "state": {}, "created_at": time.time(),
    }
    invite_url = f"https://t.me/{BOT_USERNAME}?startapp=room_{code}" if BOT_USERNAME else f"{WEBAPP_URL}?startapp=room_{code}"
    return web.json_response({"ok": True, "code": code, "invite_url": invite_url})


async def api_get_room(request: web.Request) -> web.Response:
    code = request.match_info["code"].upper()
    room = ONLINE_ROOMS.get(code)
    if not room:
        return web.json_response({"ok": False, "error": "Xona topilmadi"}, status=404)
    return web.json_response({"ok": True, "code": code, "game_id": room["game_id"], "players": room["players"]})


async def ws_room_handler(request: web.Request) -> web.WebSocketResponse:
    code = request.match_info["code"].upper()
    uid = int(request.query.get("uid", "0") or 0)
    name = request.query.get("name", "O'yinchi")
    ws = web.WebSocketResponse(heartbeat=25)
    await ws.prepare(request)
    room = ONLINE_ROOMS.get(code)
    if not room:
        await ws.close()
        return ws
    ex = [p for p in room["players"] if p["id"] == uid]
    slot = ex[0]["slot"] if ex else (2 if len(room["players"]) < 2 else 0)
    if not ex and slot == 2:
        room["players"].append({"id": uid, "name": name, "slot": 2})
    room["sockets"][uid] = ws
    for ows in list(room["sockets"].values()):
        if not ows.closed:
            await ows.send_json({"type": "room_update", "code": code, "players": room["players"], "state": room["state"], "your_slot": slot})
    try:
        async for msg in ws:
            if msg.type == WSMsgType.TEXT:
                p = json.loads(msg.data)
                if p.get("type") == "state_sync":
                    room["state"] = p.get("state", {})
                for ouid, ows in list(room["sockets"].items()):
                    if ouid != uid and not ows.closed:
                        await ows.send_json(p)
    finally:
        room["sockets"].pop(uid, None)
    return ws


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
                    ext = await get_user_extras(db, uid)
                    badge = (ext["pro_badge"] if pro else "") + (ext["status_emoji"] or "")
                    cur = await db.execute(
                        "INSERT INTO chat_messages (user_id, author_name, is_pro, badge, text) VALUES (?, ?, ?, ?, ?)",
                        (uid, author, 1 if pro else 0, badge, text),
                    )
                    mid = cur.lastrowid
                    await db.commit()
                out = {"id": mid, "user_id": uid, "author_name": author, "is_pro": 1 if pro else 0, "badge": badge, "text": text}
                for s in list(GLOBAL_CHAT_SOCKETS):
                    if not s.closed:
                        try:
                            await s.send_json(out)
                        except Exception:
                            pass
    finally:
        GLOBAL_CHAT_SOCKETS.discard(ws)
    return ws


# =============================================================================
# MINI APP REST API
# =============================================================================
async def get_user_extras(db, uid: int) -> Dict[str, Any]:
    db.row_factory = aiosqlite.Row
    row = await (await db.execute("SELECT * FROM user_extras WHERE user_id = ?", (uid,))).fetchone()
    if not row:
        await db.execute("INSERT OR IGNORE INTO user_extras (user_id) VALUES (?)", (uid,))
        await db.commit()
        row = await (await db.execute("SELECT * FROM user_extras WHERE user_id = ?", (uid,))).fetchone()
    d = dict(row)
    for k, default in [("owned_skins", ["classic", "ice_silver"]), ("owned_atmos", ["snow"]), ("owned_emojis", []), ("quests_claimed", {})]:
        try:
            d[k] = json.loads(d.get(k) or json.dumps(default))
        except Exception:
            d[k] = default
    return d


async def api_init(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 100001))
    full_name = str(data.get("full_name", "PAUK Mehmon"))
    username = str(data.get("username", ""))
    user = await ensure_user(uid, full_name, username)
    today = datetime.now(TZ_UZ).strftime("%Y-%m-%d")

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        ornaments = [dict(r) for r in await (await db.execute("SELECT * FROM ornaments WHERE user_id = ? ORDER BY id ASC", (uid,))).fetchall()]
        unread = (await (await db.execute("SELECT COUNT(*) FROM secret_letters WHERE to_user_id = ? AND is_read = 0", (uid,))).fetchone())[0]
        is_adm = await is_admin_db(db, uid)
        is_ban = bool(await (await db.execute("SELECT 1 FROM banned_users WHERE user_id = ?", (uid,))).fetchone())
        pro = await is_user_pro(db, uid)
        ext = await get_user_extras(db, uid)
        bank = await (await db.execute("SELECT pending_points FROM score_bank WHERE user_id = ?", (uid,))).fetchone()

    return web.json_response({
        "ok": True,
        "user": user,
        "is_admin": is_adm,
        "is_banned": is_ban,
        "pro": pro,
        "extras": ext,
        "pending_points": bank[0] if bank else 0,
        "bot_username": BOT_USERNAME,
        "can_claim_daily": user["last_daily"] != today,
        "daily_rewards": DAILY_REWARDS,
        "ornaments": ornaments,
        "unread_letters": unread,
        "catalogs": {
            "badges": PRO_BADGES,
            "avatars": AVATARS,
            "skins": TREE_SKINS,
            "atmos": ATMOSPHERES,
            "shop": SHOP_PACKAGES,
            "payment_card": PAYMENT_CARD,
            "emojis_77": PREMIUM_EMOJIS_77,
        },
    })


async def api_tree_add(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    cost = int(data.get("cost", 20))
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, uid)
        row = await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone()
        if not adm and (not row or row[0] < cost):
            return web.json_response({"ok": False, "error": "Tanga yetarli emas!"}, status=400)
        if not adm:
            await db.execute("UPDATE users SET coins = coins - ?, xp = xp + 15 WHERE user_id = ?", (cost, uid))
        await db.execute(
            "INSERT INTO ornaments (user_id, item_type, color, x, y, z, label) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (uid, str(data.get("item_type", "ball")), str(data.get("color", "#ff2a4b")), float(data.get("x", 0)), float(data.get("y", 1)), float(data.get("z", 0)), str(data.get("label", ""))[:40]),
        )
        await db.commit()
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
    return web.json_response({"ok": True, "coins": coins})


async def api_tree_clear(request: web.Request) -> web.Response:
    data = await request.json()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM ornaments WHERE user_id = ?", (int(data.get("user_id", 0)),))
        await db.commit()
    return web.json_response({"ok": True})


async def api_tree_skin(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    skin = str(data.get("skin", "classic"))
    info = TREE_SKINS.get(skin)
    if not info:
        return web.json_response({"ok": False, "error": "Skin topilmadi"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, uid)
        pro = (await is_user_pro(db, uid))["is_pro"]
        ext = await get_user_extras(db, uid)
        owned = ext["owned_skins"]
        dia = (await (await db.execute("SELECT diamonds FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
        if skin not in owned and info["pro"] and not pro and not adm:
            if dia < info["cost"]:
                return web.json_response({"ok": False, "error": f"Bu PRO skin uchun PRO obuna yoki {info['cost']} 💎 olmos kerak!"}, status=400)
            dia -= info["cost"]
            await db.execute("UPDATE users SET diamonds = ? WHERE user_id = ?", (dia, uid))
            owned.append(skin)
        elif skin not in owned:
            owned.append(skin)
        await db.execute("UPDATE user_extras SET owned_skins = ?, active_skin = ? WHERE user_id = ?", (json.dumps(owned), skin, uid))
        await db.commit()
    return web.json_response({"ok": True, "active_skin": skin, "owned_skins": owned, "diamonds": dia})


async def api_tree_atmos(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    atmos = str(data.get("atmos", "snow"))
    info = ATMOSPHERES.get(atmos)
    if not info:
        return web.json_response({"ok": False, "error": "Atmosfera topilmadi"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, uid)
        pro = (await is_user_pro(db, uid))["is_pro"]
        ext = await get_user_extras(db, uid)
        owned = ext["owned_atmos"]
        dia = (await (await db.execute("SELECT diamonds FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
        if atmos not in owned and info["pro"] and not pro and not adm:
            cost = info["diamond_cost"]
            if dia < cost:
                return web.json_response({"ok": False, "error": f"Bu atmosferani ochish uchun PRO obuna yoki {cost} 💎 olmos kerak!"}, status=400)
            dia -= cost
            await db.execute("UPDATE users SET diamonds = ? WHERE user_id = ?", (dia, uid))
            owned.append(atmos)
        elif atmos not in owned:
            owned.append(atmos)
        await db.execute("UPDATE user_extras SET owned_atmos = ?, active_atmos = ? WHERE user_id = ?", (json.dumps(owned), atmos, uid))
        await db.commit()
    return web.json_response({"ok": True, "active_atmos": atmos, "owned_atmos": owned, "diamonds": dia})


# ---------------- BAND 2, 3, 4: 11+33 QUIZ TREE & BEAUTIFUL CARD ----------------
async def api_quiztree_get(request: web.Request) -> web.Response:
    owner_id = int(request.match_info["owner_id"])
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM quiz_trees WHERE user_id = ?", (owner_id,))).fetchone()
        attempts = [dict(r) for r in await (await db.execute(
            "SELECT guest_id, guest_name, score, ornament_color FROM quiz_attempts WHERE owner_id = ? ORDER BY score DESC, id DESC LIMIT 50", (owner_id,)
        )).fetchall()]
        custom_qs = []
        if row and row["questions_json"]:
            try:
                custom_qs = json.loads(row["questions_json"])
            except Exception:
                custom_qs = []
    return web.json_response({
        "ok": True,
        "exists": bool(row),
        "owner_id": owner_id,
        "owner_name": row["owner_name"] if row else "",
        "questions": custom_qs if len(custom_qs) == 11 else QUIZ_TREE_QUESTIONS[:11],
        "question_bank": QUIZ_TREE_QUESTIONS,
        "attempts": attempts,
    })


async def api_quiztree_save(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    owner_name = str(data.get("owner_name", "Foydalanuvchi"))[:50]
    answers = data.get("answers", [])
    questions = data.get("questions", [])
    if not uid or len(answers) != 11 or len(questions) != 11:
        return web.json_response({"ok": False, "error": "Barcha 11 ta savolni to‘ldiring!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        ex = await (await db.execute("SELECT 1 FROM quiz_trees WHERE user_id = ?", (uid,))).fetchone()
        await db.execute(
            """
            INSERT INTO quiz_trees (user_id, owner_name, answers_json, questions_json, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                owner_name = excluded.owner_name,
                answers_json = excluded.answers_json,
                questions_json = excluded.questions_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (uid, owner_name, json.dumps(answers), json.dumps(questions)),
        )
        bonus = 0
        if not ex:
            bonus = 50
            await db.execute("UPDATE users SET coins = coins + 50, xp = xp + 40 WHERE user_id = ?", (uid,))
        await db.commit()
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
    return web.json_response({"ok": True, "bonus": bonus, "coins": coins})


async def api_quiztree_guess(request: web.Request) -> web.Response:
    data = await request.json()
    owner_id = int(data.get("owner_id", 0))
    guest_id = int(data.get("guest_id", 0))
    guest_name = str(data.get("guest_name", "Do'st"))[:30]
    guesses = data.get("guesses", [])
    if not owner_id or not guest_id or len(guesses) != 11:
        return web.json_response({"ok": False, "error": "Barcha 11 ta savolga javob bering!"}, status=400)

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM quiz_trees WHERE user_id = ?", (owner_id,))).fetchone()
        if not row:
            return web.json_response({"ok": False, "error": "Bu foydalanuvchi hali 11 savollik archa yaratmagan!"}, status=404)
        correct = json.loads(row["answers_json"])
        score = sum(1 for a, b in zip(correct, guesses) if int(a) == int(b))
        color = "#ffd166" if score >= 9 else ("#38bdf8" if score >= 5 else "#ff2a4b")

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
        y = 0.95 + (score / 11.0) * 2.85
        radius = max(0.22, (3.95 - y) * 0.46)
        ang = random.uniform(0, math.tau)
        x, z = round(math.cos(ang) * radius, 3), round(math.sin(ang) * radius, 3)
        item_type = "star" if score >= 9 else ("gift" if score >= 5 else "ball")
        label = f"{guest_name} ({score}/11)"
        await db.execute("DELETE FROM ornaments WHERE user_id = ? AND label LIKE ?", (owner_id, f"{guest_name} (%"))
        await db.execute(
            "INSERT INTO ornaments (user_id, item_type, color, x, y, z, label) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (owner_id, item_type, color, x, y, z, label),
        )
        reward = score * 5 + 10
        await db.execute("UPDATE users SET coins = coins + ?, xp = xp + 25 WHERE user_id = ?", (reward, guest_id))
        await db.commit()
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (guest_id,))).fetchone())[0]

    return web.json_response({"ok": True, "score": score, "reward": reward, "coins": coins, "height_pct": int((score / 11.0) * 100), "owner_name": row["owner_name"]})


async def api_quiztree_send_card(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    name = str(data.get("full_name", "Do'stingiz"))[:40]
    bot: Optional[Bot] = request.app.get("bot")
    if not bot or not uid:
        return web.json_response({"ok": False, "error": "Bot ulanmagan"}, status=400)
    caption = (
        f"🎄✨ <b>{name}</b> sizni o‘zining Yangi Yil 3D Archasiga taklif qildi!\n\n"
        f"❓ <i>«Meni qanchalik yaxshi bilasan? 11 ta savolga javob berib sinab ko‘r — "
        f"qancha ko‘p topsang, isming archamda shuncha balandga osiladi!»</i> 👇"
    )
    try:
        svg_path = BASE_DIR / "tree_card.svg"
        if svg_path.exists():
            await bot.send_message(uid, caption, reply_markup=get_tree_invite_kb(uid), parse_mode=ParseMode.HTML)
        else:
            await bot.send_message(uid, caption, reply_markup=get_tree_invite_kb(uid), parse_mode=ParseMode.HTML)
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)
    return web.json_response({"ok": True})


# ---------------- DAILY, PRO (100 COINS + 5 DIAMONDS), BADGES, AVATARS, 77 EMOJIS ----------------
async def api_daily_claim(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    today = datetime.now(TZ_UZ).strftime("%Y-%m-%d")
    yesterday = (datetime.now(TZ_UZ) - timedelta(days=1)).strftime("%Y-%m-%d")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM users WHERE user_id = ?", (uid,))).fetchone()
        if not row or row["last_daily"] == today:
            return web.json_response({"ok": False, "error": "Bugungi sovg'ani allaqachon oldingiz!"}, status=400)
        streak = (row["daily_streak"] % 7) + 1 if row["last_daily"] == yesterday else 1
        reward = DAILY_REWARDS[streak - 1]
        await db.execute("UPDATE users SET coins = coins + ?, xp = xp + 30, daily_streak = ?, last_daily = ? WHERE user_id = ?", (reward, streak, today, uid))
        await db.commit()
    return web.json_response({"ok": True, "reward": reward, "streak": streak, "coins": row["coins"] + reward})


async def api_pro_claim(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    today = datetime.now(TZ_UZ).strftime("%Y-%m-%d")
    async with aiosqlite.connect(DB_PATH) as db:
        st = await is_user_pro(db, uid)
        if not st["is_pro"]:
            return web.json_response({"ok": False, "error": "Sizda faol PRO obuna yo‘q!"}, status=403)
        if not st["can_claim_pro"]:
            return web.json_response({"ok": False, "error": "Bugungi 100 🪙 + 5 💎 ni allaqachon oldingiz!"}, status=400)
        await db.execute("UPDATE pro_subs SET last_pro_claim = ? WHERE user_id = ?", (today, uid))
        await db.execute("UPDATE users SET coins = coins + 100, diamonds = diamonds + 5 WHERE user_id = ?", (uid,))
        await db.commit()
        r = await (await db.execute("SELECT coins, diamonds FROM users WHERE user_id = ?", (uid,))).fetchone()
    return web.json_response({"ok": True, "coins": r[0], "diamonds": r[1]})


async def api_profile_customize(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    avatar = data.get("avatar")
    pro_badge = data.get("pro_badge")
    status_emoji = data.get("status_emoji")
    async with aiosqlite.connect(DB_PATH) as db:
        pro = (await is_user_pro(db, uid))["is_pro"] or await is_admin_db(db, uid)
        ext = await get_user_extras(db, uid)
        if avatar:
            av = next((a for a in AVATARS if a["icon"] == avatar), None)
            if not av or (av["pro"] and not pro):
                return web.json_response({"ok": False, "error": "Bu avatarka faqat PRO obunachilar uchun!"}, status=403)
            await db.execute("UPDATE user_extras SET avatar = ? WHERE user_id = ?", (avatar, uid))
        if pro_badge:
            if not pro:
                return web.json_response({"ok": False, "error": "11 ta maxsus nishon faqat PRO uchun!"}, status=403)
            await db.execute("UPDATE user_extras SET pro_badge = ? WHERE user_id = ?", (pro_badge, uid))
        if status_emoji is not None:
            await db.execute("UPDATE user_extras SET status_emoji = ? WHERE user_id = ?", (status_emoji, uid))
        await db.commit()
    return web.json_response({"ok": True})


async def api_emojis_buy(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    eid = str(data.get("emoji_id", ""))
    to_uid = int(data.get("to_user_id", 0) or 0)
    from_name = str(data.get("from_name", "Do'st"))[:40]
    em = PREMIUM_EMOJIS_MAP.get(eid)
    if not em:
        return web.json_response({"ok": False, "error": "Emoji topilmadi"}, status=404)
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, uid)
        dia = (await (await db.execute("SELECT diamonds FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
        if not adm and dia < em["price"]:
            return web.json_response({"ok": False, "error": f"Bu emoji uchun {em['price']} 💎 olmos kerak!"}, status=400)
        if not adm:
            dia -= em["price"]
            await db.execute("UPDATE users SET diamonds = ? WHERE user_id = ?", (dia, uid))
        if to_uid and to_uid != uid:
            await db.execute("INSERT INTO user_gifts (to_user_id, from_name, gift_icon, gift_name) VALUES (?, ?, ?, ?)", (to_uid, from_name, em["icon"], em["name"]))
        else:
            ext = await get_user_extras(db, uid)
            owned = ext["owned_emojis"]
            if eid not in owned:
                owned.append(eid)
            await db.execute("UPDATE user_extras SET owned_emojis = ?, status_emoji = ? WHERE user_id = ?", (json.dumps(owned), em["icon"], uid))
        await db.commit()
    return web.json_response({"ok": True, "diamonds": dia, "emoji": em})


# ---------------- BAND 5: SHOP (RECEIPT UPLOAD -> ADMIN APPROVAL) ----------------
async def api_shop_order(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    uname = str(data.get("user_name", "Foydalanuvchi"))[:50]
    pkg_id = str(data.get("package_id", ""))
    receipt_b64 = str(data.get("receipt_b64", ""))
    note = str(data.get("note", ""))[:200]
    pkg = SHOP_PACKAGES.get(pkg_id)
    if not pkg:
        return web.json_response({"ok": False, "error": "Paket topilmadi"}, status=400)
    if not receipt_b64 and not note:
        return web.json_response({"ok": False, "error": "Chek rasmini yuklang!"}, status=400)

    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO shop_orders (user_id, user_name, package_id, package_title, price, receipt_b64, note) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (uid, uname, pkg_id, pkg["title"], pkg["price"], receipt_b64[:300000], note),
        )
        oid = cur.lastrowid
        await db.commit()

    bot: Optional[Bot] = request.app.get("bot")
    if bot:
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"order_ok:{oid}"),
            InlineKeyboardButton(text="❌ Rad etish", callback_data=f"order_no:{oid}"),
        ]])
        cap = f"🧾 <b>YANGI TO'LOV CHEKI #{oid}</b>\n\n👤 Xaridor: <b>{uname}</b> (<code>{uid}</code>)\n📦 Paket: <b>{pkg['title']}</b>\n💳 Narx: <b>{pkg['price']}</b>\n📝 Izoh: {note or '-'}"
        for adm_id in ADMIN_IDS:
            try:
                if "," in receipt_b64:
                    raw = base64.b64decode(receipt_b64.split(",", 1)[1])
                    await bot.send_photo(adm_id, BufferedInputFile(raw, filename="chek.jpg"), caption=cap, reply_markup=kb, parse_mode=ParseMode.HTML)
                else:
                    await bot.send_message(adm_id, cap, reply_markup=kb, parse_mode=ParseMode.HTML)
            except Exception:
                pass
    return web.json_response({"ok": True, "order_id": oid})


async def api_admin_orders(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, uid):
            return web.json_response({"ok": False}, status=403)
        db.row_factory = aiosqlite.Row
        rows = [dict(r) for r in await (await db.execute("SELECT id, user_id, user_name, package_title, price, note, status, receipt_b64 FROM shop_orders WHERE status = 'pending' ORDER BY id DESC LIMIT 20")).fetchall()]
    return web.json_response({"ok": True, "orders": rows})


async def api_admin_order_decide(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id = int(data.get("admin_id", 0))
    oid = int(data.get("order_id", 0))
    approve = bool(data.get("approve", True))
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, admin_id):
            return web.json_response({"ok": False, "error": "Ruxsat yo'q"}, status=403)
        db.row_factory = aiosqlite.Row
        order = await (await db.execute("SELECT * FROM shop_orders WHERE id = ?", (oid,))).fetchone()
        if not order or order["status"] != "pending":
            return web.json_response({"ok": False, "error": "Buyurtma topilmadi"}, status=404)
        if approve:
            pkg = SHOP_PACKAGES.get(order["package_id"], {})
            await db.execute("UPDATE users SET coins = coins + ?, diamonds = diamonds + ? WHERE user_id = ?", (pkg.get("coins", 0), pkg.get("diamonds", 0), order["user_id"]))
            if pkg.get("pro_days", 0) > 0:
                exp = (datetime.now(TZ_UZ) + timedelta(days=pkg["pro_days"])).strftime("%Y-%m-%d")
                await db.execute("INSERT INTO pro_subs (user_id, expires_at, last_pro_claim) VALUES (?, ?, '') ON CONFLICT(user_id) DO UPDATE SET expires_at = ?", (order["user_id"], exp, exp))
            await db.execute("UPDATE shop_orders SET status = 'approved' WHERE id = ?", (oid,))
        else:
            await db.execute("UPDATE shop_orders SET status = 'rejected' WHERE id = ?", (oid,))
        await db.commit()
    return web.json_response({"ok": True})


# ---------------- SCORE (1000 PTS = 1 COIN), LEADERBOARD, TRANSFERS, CASES, CLANS, ADMIN ----------------
async def api_score_submit(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    game_id = str(data.get("game_id", "unknown"))
    section = int(data.get("section", 2))
    score = max(0, int(data.get("score", 0)))
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO scores (user_id, game_id, section, best_score) VALUES (?, ?, ?, ?) ON CONFLICT(user_id, game_id) DO UPDATE SET best_score = MAX(best_score, excluded.best_score), updated_at = CURRENT_TIMESTAMP",
            (uid, game_id, section, score),
        )
        row = await (await db.execute("SELECT pending_points FROM score_bank WHERE user_id = ?", (uid,))).fetchone()
        total_pts = (row[0] if row else 0) + score
        coins_earned, rem_pts = total_pts // 1000, total_pts % 1000
        await db.execute("INSERT INTO score_bank (user_id, pending_points) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET pending_points = ?", (uid, rem_pts, rem_pts))
        await db.execute("UPDATE users SET coins = coins + ?, xp = xp + ?, games_played = games_played + 1 WHERE user_id = ?", (coins_earned, min(100, score // 10 + 5), uid))
        await db.commit()
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
    return web.json_response({"ok": True, "coins_earned": coins_earned, "pending_points": rem_pts, "coins": coins})


async def api_leaderboard(request: web.Request) -> web.Response:
    mode = request.query.get("mode", "records")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if mode == "coins":
            cur = await db.execute("SELECT user_id, full_name, coins AS score FROM users ORDER BY coins DESC LIMIT 30")
        elif mode == "diamonds":
            cur = await db.execute("SELECT user_id, full_name, diamonds AS score FROM users ORDER BY diamonds DESC LIMIT 30")
        elif mode == "records":
            cur = await db.execute("SELECT u.user_id, u.full_name, COALESCE(SUM(s.best_score), 0) AS score FROM users u LEFT JOIN scores s ON u.user_id = s.user_id AND s.section = 2 GROUP BY u.user_id ORDER BY score DESC LIMIT 30")
        else:
            cur = await db.execute("SELECT u.user_id, u.full_name, s.best_score AS score FROM scores s JOIN users u ON u.user_id = s.user_id WHERE s.game_id = ? ORDER BY s.best_score DESC LIMIT 30", (mode,))
        items = [dict(r) for r in await cur.fetchall()]
    return web.json_response({"ok": True, "items": items})


async def api_transfer(request: web.Request) -> web.Response:
    data = await request.json()
    from_uid = int(data.get("from_user_id", 0))
    to_uid = int(data.get("to_user_id", 0))
    currency = str(data.get("currency", "coins"))  # coins | diamonds
    amount = int(data.get("amount", 0))
    if not to_uid or to_uid == from_uid or amount < 1:
        return web.json_response({"ok": False, "error": "To‘g‘ri ID va miqdor kiriting!"}, status=400)
    col = "diamonds" if currency == "diamonds" else "coins"
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, from_uid)
        bal = (await (await db.execute(f"SELECT {col} FROM users WHERE user_id = ?", (from_uid,))).fetchone())[0]
        if not adm and bal < amount:
            return web.json_response({"ok": False, "error": "Balans yetarli emas!"}, status=400)
        if not await (await db.execute("SELECT 1 FROM users WHERE user_id = ?", (to_uid,))).fetchone():
            return web.json_response({"ok": False, "error": "Bunday ID li foydalanuvchi topilmadi!"}, status=404)
        if not adm:
            await db.execute(f"UPDATE users SET {col} = {col} - ? WHERE user_id = ?", (amount, from_uid))
        await db.execute(f"UPDATE users SET {col} = {col} + ? WHERE user_id = ?", (amount, to_uid))
        await db.commit()
        r = await (await db.execute("SELECT coins, diamonds FROM users WHERE user_id = ?", (from_uid,))).fetchone()
    return web.json_response({"ok": True, "coins": r[0], "diamonds": r[1]})


async def api_letters_list(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        items = []
        for r in await (await db.execute("SELECT id, from_name, message, is_read, revealed FROM secret_letters WHERE to_user_id = ? ORDER BY id DESC LIMIT 50", (uid,))).fetchall():
            d = dict(r)
            if not d["revealed"]:
                d["from_name"] = "🎭 Sirli do'st"
            items.append(d)
        await db.execute("UPDATE secret_letters SET is_read = 1 WHERE to_user_id = ?", (uid,))
        await db.commit()
    return web.json_response({"ok": True, "items": items})


async def api_letters_send(request: web.Request) -> web.Response:
    data = await request.json()
    to_uid, from_uid = int(data.get("to_user_id", 0)), int(data.get("from_user_id", 0))
    msg = str(data.get("message", "")).strip()[:500]
    if not to_uid or not msg:
        return web.json_response({"ok": False, "error": "ID va xabar yozing!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO secret_letters (to_user_id, from_user_id, from_name, message) VALUES (?, ?, ?, ?)", (to_uid, from_uid, str(data.get("from_name", "Do'st"))[:50], msg))
        await db.commit()
    return web.json_response({"ok": True})


async def api_letters_reveal(request: web.Request) -> web.Response:
    data = await request.json()
    uid, lid = int(data.get("user_id", 0)), int(data.get("letter_id", 0))
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, uid)
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
        if not adm and coins < 50:
            return web.json_response({"ok": False, "error": "50 tanga kerak!"}, status=400)
        if not adm:
            coins -= 50
            await db.execute("UPDATE users SET coins = ? WHERE user_id = ?", (coins, uid))
        await db.execute("UPDATE secret_letters SET revealed = 1 WHERE id = ? AND to_user_id = ?", (lid, uid))
        await db.commit()
        sender = (await (await db.execute("SELECT from_name FROM secret_letters WHERE id = ?", (lid,))).fetchone())[0]
    return web.json_response({"ok": True, "from_name": sender, "coins": coins})


async def api_suggestions_list(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        items = [dict(r) for r in await (await db.execute("SELECT s.*, EXISTS(SELECT 1 FROM suggestion_votes v WHERE v.suggestion_id = s.id AND v.user_id = ?) AS voted FROM suggestions s ORDER BY s.votes DESC, s.id DESC LIMIT 50", (uid,))).fetchall()]
    return web.json_response({"ok": True, "items": items})


async def api_suggestions_create(request: web.Request) -> web.Response:
    data = await request.json()
    uid = int(data.get("user_id", 0))
    text = str(data.get("text", "")).strip()[:400]
    if not text:
        return web.json_response({"ok": False, "error": "Matn yozing!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("INSERT INTO suggestions (user_id, author_name, category, text, votes) VALUES (?, ?, ?, ?, 1)", (uid, str(data.get("author_name", "User"))[:50], str(data.get("category", "Solo"))[:50], text))
        await db.execute("INSERT OR IGNORE INTO suggestion_votes (suggestion_id, user_id) VALUES (?, ?)", (cur.lastrowid, uid))
        await db.commit()
    return web.json_response({"ok": True})


async def api_suggestions_vote(request: web.Request) -> web.Response:
    sid = int(request.match_info["id"])
    uid = int((await request.json()).get("user_id", 0))
    async with aiosqlite.connect(DB_PATH) as db:
        ex = await (await db.execute("SELECT 1 FROM suggestion_votes WHERE suggestion_id = ? AND user_id = ?", (sid, uid))).fetchone()
        if ex:
            await db.execute("DELETE FROM suggestion_votes WHERE suggestion_id = ? AND user_id = ?", (sid, uid))
            await db.execute("UPDATE suggestions SET votes = MAX(0, votes - 1) WHERE id = ?", (sid,))
        else:
            await db.execute("INSERT INTO suggestion_votes (suggestion_id, user_id) VALUES (?, ?)", (sid, uid))
            await db.execute("UPDATE suggestions SET votes = votes + 1 WHERE id = ?", (sid,))
        await db.commit()
    return web.json_response({"ok": True})


async def api_wheel_spin(request: web.Request) -> web.Response:
    uid = int((await request.json()).get("user_id", 0))
    today = datetime.now(TZ_UZ).strftime("%Y-%m-%d")
    prizes = [{"label": "50 🪙", "coins": 50}, {"label": "100 🪙", "coins": 100}, {"label": "200 🪙", "coins": 200}, {"label": "75 🪙", "coins": 75}, {"label": "350 🪙", "coins": 350}, {"label": "150 🪙", "coins": 150}, {"label": "500 🪙", "coins": 500}, {"label": "1000 🪙 JACKPOT", "coins": 1000}]
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, uid)
        ext = await get_user_extras(db, uid)
        is_free = adm or (ext["last_wheel_date"] != today)
        cost = 0 if is_free else 100
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
        if not adm and coins < cost:
            return web.json_response({"ok": False, "error": "100 tanga kerak!"}, status=400)
        idx = random.choices(range(8), weights=[24, 22, 16, 16, 10, 7, 4, 1], k=1)[0]
        new_c = coins if adm else (coins - cost + prizes[idx]["coins"])
        await db.execute("UPDATE users SET coins = ? WHERE user_id = ?", (new_c, uid))
        await db.execute("UPDATE user_extras SET last_wheel_date = ? WHERE user_id = ?", (today, uid))
        await db.commit()
    return web.json_response({"ok": True, "index": idx, "prize": prizes[idx], "coins": new_c})


async def api_open_case(request: web.Request) -> web.Response:
    data = await request.json()
    uid, cid = int(data.get("user_id", 0)), str(data.get("case_id", "basic"))
    cases = {"basic": ("📦 Oddiy Sandiq", 100, [40, 75, 110, 150, 220]), "gold": ("🏆 Oltin Sandiq", 300, [120, 220, 320, 480, 700]), "pauk_vip": ("🕷 PAUK VIP Sandiq", 600, [250, 450, 650, 1000, 1800])}
    c = cases.get(cid)
    if not c:
        return web.json_response({"ok": False}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        adm = await is_admin_db(db, uid)
        bal = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
        if not adm and bal < c[1]:
            return web.json_response({"ok": False, "error": f"{c[1]} tanga kerak!"}, status=400)
        won = random.choices(c[2], weights=[35, 30, 20, 11, 4], k=1)[0]
        new_bal = bal if adm else (bal - c[1] + won)
        await db.execute("UPDATE users SET coins = ? WHERE user_id = ?", (new_bal, uid))
        await db.commit()
    return web.json_response({"ok": True, "won": won, "coins": new_bal, "case_name": c[0]})


async def api_promo_redeem(request: web.Request) -> web.Response:
    data = await request.json()
    uid, code = int(data.get("user_id", 0)), str(data.get("code", "")).strip().upper()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM promocodes WHERE code = ?", (code,))).fetchone()
        if not row or row["used_count"] >= row["max_uses"]:
            return web.json_response({"ok": False, "error": "Promokod yaroqsiz!"}, status=400)
        if await (await db.execute("SELECT 1 FROM promo_uses WHERE code = ? AND user_id = ?", (code, uid))).fetchone():
            return web.json_response({"ok": False, "error": "Avval foydalangansiz!"}, status=400)
        await db.execute("INSERT INTO promo_uses (code, user_id) VALUES (?, ?)", (code, uid))
        await db.execute("UPDATE promocodes SET used_count = used_count + 1 WHERE code = ?", (code,))
        await db.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (row["reward"], uid))
        await db.commit()
        coins = (await (await db.execute("SELECT coins FROM users WHERE user_id = ?", (uid,))).fetchone())[0]
    return web.json_response({"ok": True, "reward": row["reward"], "coins": coins})


async def api_clans_list(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        clans = [dict(r) for r in await (await db.execute("SELECT c.id, c.name, c.tag, COUNT(cm.user_id) AS members, COALESCE(SUM(u.coins), 0) AS total_coins FROM clans c LEFT JOIN clan_members cm ON c.id = cm.clan_id LEFT JOIN users u ON cm.user_id = u.user_id GROUP BY c.id ORDER BY total_coins DESC LIMIT 25")).fetchall()]
        my = await (await db.execute("SELECT clan_id FROM clan_members WHERE user_id = ?", (uid,))).fetchone()
    return web.json_response({"ok": True, "clans": clans, "my_clan_id": my["clan_id"] if my else 0})


async def api_clans_create(request: web.Request) -> web.Response:
    data = await request.json()
    uid, name = int(data.get("user_id", 0)), str(data.get("name", "")).strip()[:28]
    if len(name) < 2:
        return web.json_response({"ok": False, "error": "Klan nomi kiriting!"}, status=400)
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            cur = await db.execute("INSERT INTO clans (name, tag, owner_id) VALUES (?, '🕷', ?)", (name, uid))
            await db.execute("INSERT OR REPLACE INTO clan_members (user_id, clan_id) VALUES (?, ?)", (uid, cur.lastrowid))
            await db.commit()
        except Exception:
            return web.json_response({"ok": False, "error": "Bu nom band!"}, status=400)
    return web.json_response({"ok": True})


async def api_clans_join(request: web.Request) -> web.Response:
    data = await request.json()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR REPLACE INTO clan_members (user_id, clan_id) VALUES (?, ?)", (int(data.get("user_id", 0)), int(data.get("clan_id", 0))))
        await db.commit()
    return web.json_response({"ok": True})


async def api_gifts_list(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        gifts = [dict(r) for r in await (await db.execute("SELECT * FROM user_gifts WHERE to_user_id = ? ORDER BY id DESC LIMIT 40", (uid,))).fetchall()]
    return web.json_response({"ok": True, "gifts": gifts})


# ---------------- ADMIN PANEL ENDPOINTS ----------------
async def api_admin_stats(request: web.Request) -> web.Response:
    uid = int(request.query.get("user_id", "0") or 0)
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, uid):
            return web.json_response({"ok": False}, status=403)
        db.row_factory = aiosqlite.Row
        u_cnt = (await (await db.execute("SELECT COUNT(*) FROM users")).fetchone())[0]
        l_cnt = (await (await db.execute("SELECT COUNT(*) FROM secret_letters")).fetchone())[0]
        s_cnt = (await (await db.execute("SELECT COUNT(*) FROM suggestions")).fetchone())[0]
        top_users = [dict(r) for r in await (await db.execute("SELECT user_id, full_name, coins, diamonds FROM users ORDER BY coins DESC LIMIT 15")).fetchall()]
    return web.json_response({"ok": True, "users_count": u_cnt, "letters_count": l_cnt, "suggestions_count": s_cnt, "active_rooms": len(ONLINE_ROOMS), "top_users": top_users})


async def api_admin_currency(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id, target_id, amount = int(data.get("admin_id", 0)), int(data.get("target_id", 0)), int(data.get("amount", 0))
    col = "diamonds" if data.get("currency") == "diamonds" else "coins"
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, admin_id):
            return web.json_response({"ok": False}, status=403)
        await db.execute(f"UPDATE users SET {col} = MAX(0, {col} + ?) WHERE user_id = ?", (amount, target_id))
        await db.commit()
    return web.json_response({"ok": True})


async def api_admin_grant_pro(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id, target_id, days = int(data.get("admin_id", 0)), int(data.get("target_id", 0)), max(1, int(data.get("days", 30)))
    expires = (datetime.now(TZ_UZ) + timedelta(days=days)).strftime("%Y-%m-%d")
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, admin_id):
            return web.json_response({"ok": False}, status=403)
        await db.execute("INSERT INTO pro_subs (user_id, expires_at, last_pro_claim) VALUES (?, ?, '') ON CONFLICT(user_id) DO UPDATE SET expires_at = ?", (target_id, expires, expires))
        await db.commit()
    return web.json_response({"ok": True, "expires_at": expires})


async def api_admin_promo_create(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id, code, rew, mx = int(data.get("admin_id", 0)), str(data.get("code", "")).strip().upper(), max(10, int(data.get("reward", 100))), max(1, int(data.get("max_uses", 50)))
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, admin_id):
            return web.json_response({"ok": False}, status=403)
        await db.execute("INSERT OR REPLACE INTO promocodes (code, reward, max_uses, used_count) VALUES (?, ?, ?, 0)", (code, rew, mx))
        await db.commit()
    return web.json_response({"ok": True, "code": code, "reward": rew})


async def api_admin_broadcast(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id, text = int(data.get("admin_id", 0)), str(data.get("text", "")).strip()
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, admin_id) or not text:
            return web.json_response({"ok": False}, status=403)
        uids = [r[0] for r in await (await db.execute("SELECT user_id FROM users")).fetchall()]
    bot: Optional[Bot] = request.app.get("bot")
    sent = 0
    if bot:
        for u in uids:
            try:
                await bot.send_message(u, f"📢 <b>PAUK ARCHA:</b>\n\n{text}", parse_mode=ParseMode.HTML)
                sent += 1
            except Exception:
                pass
    return web.json_response({"ok": True, "sent": sent})


async def api_admin_ban(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id, target_id, action = int(data.get("admin_id", 0)), int(data.get("target_id", 0)), str(data.get("action", "ban"))
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, admin_id):
            return web.json_response({"ok": False}, status=403)
        if action == "unban":
            await db.execute("DELETE FROM banned_users WHERE user_id = ?", (target_id,))
        elif target_id not in ADMIN_IDS:
            await db.execute("INSERT OR REPLACE INTO banned_users (user_id) VALUES (?)", (target_id,))
        await db.commit()
    return web.json_response({"ok": True})


async def api_admin_clear_chat(request: web.Request) -> web.Response:
    admin_id = int((await request.json()).get("admin_id", 0))
    async with aiosqlite.connect(DB_PATH) as db:
        if not await is_admin_db(db, admin_id):
            return web.json_response({"ok": False}, status=403)
        await db.execute("DELETE FROM chat_messages")
        await db.commit()
    return web.json_response({"ok": True})


async def api_admin_manage_admins(request: web.Request) -> web.Response:
    data = await request.json()
    admin_id, target_id, action = int(data.get("admin_id", 0)), int(data.get("target_id", 0)), str(data.get("action", "add"))
    if admin_id not in ADMIN_IDS:
        return web.json_response({"ok": False, "error": "Faqat asosiy admin!"}, status=403)
    async with aiosqlite.connect(DB_PATH) as db:
        if action == "remove":
            await db.execute("DELETE FROM extra_admins WHERE user_id = ?", (target_id,))
        else:
            await db.execute("INSERT OR IGNORE INTO extra_admins (user_id) VALUES (?)", (target_id,))
        await db.commit()
    return web.json_response({"ok": True})


# =============================================================================
# STATIC SERVING (NO-CACHE)
# =============================================================================
async def serve_index(request: web.Request) -> web.FileResponse:
    return web.FileResponse(BASE_DIR / "index.html", headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"})


async def serve_games_js(request: web.Request) -> web.FileResponse:
    return web.FileResponse(BASE_DIR / "games.js", headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"})


def create_web_app(bot: Optional[Bot]) -> web.Application:
    app = web.Application(client_max_size=1024 * 1024 * 4)
    app["bot"] = bot
    app.router.add_get("/", serve_index)
    app.router.add_get("/index.html", serve_index)
    app.router.add_get("/games.js", serve_games_js)
    app.router.add_get("/health", lambda _: web.json_response({"status": "ok"}))

    app.router.add_post("/api/init", api_init)
    app.router.add_post("/api/tree/add", api_tree_add)
    app.router.add_post("/api/tree/clear", api_tree_clear)
    app.router.add_post("/api/tree/skin", api_tree_skin)
    app.router.add_post("/api/tree/atmos", api_tree_atmos)
    app.router.add_get("/api/quiztree/{owner_id}", api_quiztree_get)
    app.router.add_post("/api/quiztree/save", api_quiztree_save)
    app.router.add_post("/api/quiztree/guess", api_quiztree_guess)
    app.router.add_post("/api/quiztree/send_card", api_quiztree_send_card)

    app.router.add_post("/api/daily/claim", api_daily_claim)
    app.router.add_post("/api/pro/claim", api_pro_claim)
    app.router.add_post("/api/profile/customize", api_profile_customize)
    app.router.add_post("/api/emojis/buy", api_emojis_buy)
    app.router.add_post("/api/shop/order", api_shop_order)
    app.router.add_post("/api/transfer", api_transfer)
    app.router.add_post("/api/score", api_score_submit)
    app.router.add_get("/api/leaderboard", api_leaderboard)
    app.router.add_get("/api/letters", api_letters_list)
    app.router.add_post("/api/letters/send", api_letters_send)
    app.router.add_post("/api/letters/reveal", api_letters_reveal)
    app.router.add_get("/api/suggestions", api_suggestions_list)
    app.router.add_post("/api/suggestions", api_suggestions_create)
    app.router.add_post("/api/suggestions/{id}/vote", api_suggestions_vote)
    app.router.add_post("/api/wheel/spin", api_wheel_spin)
    app.router.add_post("/api/cases/open", api_open_case)
    app.router.add_post("/api/promo/redeem", api_promo_redeem)
    app.router.add_get("/api/clans", api_clans_list)
    app.router.add_post("/api/clans/create", api_clans_create)
    app.router.add_post("/api/clans/join", api_clans_join)
    app.router.add_get("/api/gifts", api_gifts_list)

    app.router.add_post("/api/rooms/create", api_create_room)
    app.router.add_get("/api/rooms/{code}", api_get_room)
    app.router.add_get("/ws/room/{code}", ws_room_handler)
    app.router.add_get("/api/chat/history", api_chat_history)
    app.router.add_get("/ws/chat", ws_global_chat)

    app.router.add_get("/api/admin/stats", api_admin_stats)
    app.router.add_get("/api/admin/orders", api_admin_orders)
    app.router.add_post("/api/admin/orders/decide", api_admin_order_decide)
    app.router.add_post("/api/admin/currency", api_admin_currency)
    app.router.add_post("/api/admin/pro", api_admin_grant_pro)
    app.router.add_post("/api/admin/promo/create", api_admin_promo_create)
    app.router.add_post("/api/admin/broadcast", api_admin_broadcast)
    app.router.add_post("/api/admin/ban", api_admin_ban)
    app.router.add_post("/api/admin/chat/clear", api_admin_clear_chat)
    app.router.add_post("/api/admin/manage", api_admin_manage_admins)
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
    app = create_web_app(bot)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", PORT).start()
    logger.info("PAUK ARCHA v4.0 ishga tushdi: 0.0.0.0:%s", PORT)
    if bot:
        await dp.start_polling(bot)
    else:
        while True:
            await asyncio.sleep(3600)


if __name__ == "__main__":
    asyncio.run(main())
