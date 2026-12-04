import asyncio
import io
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone, timedelta

from aiohttp import web
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart, CommandObject, Command
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
    WebAppInfo,
    BufferedInputFile,
)
from PIL import Image, ImageDraw, ImageFont

# --- SOZLAMALAR ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "BU_YERGA_BOT_TOKEN_YOZING")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://sizning-domeningiz.onrender.com").rstrip("/")
PORT = int(os.getenv("PORT", 8080))
ADMIN_ID = 8477346575
DB_PATH = "archa.db"
UZ_TZ = timezone(timedelta(hours=5))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
BOT_USERNAME = ""

# Admin holatlari (bosqichma-bosqich kiritish uchun)
ADMIN_STATE = {}


# --- MA'LUMOTLAR BAZASI ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS trees (
            code TEXT PRIMARY KEY,
            owner_id INTEGER UNIQUE,
            owner_name TEXT,
            questions_json TEXT,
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
    c.execute("""
        CREATE TABLE IF NOT EXISTS letters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tree_code TEXT,
            owner_id INTEGER,
            friend_id INTEGER,
            friend_name TEXT,
            text TEXT,
            sent INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(tree_code, friend_id)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS calendar_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            event_date TEXT,
            title TEXT,
            reminded INTEGER DEFAULT 0
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS required_channels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id TEXT UNIQUE,
            title TEXT,
            url TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS directory_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_type TEXT,
            title TEXT,
            url TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS game_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_id TEXT,
            room_id TEXT,
            user_id INTEGER,
            user_name TEXT,
            score INTEGER,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(game_id, room_id, user_id)
        )
    """)
    conn.commit()
    conn.close()


# --- ADMIN KLAVIATURALARI ---
def admin_main_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Statistika"), KeyboardButton(text="📣 Reklama")],
            [KeyboardButton(text="🔒 Majburiy obuna"), KeyboardButton(text="📢 Kanallar")],
            [KeyboardButton(text="🤖 Botlar"), KeyboardButton(text="🎄 Archa")],
            [KeyboardButton(text="⬅️ Asosiy menyu")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Bo‘limni tanlang",
    )


def cancel_kb():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
        resize_keyboard=True,
    )


# --- MAJBURIY OBUNA TEKSHIRUVI ---
async def get_unsubscribed(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    channels = conn.execute("SELECT chat_id, title, url FROM required_channels").fetchall()
    conn.close()

    missing = []
    for chat_id, title, url in channels:
        try:
            member = await bot.get_chat_member(chat_id=chat_id, user_id=user_id)
            if member.status in ("left", "kicked"):
                missing.append((title, url))
        except Exception:
            pass
    return missing


def build_sub_keyboard(missing, start_arg=""):
    rows = [[InlineKeyboardButton(text=f"📢 {title}", url=url)] for title, url in missing]
    rows.append([InlineKeyboardButton(text="✅ Obuna bo‘ldim", callback_data=f"check_sub:{start_arg}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def send_welcome(target_message: types.Message, start_arg: str = "", is_admin: bool = False):
    if start_arg.startswith("game_"):
        parts = start_arg.split("_", 2)
        g_id = parts[1] if len(parts) > 1 else "dino"
        r_id = parts[2] if len(parts) > 2 else "global"
        url = f"{WEBAPP_URL}?game={g_id}&room={r_id}"
        text = (
            "🏆 <b>Do‘sting seni rekord o‘yinida bellashuvga chaqirdi!</b>\n\n"
            "O‘yinga kir, yuqori ball to‘pla va jadvalda 1-o‘rinni egalla! 🔥"
        )
        btn_text = "🎮 Bellashuvga kirish"
    elif start_arg:
        url = f"{WEBAPP_URL}?tree={start_arg}"
        text = (
            "🎄 Do‘sting seni o‘z Yangi yil archasini bezashga taklif qildi!\n\n"
            "10 ta savolga javob ber — nechta to‘g‘ri topsang, o‘yinchog‘ing shuncha balandda osiladi.\n"
            "Oxirida do‘stingga Yangi yil tabrigi ham yozib qoldirishing mumkin ✨"
        )
        btn_text = "🎄 Archani ochish"
    else:
        url = WEBAPP_URL
        text = (
            "Yangi yil archasi, lekin do‘stlar bilan 🎄\n\n"
            "O‘zing haqingda 10 ta savol tuzib, archangni beza. Keyin havolani do‘stlaringga tashlaysan.\n\n"
            "Kim nechta to‘g‘ri topsa, o‘yinchog‘i shuncha balandda osiladi. 10/10 topgan yulduzning tagida turadi ✨\n\n"
            "«Archa» tugmasini bos va boshla!"
        )
        btn_text = "🎄 Archa"

    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=btn_text, web_app=WebAppInfo(url=url))]]
    )
    await target_message.answer(text, reply_markup=kb, parse_mode="HTML")
    if is_admin:
        await target_message.answer("👑 <b>Admin paneli faol.</b> Bo‘limni tanlang:", reply_markup=admin_main_kb(), parse_mode="HTML")


# --- TELEGRAM BOT HANDLERLARI ---
@dp.message(CommandStart())
async def cmd_start(message: types.Message, command: CommandObject):
    ADMIN_STATE.pop(message.from_user.id, None)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR IGNORE INTO users (user_id, name) VALUES (?, ?)",
        (message.from_user.id, message.from_user.first_name or "Do‘st"),
    )
    conn.commit()
    conn.close()

    start_arg = command.args.strip() if command.args else ""
    is_admin = (message.from_user.id == ADMIN_ID)
    if not is_admin:
        missing = await get_unsubscribed(message.from_user.id)
        if missing:
            await message.answer(
                "🎄 Botdan foydalanish uchun quyidagi kanallarga obuna bo‘ling:",
                reply_markup=build_sub_keyboard(missing, start_arg),
            )
            return

    await send_welcome(message, start_arg, is_admin=is_admin)


@dp.callback_query(F.data.startswith("check_sub:"))
async def cb_check_sub(callback: types.CallbackQuery):
    start_arg = callback.data.split(":", 1)[1]
    missing = await get_unsubscribed(callback.from_user.id)
    if missing:
        await callback.answer("Hali hamma kanallarga obuna bo‘lmadingiz!", show_alert=True)
        return
    await callback.message.delete()
    await send_welcome(callback.message, start_arg, is_admin=(callback.from_user.id == ADMIN_ID))


# --- TUGMALI ADMIN PANEL ---
@dp.message(Command("admin"))
async def cmd_admin(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    ADMIN_STATE.pop(ADMIN_ID, None)
    await message.answer("👑 <b>Admin paneli</b>\nPastdagi tugmalardan bo‘limni tanlang:", reply_markup=admin_main_kb(), parse_mode="HTML")


@dp.message(F.from_user.id == ADMIN_ID, F.text == "❌ Bekor qilish")
async def admin_cancel(message: types.Message):
    ADMIN_STATE.pop(ADMIN_ID, None)
    await message.answer("Bekor qilindi.", reply_markup=admin_main_kb())


@dp.message(F.from_user.id == ADMIN_ID, F.text == "⬅️ Asosiy menyu")
async def admin_exit(message: types.Message):
    ADMIN_STATE.pop(ADMIN_ID, None)
    await message.answer("Asosiy menyuga qaytdingiz. Qayta ochish uchun /admin yozing.", reply_markup=ReplyKeyboardRemove())


@dp.message(F.from_user.id == ADMIN_ID, F.text == "🎄 Archa")
async def admin_open_archa(message: types.Message):
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🎄 Archani ochish", web_app=WebAppInfo(url=WEBAPP_URL))]]
    )
    await message.answer("Mini Appni ochish uchun bosing:", reply_markup=kb)


@dp.message(F.from_user.id == ADMIN_ID, F.text == "📊 Statistika")
async def admin_stats(message: types.Message):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    u = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    t = c.execute("SELECT COUNT(*) FROM trees").fetchone()[0]
    o = c.execute("SELECT COUNT(*) FROM ornaments").fetchone()[0]
    l = c.execute("SELECT COUNT(*) FROM letters").fetchone()[0]
    conn.close()
    await message.answer(
        f"📊 <b>Bot statistikasi</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{u}</b>\n"
        f"🎄 Yaratilgan archalar: <b>{t}</b>\n"
        f"🎁 Osilgan o‘yinchoqlar: <b>{o}</b>\n"
        f"💌 Yangi yil xatlari: <b>{l}</b>",
        parse_mode="HTML",
        reply_markup=admin_main_kb(),
    )


@dp.message(F.from_user.id == ADMIN_ID, F.text == "📣 Reklama")
async def admin_broadcast_start(message: types.Message):
    ADMIN_STATE[ADMIN_ID] = {"step": "broadcast"}
    await message.answer(
        "📣 <b>Reklama / Xabar yuborish</b>\n\nBarcha foydalanuvchilarga yuboriladigan xabarni (matn, rasm yoki video) yuboring:",
        parse_mode="HTML",
        reply_markup=cancel_kb(),
    )


@dp.message(F.from_user.id == ADMIN_ID, F.text == "🔒 Majburiy obuna")
async def admin_subs_menu(message: types.Message):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT id, chat_id, title, url FROM required_channels").fetchall()
    conn.close()

    kb_rows = [[InlineKeyboardButton(text="➕ Majburiy kanal qo‘shish", callback_data="adm:add_sub")]]
    for r in rows:
        kb_rows.append([InlineKeyboardButton(text=f"🗑 {r[2]} ({r[1]})", callback_data=f"adm:del_sub:{r[0]}")])

    await message.answer(
        f"🔒 <b>Majburiy obuna kanallari ({len(rows)} ta)</b>\nO‘chirish uchun kanal ustiga bosing:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows),
    )


@dp.message(F.from_user.id == ADMIN_ID, F.text == "📢 Kanallar")
async def admin_channels_menu(message: types.Message):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT id, title, url FROM directory_items WHERE item_type='channel'").fetchall()
    conn.close()

    kb_rows = []
    if len(rows) < 11:
        kb_rows.append([InlineKeyboardButton(text="➕ Kanal / Guruh qo‘shish", callback_data="adm:add_ch")])
    for r in rows:
        kb_rows.append([InlineKeyboardButton(text=f"🗑 {r[1]}", callback_data=f"adm:del_item:{r[0]}")])

    await message.answer(
        f"📢 <b>Kanallar va Guruhlar bo‘limi ({len(rows)}/11)</b>\nO‘chirish uchun nom ustiga bosing:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows),
    )


@dp.message(F.from_user.id == ADMIN_ID, F.text == "🤖 Botlar")
async def admin_bots_menu(message: types.Message):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT id, title, url FROM directory_items WHERE item_type='bot'").fetchall()
    conn.close()

    kb_rows = []
    if len(rows) < 7:
        kb_rows.append([InlineKeyboardButton(text="➕ Bot qo‘shish", callback_data="adm:add_bot")])
    for r in rows:
        kb_rows.append([InlineKeyboardButton(text=f"🗑 {r[1]}", callback_data=f"adm:del_item:{r[0]}")])

    await message.answer(
        f"🤖 <b>Botlar bo‘limi ({len(rows)}/7)</b>\nO‘chirish uchun nom ustiga bosing:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows),
    )


@dp.callback_query(F.from_user.id == ADMIN_ID, F.data.startswith("adm:"))
async def admin_callbacks(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    action = parts[1]

    if action == "add_sub":
        ADMIN_STATE[ADMIN_ID] = {"step": "add_sub"}
        await callback.message.answer(
            "🔒 Majburiy kanalni shu formatda yuboring:\n<code>@kanal_useri | Kanal nomi | https://t.me/kanal_useri</code>\n\n<i>(Eslatma: Bot shu kanalda admin bo‘lishi kerak)</i>",
            parse_mode="HTML",
            reply_markup=cancel_kb(),
        )
    elif action == "del_sub":
        conn = sqlite3.connect(DB_PATH)
        conn.execute("DELETE FROM required_channels WHERE id = ?", (int(parts[2]),))
        conn.commit()
        conn.close()
        await callback.answer("O‘chirildi!", show_alert=True)
        await callback.message.delete()
    elif action == "add_ch":
        ADMIN_STATE[ADMIN_ID] = {"step": "add_ch"}
        await callback.message.answer(
            "📢 Kanal yoki guruhni shu formatda yuboring:\n<code>Yangi yil chati | https://t.me/...</code>",
            parse_mode="HTML",
            reply_markup=cancel_kb(),
        )
    elif action == "add_bot":
        ADMIN_STATE[ADMIN_ID] = {"step": "add_bot"}
        await callback.message.answer(
            "🤖 Botni shu formatda yuboring:\n<code>Kino bot | https://t.me/...</code>",
            parse_mode="HTML",
            reply_markup=cancel_kb(),
        )
    elif action == "del_item":
        conn = sqlite3.connect(DB_PATH)
        conn.execute("DELETE FROM directory_items WHERE id = ?", (int(parts[2]),))
        conn.commit()
        conn.close()
        await callback.answer("O‘chirildi!", show_alert=True)
        await callback.message.delete()
    await callback.answer()


@dp.message(F.from_user.id == ADMIN_ID)
async def admin_state_handler(message: types.Message):
    st = ADMIN_STATE.get(ADMIN_ID)
    if not st:
        return

    step = st["step"]
    if step == "broadcast":
        ADMIN_STATE.pop(ADMIN_ID, None)
        conn = sqlite3.connect(DB_PATH)
        uids = [r[0] for r in conn.execute("SELECT user_id FROM users").fetchall()]
        conn.close()
        ok = 0
        for uid in uids:
            try:
                await message.copy_to(uid)
                ok += 1
            except Exception:
                pass
        await message.answer(f"✅ Xabar <b>{ok}/{len(uids)}</b> kishiga yuborildi!", parse_mode="HTML", reply_markup=admin_main_kb())

    elif step == "add_sub":
        parts = [p.strip() for p in (message.text or "").split("|")]
        if len(parts) != 3:
            await message.answer("❌ Format noto‘g‘ri!\nTo‘g‘ri format: <code>@kanal | Nomi | https://t.me/kanal</code>", parse_mode="HTML")
            return
        conn = sqlite3.connect(DB_PATH)
        conn.execute("INSERT OR REPLACE INTO required_channels (chat_id, title, url) VALUES (?, ?, ?)", (parts[0], parts[1], parts[2]))
        conn.commit()
        conn.close()
        ADMIN_STATE.pop(ADMIN_ID, None)
        await message.answer(f"✅ Majburiy kanal qo‘shildi: <b>{parts[1]}</b>", parse_mode="HTML", reply_markup=admin_main_kb())

    elif step in ("add_ch", "add_bot"):
        parts = [p.strip() for p in (message.text or "").split("|")]
        if len(parts) != 2:
            await message.answer("❌ Format noto‘g‘ri!\nTo‘g‘ri format: <code>Nomi | https://t.me/...</code>", parse_mode="HTML")
            return
        itype = "channel" if step == "add_ch" else "bot"
        limit = 11 if itype == "channel" else 7
        conn = sqlite3.connect(DB_PATH)
        cnt = conn.execute("SELECT COUNT(*) FROM directory_items WHERE item_type=?", (itype,)).fetchone()[0]
        if cnt >= limit:
            conn.close()
            ADMIN_STATE.pop(ADMIN_ID, None)
            await message.answer(f"❌ Limit to‘lgan ({limit}/{limit})!", reply_markup=admin_main_kb())
            return
        conn.execute("INSERT INTO directory_items (item_type, title, url) VALUES (?, ?, ?)", (itype, parts[0], parts[1]))
        conn.commit()
        conn.close()
        ADMIN_STATE.pop(ADMIN_ID, None)
        await message.answer(f"✅ Qo‘shildi: <b>{parts[0]}</b> ({cnt+1}/{limit})", parse_mode="HTML", reply_markup=admin_main_kb())


# --- INSTAGRAM STORY RASM YARATISH ---
def generate_story_image(owner_name: str) -> bytes:
    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), "#172a45")
    draw = ImageDraw.Draw(img)

    for y in range(0, H, 12):
        r = int(15 + (y / H) * 15)
        g = int(32 + (y / H) * 20)
        b = int(60 + (y / H) * 25)
        draw.rectangle([0, y, W, y + 12], fill=(r, g, b))

    import random
    rng = random.Random(42)
    for _ in range(90):
        x, y = rng.randint(20, W - 20), rng.randint(20, H - 20)
        rad = rng.randint(3, 8)
        draw.ellipse([x - rad, y - rad, x + rad, y + rad], fill="#d8e6ff")

    cx = W // 2
    tiers = [
        (430, 580, 110),
        (540, 720, 165),
        (670, 880, 220),
        (820, 1060, 275),
        (990, 1250, 330),
    ]
    for top_y, bot_y, half_w in tiers:
        draw.polygon([(cx, top_y), (cx - half_w, bot_y), (cx + half_w, bot_y)], fill="#1c7c40")

    draw.rectangle([cx - 80, 1250, cx + 80, 1340], fill="#d97706")
    draw.ellipse([cx - 42, 360, cx + 42, 444], fill="#facc15")

    try:
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
        font_med = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 44)
    except Exception:
        font_big = ImageFont.load_default()
        font_med = ImageFont.load_default()

    draw.text((cx, 170), f"{owner_name} archasi", fill="#ffffff", font=font_big, anchor="mm")
    draw.text((cx, 260), "Meni qanchalik yaxshi bilasan?", fill="#fde047", font=font_med, anchor="mm")
    draw.text((cx, 1460), "10 ta savolga javob ber!", fill="#ffffff", font=font_big, anchor="mm")
    draw.text((cx, 1550), "10/10 topgan yulduz tagida turadi", fill="#93c5fd", font=font_med, anchor="mm")
    draw.rounded_rectangle([220, 1640, 860, 1750], radius=30, fill="#22c55e")
    draw.text((cx, 1695), "HAVOLANI SHU YERGA QO'Y", fill="#ffffff", font=font_med, anchor="mm")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# --- FON VAZIFALARI (YANGI YIL XATLARI + KALENDAR ESLATMALARI) ---
async def scheduler_loop():
    while True:
        try:
            now = datetime.now(UZ_TZ)
            today_str = now.strftime("%Y-%m-%d")

            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()

            if now.hour >= 8:
                events = c.execute(
                    "SELECT id, user_id, title FROM calendar_events WHERE event_date = ? AND reminded = 0",
                    (today_str,),
                ).fetchall()
                for ev_id, uid, title in events:
                    try:
                        await bot.send_message(uid, f"📅 <b>Kalendar eslatmasi!</b>\n\nBugun: <b>{title}</b>", parse_mode="HTML")
                        c.execute("UPDATE calendar_events SET reminded = 1 WHERE id = ?", (ev_id,))
                    except Exception:
                        pass

            if now.month == 1 and now.day == 1:
                letters = c.execute("SELECT id, owner_id, friend_name, text FROM letters WHERE sent = 0").fetchall()
                for l_id, owner_id, friend_name, text in letters:
                    try:
                        msg = (
                            f"🎉 <b>Yangi yilingiz bilan!</b>\n\n"
                            f"💌 Sizga <b>{friend_name}</b> dan Yangi yil xati:\n\n"
                            f"«{text}»"
                        )
                        await bot.send_message(owner_id, msg, parse_mode="HTML")
                        c.execute("UPDATE letters SET sent = 1 WHERE id = ?", (l_id,))
                    except Exception:
                        pass

            conn.commit()
            conn.close()
        except Exception as e:
            print("Scheduler xatosi:", e)

        await asyncio.sleep(60)


# --- WEB API (MINI APP) ---
async def handle_index(request):
    return web.FileResponse("./index.html")


async def handle_games_js(request):
    return web.FileResponse("./games.js")


async def api_get_my_tree(request):
    user_id = int(request.match_info["user_id"])
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT code FROM trees WHERE owner_id = ?", (user_id,)).fetchone()
    conn.close()
    return web.json_response({"code": row[0] if row else None, "bot_username": BOT_USERNAME})


async def api_create_tree(request):
    data = await request.json()
    owner_id = int(data["owner_id"])
    owner_name = str(data.get("owner_name", "Do‘st"))[:30]
    questions = data.get("questions", [])

    if len(questions) != 10:
        return web.json_response({"error": "10 ta savol kerak"}, status=400)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    row = c.execute("SELECT code FROM trees WHERE owner_id = ?", (owner_id,)).fetchone()
    if row:
        code = row[0]
        c.execute(
            "UPDATE trees SET owner_name = ?, questions_json = ? WHERE owner_id = ?",
            (owner_name, json.dumps(questions, ensure_ascii=False), owner_id),
        )
        c.execute("DELETE FROM ornaments WHERE tree_code = ?", (code,))
    else:
        code = secrets.token_urlsafe(6).replace("-", "").replace("_", "")[:8]
        c.execute(
            "INSERT INTO trees (code, owner_id, owner_name, questions_json) VALUES (?, ?, ?, ?)",
            (code, owner_id, owner_name, json.dumps(questions, ensure_ascii=False)),
        )
    conn.commit()
    conn.close()
    return web.json_response({"code": code, "bot_username": BOT_USERNAME})


async def api_get_tree(request):
    code = request.match_info["code"]
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    tree = c.execute("SELECT code, owner_id, owner_name, questions_json FROM trees WHERE code = ?", (code,)).fetchone()
    if not tree:
        conn.close()
        return web.json_response({"error": "Archa topilmadi"}, status=404)

    ornaments = [
        {"friend_id": r[0], "friend_name": r[1], "icon": r[2], "score": r[3]}
        for r in c.execute(
            "SELECT friend_id, friend_name, icon, score FROM ornaments WHERE tree_code = ? ORDER BY score DESC, id ASC",
            (code,),
        ).fetchall()
    ]
    letter_senders = [
        {"friend_id": r[0], "friend_name": r[1]}
        for r in c.execute("SELECT friend_id, friend_name FROM letters WHERE tree_code = ?", (code,)).fetchall()
    ]
    conn.close()

    raw_qs = json.loads(tree[3])
    public_qs = [{"q": q["q"], "a": q["a"]} for q in raw_qs]

    return web.json_response({
        "code": tree[0],
        "owner_id": tree[1],
        "owner_name": tree[2],
        "questions": public_qs,
        "ornaments": ornaments,
        "letter_senders": letter_senders,
        "bot_username": BOT_USERNAME,
    })


async def api_play_tree(request):
    code = request.match_info["code"]
    data = await request.json()
    friend_id = int(data["friend_id"])
    friend_name = str(data.get("friend_name", "Mehmon"))[:30]
    icon = str(data.get("icon", "🔴"))[:4]
    guesses = data.get("answers", [])

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    row = c.execute("SELECT questions_json FROM trees WHERE code = ?", (code,)).fetchone()
    if not row:
        conn.close()
        return web.json_response({"error": "Archa topilmadi"}, status=404)

    questions = json.loads(row[0])
    score = sum(1 for q, g in zip(questions, guesses) if q["correct"] == g)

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
    return web.json_response({"score": score})


async def api_save_letter(request):
    code = request.match_info["code"]
    data = await request.json()
    friend_id = int(data["friend_id"])
    friend_name = str(data.get("friend_name", "Mehmon"))[:30]
    text = str(data.get("text", "")).strip()[:500]
    if not text:
        return web.json_response({"error": "Bo‘sh xat"}, status=400)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    row = c.execute("SELECT owner_id FROM trees WHERE code = ?", (code,)).fetchone()
    if not row:
        conn.close()
        return web.json_response({"error": "Archa topilmadi"}, status=404)

    owner_id = row[0]
    c.execute(
        """
        INSERT INTO letters (tree_code, owner_id, friend_id, friend_name, text)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(tree_code, friend_id) DO UPDATE SET
            friend_name = excluded.friend_name,
            text = excluded.text
        """,
        (code, owner_id, friend_id, friend_name, text),
    )
    conn.commit()
    conn.close()
    return web.json_response({"ok": True})


async def api_send_story(request):
    data = await request.json()
    user_id = int(data["user_id"])
    code = data["code"]
    owner_name = str(data.get("owner_name", "Do‘st"))[:25]

    link = f"https://t.me/{BOT_USERNAME}?start={code}"
    img_bytes = generate_story_image(owner_name)
    photo = BufferedInputFile(img_bytes, filename="archa_story.png")
    caption = (
        f"📸 <b>Instagram Stories uchun tayyor rasm!</b>\n\n"
        f"1. Shu rasmni Instagram Stories'ga yuklang.\n"
        f"2. Stikerlardan <b>Link</b> ni tanlab, quyidagi havolani joylang:\n\n"
        f"<code>{link}</code>"
    )
    try:
        await bot.send_photo(chat_id=user_id, photo=photo, caption=caption, parse_mode="HTML")
        return web.json_response({"ok": True})
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)


async def api_get_calendar(request):
    user_id = int(request.match_info["user_id"])
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT id, event_date, title FROM calendar_events WHERE user_id = ? ORDER BY event_date ASC",
        (user_id,),
    ).fetchall()
    conn.close()
    return web.json_response({"events": [{"id": r[0], "date": r[1], "title": r[2]} for r in rows]})


async def api_add_calendar(request):
    data = await request.json()
    user_id = int(data["user_id"])
    event_date = str(data["date"])
    title = str(data["title"]).strip()[:100]
    if not title:
        return web.json_response({"error": "Nom kiriting"}, status=400)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO calendar_events (user_id, event_date, title) VALUES (?, ?, ?)", (user_id, event_date, title))
    conn.commit()
    conn.close()
    return web.json_response({"ok": True})


async def api_del_calendar(request):
    ev_id = int(request.match_info["ev_id"])
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM calendar_events WHERE id = ?", (ev_id,))
    conn.commit()
    conn.close()
    return web.json_response({"ok": True})


async def api_get_directory(request):
    conn = sqlite3.connect(DB_PATH)
    chs = [
        {"id": r[0], "title": r[1], "url": r[2]}
        for r in conn.execute("SELECT id, title, url FROM directory_items WHERE item_type='channel' LIMIT 11").fetchall()
    ]
    bots = [
        {"id": r[0], "title": r[1], "url": r[2]}
        for r in conn.execute("SELECT id, title, url FROM directory_items WHERE item_type='bot' LIMIT 7").fetchall()
    ]
    conn.close()
    return web.json_response({"channels": chs, "bots": bots})


async def api_get_scores(request):
    game_id = request.match_info["game_id"]
    room_id = request.match_info["room_id"]
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT user_id, user_name, score FROM game_scores WHERE game_id = ? AND room_id = ? ORDER BY score DESC LIMIT 30",
        (game_id, room_id),
    ).fetchall()
    conn.close()
    return web.json_response({
        "scores": [{"user_id": r[0], "user_name": r[1], "score": r[2]} for r in rows],
        "bot_username": BOT_USERNAME,
    })


async def api_post_score(request):
    data = await request.json()
    game_id = str(data["game_id"])[:30]
    room_id = str(data.get("room_id", "global"))[:30]
    user_id = int(data["user_id"])
    user_name = str(data.get("user_name", "O‘yinchi"))[:25]
    score = int(data["score"])

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        INSERT INTO game_scores (game_id, room_id, user_id, user_name, score)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(game_id, room_id, user_id) DO UPDATE SET
            user_name = excluded.user_name,
            score = MAX(game_scores.score, excluded.score),
            updated_at = CURRENT_TIMESTAMP
        """,
        (game_id, room_id, user_id, user_name, score),
    )
    conn.commit()
    rows = conn.execute(
        "SELECT user_id, user_name, score FROM game_scores WHERE game_id = ? AND room_id = ? ORDER BY score DESC LIMIT 30",
        (game_id, room_id),
    ).fetchall()
    conn.close()
    return web.json_response({
        "scores": [{"user_id": r[0], "user_name": r[1], "score": r[2]} for r in rows],
        "bot_username": BOT_USERNAME,
    })


async def main():
    global BOT_USERNAME
    init_db()

    me = await bot.get_me()
    BOT_USERNAME = me.username
    print(f"Bot ishga tushdi: @{BOT_USERNAME}")

    app = web.Application()
    app.router.add_get("/", handle_index)
    app.router.add_get("/games.js", handle_games_js)
    app.router.add_get("/api/my-tree/{user_id}", api_get_my_tree)
    app.router.add_post("/api/tree", api_create_tree)
    app.router.add_get("/api/tree/{code}", api_get_tree)
    app.router.add_post("/api/tree/{code}/play", api_play_tree)
    app.router.add_post("/api/tree/{code}/letter", api_save_letter)
    app.router.add_post("/api/send-story", api_send_story)
    app.router.add_get("/api/calendar/{user_id}", api_get_calendar)
    app.router.add_post("/api/calendar", api_add_calendar)
    app.router.add_delete("/api/calendar/{ev_id}", api_del_calendar)
    app.router.add_get("/api/directory", api_get_directory)
    app.router.add_get("/api/scores/{game_id}/{room_id}", api_get_scores)
    app.router.add_post("/api/scores", api_post_score)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    print(f"Mini App serveri {PORT}-portda ishlamoqda...")

    asyncio.create_task(scheduler_loop())
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
