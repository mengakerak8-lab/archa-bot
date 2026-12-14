import asyncio
import hashlib
import hmac
import json
import logging
import os
import random
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qsl

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import database as db
from questions import QUESTIONS, REGIONS, TREE_THEMES

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("archa-bot")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip().rstrip("/")
ORNAMENT_COLORS = ["#e63946", "#2a9d8f", "#457b9d", "#f4a261", "#9b5de5", "#f15bb5", "#00bbf9"]
REQUIRED_QUESTIONS_COUNT = 11

bot: Optional[Bot] = None
dp = Dispatcher()
BOT_USERNAME = ""


def verify_init_data(init_data: str) -> Optional[Dict[str, Any]]:
    if not init_data:
        return None
    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        return None

    if BOT_TOKEN:
        data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
        secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        calculated_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calculated_hash, received_hash):
            return None

    user_json = parsed.get("user")
    if not user_json:
        return None
    try:
        return json.loads(user_json)
    except Exception:
        return None


def get_auth_user(x_telegram_init_data: Optional[str], x_dev_user_id: Optional[str]) -> Dict[str, Any]:
    if x_telegram_init_data:
        tg_user = verify_init_data(x_telegram_init_data)
        if tg_user:
            return db.upsert_user(
                user_id=int(tg_user["id"]),
                username=tg_user.get("username", ""),
                first_name=tg_user.get("first_name", "Do'st"),
            )
    if x_dev_user_id and x_dev_user_id.isdigit():
        return db.upsert_user(int(x_dev_user_id), "demo_user", "Mehmon")
    raise HTTPException(status_code=401, detail="Telegram orqali kiring")


def make_main_keyboard(owner_id: Optional[int] = None) -> Optional[InlineKeyboardMarkup]:
    if not WEBAPP_URL:
        return None
    open_url = f"{WEBAPP_URL}/?owner={owner_id}" if owner_id else f"{WEBAPP_URL}/"
    rows = [
        [
            InlineKeyboardButton(
                text="🎄 Do'stning archasini ochish" if owner_id else "🎄 Archani ochish",
                web_app=WebAppInfo(url=open_url),
            )
        ],
        [
            InlineKeyboardButton(text="🧩 O'yinlar & Puzzle", web_app=WebAppInfo(url=f"{WEBAPP_URL}/?tab=games")),
            InlineKeyboardButton(text="💌 Maktublar", web_app=WebAppInfo(url=f"{WEBAPP_URL}/?tab=letters")),
        ],
        [
            InlineKeyboardButton(text="🏆 Reyting & Viloyatlar", web_app=WebAppInfo(url=f"{WEBAPP_URL}/?tab=race")),
        ],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    user = message.from_user
    if not user:
        return
    db.upsert_user(user.id, user.username or "", user.first_name or "Do'st")

    args = message.text.split(maxsplit=1)
    owner_id: Optional[int] = None
    if len(args) > 1 and args[1].startswith("ref_"):
        raw_id = args[1].replace("ref_", "").strip()
        if raw_id.isdigit():
            owner_id = int(raw_id)

    if owner_id and owner_id != user.id:
        owner = db.get_user(owner_id)
        owner_name = owner["display_name"] if owner else "Do'stingiz"
        text = (
            f"🎄 <b>Salom, {user.first_name}!</b>\n\n"
            f"<b>{owner_name}</b> sizni o'z Yangi yil archasiga taklif qildi!\n"
            f"11 ta savolga javob bering — ballingizga qarab archaga Telegram nikingiz yozilgan o'yinchoq shar osiladi!"
        )
    else:
        text = (
            f"🎄 <b>Salom, {user.first_name}!</b>\n\n"
            f"<b>Archa — Yangi yil o'yini.</b>\n"
            f"33 ta tayyor savoldan tanlang yoki o'zingiz shaxsiy savol qo'shib 11 ta savollik archa yasang. "
            f"Kim ko'p topsa, archangning eng tepasida turadi!"
        )

    kb = make_main_keyboard(owner_id)
    if kb:
        await message.answer(text, reply_markup=kb)
    else:
        await message.answer(
            text + "\n\n⚠️ <i>WEBAPP_URL hali sozlanmagan. Render Environment Variables ga qo'shing.</i>"
        )


async def notify_user(user_id: int, text: str) -> None:
    if not bot:
        return
    try:
        kb = make_main_keyboard()
        await bot.send_message(chat_id=user_id, text=text, reply_markup=kb)
    except Exception as exc:
        logger.debug("Notification failed for %s: %s", user_id, exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot, BOT_USERNAME
    db.init_db()
    polling_task: Optional[asyncio.Task] = None
    if BOT_TOKEN:
        bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
        me = await bot.get_me()
        BOT_USERNAME = me.username or ""
        logger.info("Bot started as @%s", BOT_USERNAME)
        polling_task = asyncio.create_task(dp.start_polling(bot, handle_signals=False))
    else:
        logger.warning("BOT_TOKEN is not set; running web server only.")
    try:
        yield
    finally:
        if polling_task:
            polling_task.cancel()
            try:
                await polling_task
            except asyncio.CancelledError:
                pass
        if bot:
            await bot.session.close()


app = FastAPI(title="Archa Telegram Mini App", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")


class OptionItem(BaseModel):
    emoji: str = "✨"
    text: str


class QuizQuestionItem(BaseModel):
    category: str = "Shaxsiy"
    text: str
    options: List[OptionItem]
    correct_idx: int


class QuizPayload(BaseModel):
    display_name: str
    questions: List[QuizQuestionItem]


class PlayPayload(BaseModel):
    answers: List[int]


class LetterPayload(BaseModel):
    message: str
    is_anonymous: bool = False


class SettingsPayload(BaseModel):
    display_name: Optional[str] = None
    tree_theme: Optional[str] = None
    region: Optional[str] = None
    sound_enabled: Optional[bool] = None


class GameScorePayload(BaseModel):
    game: str
    points: int


@app.get("/")
async def serve_index():
    return FileResponse("static/index.html")


@app.get("/health")
async def health():
    return {"status": "ok", "bot": BOT_USERNAME}


@app.get("/api/me")
async def api_me(
    x_telegram_init_data: Optional[str] = Header(default=None),
    x_dev_user_id: Optional[str] = Header(default=None),
):
    user = get_auth_user(x_telegram_init_data, x_dev_user_id)
    my_questions = db.get_user_quiz(user["user_id"])
    ornaments = db.get_tree_ornaments(user["user_id"])
    played = db.get_played_trees(user["user_id"])
    letters = db.get_letters(user["user_id"])
    return {
        "user": user,
        "has_tree": len(my_questions) == REQUIRED_QUESTIONS_COUNT,
        "my_questions": my_questions,
        "all_questions": QUESTIONS,
        "required_count": REQUIRED_QUESTIONS_COUNT,
        "ornaments": ornaments,
        "played_trees": played,
        "letters": letters,
        "themes": TREE_THEMES,
        "regions": REGIONS,
        "bot_username": BOT_USERNAME,
    }


@app.post("/api/quiz")
async def api_save_quiz(
    payload: QuizPayload,
    x_telegram_init_data: Optional[str] = Header(default=None),
    x_dev_user_id: Optional[str] = Header(default=None),
):
    user = get_auth_user(x_telegram_init_data, x_dev_user_id)
    if len(payload.questions) != REQUIRED_QUESTIONS_COUNT:
        raise HTTPException(status_code=400, detail=f"Aniq {REQUIRED_QUESTIONS_COUNT} ta savol bo'lishi kerak")

    cleaned = []
    for q in payload.questions:
        opts = [o.model_dump() for o in q.options if o.text.strip()]
        if len(opts) < 2:
            raise HTTPException(status_code=400, detail="Har bir savolda kamida 2 ta variant bo'lishi kerak")
        c_idx = max(0, min(q.correct_idx, len(opts) - 1))
        cleaned.append(
            {
                "category": q.category.strip()[:24] or "Savol",
                "text": q.text.strip()[:160],
                "options": opts[:4],
                "correct_idx": c_idx,
            }
        )

    db.save_user_quiz(user["user_id"], payload.display_name, cleaned)
    return {"ok": True}


@app.get("/api/tree/{owner_id}")
async def api_get_tree(
    owner_id: int,
    x_telegram_init_data: Optional[str] = Header(default=None),
    x_dev_user_id: Optional[str] = Header(default=None),
):
    viewer = get_auth_user(x_telegram_init_data, x_dev_user_id)
    owner = db.get_user(owner_id)
    if not owner:
        raise HTTPException(status_code=404, detail="Archa topilmadi")
    owner_questions = db.get_user_quiz(owner_id)
    if len(owner_questions) < REQUIRED_QUESTIONS_COUNT:
        raise HTTPException(status_code=404, detail="Bu foydalanuvchi hali archa yasamagan")

    safe_questions = [
        {"category": q["category"], "text": q["text"], "options": q["options"]}
        for q in owner_questions
    ]
    ornaments = db.get_tree_ornaments(owner_id)
    already_played = next((o for o in ornaments if o["player_id"] == viewer["user_id"]), None)
    return {
        "owner": {
            "user_id": owner["user_id"],
            "display_name": owner["display_name"],
            "tree_theme": owner["tree_theme"],
            "region": owner["region"],
        },
        "questions": safe_questions,
        "ornaments": ornaments,
        "already_played": already_played,
        "themes": TREE_THEMES,
    }


@app.post("/api/play/{owner_id}")
async def api_play_tree(
    owner_id: int,
    payload: PlayPayload,
    x_telegram_init_data: Optional[str] = Header(default=None),
    x_dev_user_id: Optional[str] = Header(default=None),
):
    player = get_auth_user(x_telegram_init_data, x_dev_user_id)
    if player["user_id"] == owner_id:
        raise HTTPException(status_code=400, detail="O'z archangizni o'ynay olmaysiz")
    owner = db.get_user(owner_id)
    if not owner:
        raise HTTPException(status_code=404, detail="Archa topilmadi")

    owner_questions = db.get_user_quiz(owner_id)
    if len(payload.answers) != len(owner_questions):
        raise HTTPException(status_code=400, detail="Barcha savollarga javob bering")

    nick = f"@{player['username']}" if player.get("username") else (player.get("first_name") or player.get("display_name") or "Do'st")
    color = random.choice(ORNAMENT_COLORS)
    result = db.save_friend_attempt(
        owner_id=owner_id,
        player_id=player["user_id"],
        player_name=player["display_name"] or player["first_name"] or "Do'st",
        player_nick=nick,
        player_answers=payload.answers,
        ornament_color=color,
    )
    asyncio.create_task(
        notify_user(
            owner_id,
            f"🎄 <b>{nick}</b> archangizdagi testni o'ynadi!\n"
            f"Natija: <b>{result['score']}/{result['total']}</b> ✨",
        )
    )
    return result


@app.post("/api/letter/{owner_id}")
async def api_send_letter(
    owner_id: int,
    payload: LetterPayload,
    x_telegram_init_data: Optional[str] = Header(default=None),
    x_dev_user_id: Optional[str] = Header(default=None),
):
    sender = get_auth_user(x_telegram_init_data, x_dev_user_id)
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="Xat matnini yozing")
    db.add_letter(
        to_user_id=owner_id,
        from_user_id=sender["user_id"],
        from_name=sender["display_name"] or sender["first_name"],
        message=payload.message,
        is_anonymous=payload.is_anonymous,
    )
    who = "Sirli do'st" if payload.is_anonymous else sender["display_name"]
    asyncio.create_task(
        notify_user(owner_id, f"💌 <b>{who}</b> sizga Yangi yil maktubi yubordi!")
    )
    return {"ok": True}


@app.post("/api/settings")
async def api_settings(
    payload: SettingsPayload,
    x_telegram_init_data: Optional[str] = Header(default=None),
    x_dev_user_id: Optional[str] = Header(default=None),
):
    user = get_auth_user(x_telegram_init_data, x_dev_user_id)
    db.update_user_settings(
        user_id=user["user_id"],
        display_name=payload.display_name,
        tree_theme=payload.tree_theme,
        region=payload.region,
        sound_enabled=payload.sound_enabled,
    )
    return {"ok": True}


@app.post("/api/reset")
async def api_reset(
    x_telegram_init_data: Optional[str] = Header(default=None),
    x_dev_user_id: Optional[str] = Header(default=None),
):
    user = get_auth_user(x_telegram_init_data, x_dev_user_id)
    db.reset_tree(user["user_id"])
    return {"ok": True}


@app.post("/api/game-score")
async def api_game_score(
    payload: GameScorePayload,
    x_telegram_init_data: Optional[str] = Header(default=None),
    x_dev_user_id: Optional[str] = Header(default=None),
):
    user = get_auth_user(x_telegram_init_data, x_dev_user_id)
    pts = max(0, min(int(payload.points), 100))
    new_total = db.add_points(user["user_id"], pts)
    return {"points": new_total}


@app.get("/api/leaderboard")
async def api_leaderboard():
    return {
        "regions": db.get_region_leaderboard(),
        "top_trees": db.get_top_trees(),
    }
