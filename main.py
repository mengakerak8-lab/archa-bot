import asyncio
import json
import os
import secrets
import sqlite3
from aiohttp import web
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

# --- SOZLAMALAR ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "BU_YERGA_BOT_TOKEN_YOZING")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://sizning-domeningiz.onrender.com")  # oxirida / bo'lmasin
PORT = int(os.getenv("PORT", 8080))
DB_PATH = "archa.db"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
BOT_USERNAME = ""


# --- MA'LUMOTLAR BAZASI ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS trees (
            code TEXT PRIMARY KEY,
            owner_id INTEGER UNIQUE,
            owner_name TEXT,
            answers TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS ornaments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tree_code TEXT,
            friend_id INTEGER,
            friend_name TEXT,
            icon TEXT,
            score INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(tree_code, friend_id)
        )
    """)
    conn.commit()
    conn.close()


# --- TELEGRAM BOT ---
@dp.message(CommandStart())
async def cmd_start(message: types.Message, command: CommandObject):
    tree_code = command.args.strip() if command.args else ""

    if tree_code:
        url = f"{WEBAPP_URL}?tree={tree_code}"
        text = (
            "🎄 Do‘sting seni o‘z Yangi yil archasini bezashga taklif qildi!\n\n"
            "10 ta savolga javob ber — nechta to‘g‘ri topsang, o‘yinchog‘ing shuncha balandda osiladi.\n"
            "10/10 topgan yulduzning tagida turadi ✨"
        )
        btn_text = "🎄 Archani ochish"
    else:
        url = WEBAPP_URL
        text = (
            "Yangi yil archasi, lekin do‘stlar bilan 🎄\n\n"
            "O‘zing haqingda 10 ta savolga javob berasan, archang bezaladi. "
            "Keyin havolani do‘stlaringga tashlaysan.\n\n"
            "Kim nechta to‘g‘ri topsa, o‘yinchog‘i shuncha balandda osiladi. "
            "10/10 topgan yulduzning tagida turadi.\n\n"
            "Bepul, obuna yo‘q. Shunchaki o‘yin ;)\n\n"
            "«Archa» tugmasini bos va boshla."
        )
        btn_text = "🎄 Archa"

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=btn_text, web_app=WebAppInfo(url=url))]
        ]
    )
    await message.answer(text, reply_markup=kb)


# --- WEB API (MINI APP) ---
async def handle_index(request):
    return web.FileResponse("./index.html")


async def api_get_my_tree(request):
    user_id = int(request.match_info["user_id"])
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT code FROM trees WHERE owner_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    return web.json_response({"code": row[0] if row else None, "bot_username": BOT_USERNAME})


async def api_create_tree(request):
    data = await request.json()
    owner_id = int(data["owner_id"])
    owner_name = str(data.get("owner_name", "Do‘st"))[:30]
    answers = data.get("answers", [])

    if len(answers) != 10:
        return web.json_response({"error": "10 ta javob kerak"}, status=400)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT code FROM trees WHERE owner_id = ?", (owner_id,))
    row = c.fetchone()

    if row:
        code = row[0]
        c.execute(
            "UPDATE trees SET owner_name = ?, answers = ? WHERE owner_id = ?",
            (owner_name, json.dumps(answers), owner_id),
        )
        c.execute("DELETE FROM ornaments WHERE tree_code = ?", (code,))
    else:
        code = secrets.token_urlsafe(6).replace("-", "").replace("_", "")[:8]
        c.execute(
            "INSERT INTO trees (code, owner_id, owner_name, answers) VALUES (?, ?, ?, ?)",
            (code, owner_id, owner_name, json.dumps(answers)),
        )

    conn.commit()
    conn.close()
    return web.json_response({"code": code, "bot_username": BOT_USERNAME})


async def api_get_tree(request):
    code = request.match_info["code"]
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT code, owner_id, owner_name FROM trees WHERE code = ?", (code,))
    tree = c.fetchone()
    if not tree:
        conn.close()
        return web.json_response({"error": "Archa topilmadi"}, status=404)

    c.execute(
        "SELECT friend_id, friend_name, icon, score FROM ornaments WHERE tree_code = ? ORDER BY score DESC, id ASC",
        (code,),
    )
    ornaments = [
        {"friend_id": r[0], "friend_name": r[1], "icon": r[2], "score": r[3]}
        for r in c.fetchall()
    ]
    conn.close()

    return web.json_response(
        {
            "code": tree[0],
            "owner_id": tree[1],
            "owner_name": tree[2],
            "ornaments": ornaments,
            "bot_username": BOT_USERNAME,
        }
    )


async def api_play_tree(request):
    code = request.match_info["code"]
    data = await request.json()
    friend_id = int(data["friend_id"])
    friend_name = str(data.get("friend_name", "Mehmon"))[:30]
    icon = str(data.get("icon", "🔴"))[:4]
    guesses = data.get("answers", [])

    if len(guesses) != 10:
        return web.json_response({"error": "10 ta javob kerak"}, status=400)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT answers FROM trees WHERE code = ?", (code,))
    row = c.fetchone()
    if not row:
        conn.close()
        return web.json_response({"error": "Archa topilmadi"}, status=404)

    correct_answers = json.loads(row[0])
    score = sum(1 for a, b in zip(correct_answers, guesses) if a == b)

    c.execute(
        """
        INSERT INTO ornaments (tree_code, friend_id, friend_name, icon, score)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(tree_code, friend_id) DO UPDATE SET
            friend_name = excluded.friend_name,
            icon = excluded.icon,
            score = excluded.score
        """,
        (code, friend_id, friend_name, icon, score),
    )
    conn.commit()
    conn.close()

    return web.json_response({"score": score, "correct_answers": correct_answers})


async def main():
    global BOT_USERNAME
    init_db()

    me = await bot.get_me()
    BOT_USERNAME = me.username
    print(f"Bot ishga tushdi: @{BOT_USERNAME}")

    app = web.Application()
    app.router.add_get("/", handle_index)
    app.router.add_get("/api/my-tree/{user_id}", api_get_my_tree)
    app.router.add_post("/api/tree", api_create_tree)
    app.router.add_get("/api/tree/{code}", api_get_tree)
    app.router.add_post("/api/tree/{code}/play", api_play_tree)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    print(f"Mini App serveri {PORT}-portda ishlamoqda...")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
