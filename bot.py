import asyncio
import html
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

import aiohttp
from aiohttp import web
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ChatMemberStatus, ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

# =====================================================================
# 1. ОСНОВНЫЕ НАСТРОЙКИ БОТА (ТОКЕН БЕРЁТСЯ ИЗ ПЕРЕМЕННЫХ ОКРУЖЕНИЯ)
# =====================================================================

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
if not BOT_TOKEN:
    raise RuntimeError("Ошибка: переменная окружения BOT_TOKEN не задана!")

CHANNEL_ID = -1001211466666
CHANNEL_URL = "https://t.me/Yangiyolliklaruz"

GROUP_ID = -1005662520483
ADMIN_IDS = [1281646026, 105237766]

USERS_TXT_PATH = Path("users.txt")
STATE_JSON_PATH = Path("state.json")

TZ_TASHKENT = timezone(timedelta(hours=5))
PING_INTERVAL_SECONDS = 10

# =====================================================================
# 2. НАСТРОЙКИ ОПРОСА
# =====================================================================

WELCOME_TEXT = (
    "🎄🌲 Yangiyo‘lliklar uchun yil yakuni so‘rovnomasi!\n"
    "Yil yakunida Yangiyo‘lning eng yaxshilarini birgalikda aniqlaymiz! 🏆 Sizning fikringiz, tanlovingiz va ovozingiz shahrimizdagi eng yaxshi tashkilotlar, xizmatlar va maskanlarni e’tirof etishda muhim ahamiyatga ega.\n"
    "So‘rovnomada ishtirok eting, o‘zingiz munosib deb bilgan nomzodga ovoz bering va Yangiyo‘lning yil sarhisobini birgalikda qilaylik! 🤝"
)

FINISH_TEXT = (
    "🎉 So‘rovnomada ishtirok etganingiz uchun rahmat!\n"
    "✅ Sizning ovozingiz muvaffaqiyatli qabul qilindi!\n"
    "Yangiyo‘lning eng yaxshilarini aniqlashga qo‘shgan hissangiz uchun minnatdorchilik bildiramiz. Sizning fikringiz biz uchun muhim!\n"
    "🤝 Faolligingiz va befarq bo‘lmaganingiz uchun tashakkur!"
)

QUESTIONS: List[Dict[str, Any]] = [
    {
        "id": "q1",
        "text": "1. Eng yaxshi kommunal xizmatlar",
        "options": [
            "Suv oqova",
            "Elektr tarmoqlari",
            "Gaz ta’minoti",
            "BSK (shirkat)",
            "Toza hudud",
            "Obodonlashtirish",
        ],
        "allow_custom": True,
    },
    {
        "id": "q2",
        "text": "2. Yilning eng ishonchli texnika do‘koni",
        "options": [
            "Texno brend",
            "Texno city",
            "Idea",
            "Ishonch",
            "Imkon",
            "Hamroh",
            "Diskont",
            "Olmos",
            "Texnomart",
            "Texnomir",
            "IJD texnika do‘koni",
            "Texno baraka",
        ],
        "allow_custom": False,
    },
    {
        "id": "q3",
        "text": "3. Yilning eng yaxshi banki",
        "options": [
            "Hamkorbank",
            "Ipak Yo‘li banki",
            "Agrobank",
            "Xalq banki",
            "Davr Bank",
            "O‘zmilliybank (NBU)",
            "Biznesni rivojlantirish banki (BRB)",
            "Trastbank",
            "TBC Bank",
        ],
        "allow_custom": True,
    },
    {
        "id": "q4",
        "text": "4. 2026-yilning eng yaxshi kafe va choyxonasi — Yangiyo‘l",
        "options": [
            "Jizzax somsa",
            "Aka uka",
            "Tabaka 1",
            "Jiz biz",
            "Patriss",
            "Tog‘a jiyan",
            "Ulfatlar",
            "E’zoz",
            "Fartuna",
            "777",
            "Sushi shef",
            "Magnit",
            "Dilorom Tabaka",
            "Mango Cafe",
            "Selam",
            "O‘tov",
            "BRUNO Cafe & Bakery",
            "Ocean",
            "Sohil Baliq",
            "Yummy",
            "Oazis",
            "Tako",
            "Turkiston",
            "Salim Ota",
            "Diyor choyxonasi",
        ],
        "allow_custom": True,
    },
    {
        "id": "q5",
        "text": "5. 2026-yilning eng yaxshi maktabi — Yangiyo‘l shahri",
        "options": [
            "1-sonli maktab",
            "2-sonli maktab",
            "3-sonli maktab",
            "4-sonli maktab",
            "5-sonli maktab",
            "6-sonli maktab",
            "7-sonli maktab",
            "8-sonli maktab",
            "9-sonli maktab",
            "10-sonli maktab",
            "11-sonli maktab",
            "12-sonli maktab",
            "13-sonli maktab",
            "Ixtisoslashtirilgan maktab-internat",
        ],
        "allow_custom": True,
    },
    {
        "id": "q6",
        "text": "6. 2026-yilning eng yaxshi maktabi (Yangiyo‘l tumani)",
        "options": [
            "1-maktab",
            "2-maktab",
            "3-maktab",
            "4-maktab",
            "5-maktab",
            "6-maktab",
            "7-maktab",
            "8-maktab",
            "9-maktab",
            "10-maktab",
            "11-maktab",
            "12-maktab",
            "13-maktab",
            "14-maktab",
            "15-maktab",
            "16-maktab",
            "17-maktab",
            "18-maktab",
            "19-maktab",
            "20-maktab",
            "21-maktab",
            "22-maktab",
            "23-maktab",
            "24-maktab",
            "25-maktab",
            "26-maktab",
            "27-maktab",
            "28-maktab",
            "29-maktab",
        ],
        "allow_custom": False,
    },
    {
        "id": "q7",
        "text": "7. 2026-yilning eng yaxshi maktabi (Yangiyo‘l tumani) — 2-qism",
        "options": [
            "30-maktab",
            "31-maktab",
            "32-maktab",
            "33-maktab",
            "34-maktab",
            "36-maktab",
            "37-maktab",
            "38-maktab",
            "39-maktab",
            "40-maktab",
            "41-maktab",
            "42-maktab",
            "43-maktab",
            "44-maktab",
            "45-maktab",
            "46-maktab",
            "47-maktab",
            "48-maktab",
            "49-maktab",
            "50-maktab",
            "51-maktab",
            "52-maktab",
            "53-maktab",
            "54-maktab",
            "55-maktab",
            "56-maktab",
            "57-maktab",
            "58-maktab",
        ],
        "allow_custom": False,
    },
    {
        "id": "q8",
        "text": "8. 2026-yilning eng yaxshi tibbiyot muassasasi (Yangiyo‘l shahri va tumani)",
        "options": [
            "Yangiyo‘l shahar kasalxonasi",
            "Xalqobod kasalxonasi",
            "Oila Med",
            "Rustambek Niyat (Jamilya klinika)",
            "Doniyor klinika",
            "Medante",
            "Izzat Fayz",
            "Star Med",
            "Medeor",
            "Perfect Medical",
            "Medasfera",
            "Mushtariy Med Servis",
            "My Kids",
            "Kids Doctor",
        ],
        "allow_custom": True,
    },
    {
        "id": "q9",
        "text": "9. 2026-yilning eng yaxshi stomatologiya klinikasi (Yangiyo‘l shahri va tumani)",
        "options": [
            "Denta Implant Center (Oila Med)",
            "Doktor Tabassum Stomatologiya",
            "Maxmud Denta",
            "Miswak Dental",
            "NORMDENT",
            "Stomatologiya Farrux",
            "Karim-Mukaram Stoma",
            "MADIL DENTA",
            "Polat Dental Clinic",
            "Ali Dental Service",
            "Stoma Servis",
            "Sevara Dental",
            "Nodirbek-Javoxir Stom",
            "Vita Dent Lux",
            "Akmal Stom Servis",
        ],
        "allow_custom": True,
    },
    {
        "id": "q10",
        "text": "10. 2026-yilning eng yaxshi tibbiy laboratoriyasi (Yangiyo‘l shahri va tumani)",
        "options": [
            "Medline Yangiyo‘l",
            "Gemotest",
            "Labcenter",
            "Oila Med Klinika",
            "Rustambek Niyat (Jamilya klinika)",
            "Perfect Medical",
            "Medasfera",
            "StarMed S",
            "Doniyor Pro",
            "Aziya Yangiyul Shifo",
            "Kids Doctor",
        ],
        "allow_custom": True,
    },
    {
        "id": "q11",
        "text": "11. 2026-yilning eng yaxshi xususiy bog‘chasi (Yangiyo‘l shahri)",
        "options": [
            "Kinderlandiya",
            "Ocean Kids",
            "Smart Kids",
            "Happy kids",
            "PanDa Happy (nodavlat ta’lim tashkiloti, bolalar bog‘chasi va o‘quv markazi)",
            "Marvarid Kids",
            "Royal Kid",
            "Ozod kids",
            "Maryram Ona",
            "Izzatli Kids",
            "Semurg",
        ],
        "allow_custom": True,
    },
    {
        "id": "q12",
        "text": "12. 2026-yilning eng yaxshi xususiy bog‘chasi (Yangiyo‘l tumani)",
        "options": [
            "Star kids",
            "Beby land",
            "Quyoshcha",
            "Ozod kids",
            "Xidoyat 2",
            "Marifat ona",
            "MEGICAL KIDS",
            "Yasmina Kids",
            "Binafsha",
            "Happy time",
            "Oxford",
            "Sulton nafis kids",
            "Mohinurbegim",
            "Excellent club",
            "Wonder kids",
            "Qizalog‘im",
            "Quyoshcha",
            "Kids land",
            "Aqlvoy",
            "Wunderkind",
            "Kasmanaftlar",
        ],
        "allow_custom": True,
    },
    {
        "id": "q13",
        "text": "13. 2026-yilning eng yaxshi shirinliklar do‘koni (Yangiyo‘l shahri va tumani)",
        "options": [
            "Safia",
            "Nigora Tortlari",
            "IQBOL",
            "Patriss",
            "Ganga",
            "Ganda tortlari",
            "Nostalgia Cakes",
            "Tatli Tort",
            "TortBor.uz",
        ],
        "allow_custom": True,
    },
    {
        "id": "q14",
        "text": "14. 2026-yilda Yangiyo‘lning eng mazali oshini pishiradigan oshpaz",
        "options": [
            "Akmal osh",
            "Ilhom osh",
            "Osh markazi (sud yonida)",
            "Abdumannop osh (bozor)",
            "Maxsud osh",
            "Davron osh",
            "Shef Baxtiyor osh",
            "1 qozon osh (GAI yonida)",
            "Masjid ichidagi osh",
        ],
        "allow_custom": True,
    },
    {
        "id": "q15",
        "text": "15. 2026-yilning eng yaxshi xususiy maktabi (Yangiyo‘l shahri va tumani)",
        "options": [
            "BOSS International School",
            "Buxoro maktabi",
            "Victor Hugo International School",
            "Semurg maktabi",
            "Bolajon school",
            "Premier school",
        ],
        "allow_custom": True,
    },
    {
        "id": "q16",
        "text": "16. 2026-yilning eng yaxshi o‘quv markazi (Yangiyo‘l shahri va tumani)",
        "options": [
            "ZAFFA ACADEMY",
            "Diamond Education",
            "Buxoro Ark NTM",
            "Al-Aziz academy NTM",
            "Stanford Academy AnNur",
            "IBN SINO O'QUV MARKAZI",
            "MTS school",
            "Sharq abiturientlar markazi",
            "Life School Education",
            "Original lc",
            "Oxford Math Center",
            "Albion",
            "AS Samiy",
        ],
        "allow_custom": True,
    },
    {
        "id": "q17",
        "text": "17. 2026-yilning eng yaxshi qurilish kompaniyalari",
        "options": [
            "MBG House",
            "Orient Invest Engineer (Assalom Yangiyo‘l)",
            "Effect Stroy",
            "ZHENG FANG INVESTMENT",
            "EcoProBulders",
            "Tinchlik Qurilish",
            "Comfort City Development",
            "Yangiyol Stroy Invest",
        ],
        "allow_custom": True,
    },
    {
        "id": "q18",
        "text": "18. 2026-yilda Yangiyo‘lda aholiga eng ko‘p foydasi tekkan bloger kim?",
        "options": [
            "sindor_blog",
            "Boybola1 (Dostonxoja Umarof)",
            "Yangiyolda_Yangiyol (Asadbek)",
            "yangiyol_pressa (Otabek Jarroh)",
            "Yangiyolliklar rasmiy (Ibrahim Iskandarov)",
            "Aziz Estet",
            "Yangiyol Live (Samandar)",
            "Muhammadali Toshturg‘unov",
        ],
        "allow_custom": True,
    },
    {
        "id": "q19",
        "text": "19. 2026-yilda yangiyo‘lliklar uchun eng kerakli va foydali kanal\nSiz uchun Yangiyo‘ldagi qaysi Instagram yoki Telegram kanali eng foydali, ishonchli va dolzarb axborot manbai hisoblanadi?",
        "options": [
            "YANGIYÖLLIKLAR.uz",
            "Yangiyolliklar rasmiy",
            "Yangiyol Live",
            "Yangiyolda_Yangiyol",
            "Yangiyol_pressa",
        ],
        "allow_custom": True,
    },
    {
        "id": "q20",
        "text": "20. 2020–2026-yillarda Yangiyo‘l tumanida faoliyat yuritgan hokimlardan qaysi birining ish faoliyatini ijobiy baholaysiz?",
        "options": [
            "Ulug‘bek Yalgashev",
            "Odiljon Ataullayev",
            "San’at Jumaniyazov",
            "Fikr bildirishga qiynalaman",
        ],
        "allow_custom": False,
    },
    {
        "id": "q21",
        "text": "21. 2020–2026-yillarda Yangiyo‘l shahrida faoliyat yuritgan hokimlardan qaysi birining ish faoliyatini ijobiy baholaysiz?",
        "options": [
            "Farhod Mirzayev",
            "Dilshod Sultonov",
            "Ravshan Raimov",
            "Fikr bildirishga qiynalaman",
        ],
        "allow_custom": False,
    },
    {
        "id": "q22",
        "text": "22. 2026-yilda qaysi «Inson» ijtimoiy xizmatlar markazi samarali faoliyat yuritdi?",
        "options": [
            "Yangiyo‘l shahar «Inson» ijtimoiy xizmatlar markazi",
            "Yangiyo‘l tuman «Inson» ijtimoiy xizmatlar markazi",
            "Har ikkisi faoliyatidan mamnunman",
            "Har ikkisi faoliyatidan qoniqmadim",
            "Fikr bildirishga qiynalaman",
        ],
        "allow_custom": False,
    },
]

# =====================================================================
# 3. ЛОГИРОВАНИЕ И ХРАНИЛИЩЕ ДАННЫХ (БЕЗ SQL)
# =====================================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

data_lock = asyncio.Lock()


def now_str() -> str:
    return datetime.now(TZ_TASHKENT).strftime("%d.%m.%Y %H:%M:%S")


def default_state() -> Dict[str, Any]:
    return {
        "users": {},  # str(user_id) -> dict
        "responses": [],  # list of completed survey dicts
        "last_backup_msg_id": None,
    }


def load_state() -> Dict[str, Any]:
    if STATE_JSON_PATH.exists():
        try:
            with STATE_JSON_PATH.open("r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "users" in data and "responses" in data:
                    data.setdefault("last_backup_msg_id", None)
                    return data
        except Exception as e:
            logger.error(f"Ошибка чтения {STATE_JSON_PATH}: {e}")
    return default_state()


STATE: Dict[str, Any] = load_state()


def regenerate_users_txt() -> None:
    lines = [
        "ID | Username | Ник | Время входа | Статус опроса",
        "-" * 70,
    ]
    users_sorted = sorted(
        STATE["users"].values(),
        key=lambda u: u.get("joined_at", ""),
    )
    for u in users_sorted:
        uid = u.get("user_id", "")
        uname = f"@{u['username']}" if u.get("username") else "нет"
        nick = u.get("full_name", "Без имени").replace("\n", " ").strip()
        joined = u.get("joined_at", "-")
        status = "Пройден" if u.get("completed") else "Не завершён"
        lines.append(f"{uid} | {uname} | {nick} | {joined} | {status}")

    tmp_txt = USERS_TXT_PATH.with_suffix(".tmp")
    with tmp_txt.open("w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp_txt, USERS_TXT_PATH)


def save_state_to_disk() -> None:
    tmp_json = STATE_JSON_PATH.with_suffix(".tmp")
    with tmp_json.open("w", encoding="utf-8") as f:
        json.dump(STATE, f, ensure_ascii=False, indent=2)
    os.replace(tmp_json, STATE_JSON_PATH)
    regenerate_users_txt()


async def backup_state_to_telegram(bot: Bot) -> None:
    """
    Тихо отправляет и закрепляет актуальный state.json в чате главного админа,
    чтобы при перезапуске бесплатного сервера Render.com ни один голос не потерялся.
    """
    primary_admin = ADMIN_IDS[0]
    try:
        async with data_lock:
            save_state_to_disk()
            prev_msg_id = STATE.get("last_backup_msg_id")

        doc = FSInputFile(STATE_JSON_PATH, filename="state.json")
        sent = await bot.send_document(
            chat_id=primary_admin,
            document=doc,
            caption=f"🔄 Авто-бэкап базы ({now_str()})\nПользователей: {len(STATE['users'])} | Ответов: {len(STATE['responses'])}",
            disable_notification=True,
        )
        try:
            if prev_msg_id:
                await bot.unpin_chat_message(chat_id=primary_admin, message_id=prev_msg_id)
        except Exception:
            pass

        try:
            await bot.pin_chat_message(
                chat_id=primary_admin,
                message_id=sent.message_id,
                disable_notification=True,
            )
            async with data_lock:
                STATE["last_backup_msg_id"] = sent.message_id
                save_state_to_disk()
        except Exception as e:
            logger.warning(f"Не удалось закрепить бэкап: {e}")
    except Exception as e:
        logger.warning(f"Не удалось отправить резервную копию админу {primary_admin}: {e}")


async def restore_from_pinned_backup(bot: Bot) -> None:
    """
    Если локальный state.json отсутствует после рестарта Render,
    автоматически восстанавливает данные из закреплённого файла у главного админа.
    """
    if STATE_JSON_PATH.exists() and len(STATE.get("users", {})) > 0:
        regenerate_users_txt()
        return

    primary_admin = ADMIN_IDS[0]
    try:
        chat = await bot.get_chat(primary_admin)
        pinned = chat.pinned_message
        if pinned and pinned.document and pinned.document.file_name == "state.json":
            file_info = await bot.get_file(pinned.document.file_id)
            await bot.download_file(file_info.file_path, destination=STATE_JSON_PATH)
            restored = load_state()
            async with data_lock:
                STATE.clear()
                STATE.update(restored)
                regenerate_users_txt()
            logger.info(
                f"База успешно восстановлена из бэкапа! Пользователей: {len(STATE['users'])}, ответов: {len(STATE['responses'])}"
            )
        else:
            save_state_to_disk()
    except Exception as e:
        logger.warning(f"Автовосстановление из бэкапа пропущено: {e}")
        save_state_to_disk()


async def register_or_update_user(user: Any, bot: Bot) -> bool:
    """Возвращает True, если пользователь зашёл впервые."""
    uid_str = str(user.id)
    is_new = False
    async with data_lock:
        if uid_str not in STATE["users"]:
            is_new = True
            STATE["users"][uid_str] = {
                "user_id": user.id,
                "username": user.username or "",
                "full_name": user.full_name or "Без имени",
                "joined_at": now_str(),
                "completed": False,
            }
        else:
            STATE["users"][uid_str]["username"] = user.username or ""
            STATE["users"][uid_str]["full_name"] = user.full_name or "Без имени"
        save_state_to_disk()

    if is_new:
        asyncio.create_task(backup_state_to_telegram(bot))
    return is_new


# =====================================================================
# 4. СОСТОЯНИЯ FSM И КЛАВИАТУРЫ
# =====================================================================

class SurveyStates(StatesGroup):
    answering_question = State()
    waiting_for_custom_text = State()


class AdminStates(StatesGroup):
    waiting_for_broadcast = State()
    confirm_broadcast = State()


def get_subscribe_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📢 Obuna bo'lish", url=CHANNEL_URL)],
            [InlineKeyboardButton(text="✅ Obunani tekshirish", callback_data="check_sub")],
        ]
    )


def get_question_keyboard(q_index: int) -> InlineKeyboardMarkup:
    question = QUESTIONS[q_index]
    rows: List[List[InlineKeyboardButton]] = []
    for opt_idx, opt_text in enumerate(question["options"]):
        rows.append(
            [InlineKeyboardButton(text=opt_text, callback_data=f"ans:{q_index}:{opt_idx}")]
        )
    if question.get("allow_custom"):
        rows.append(
            [InlineKeyboardButton(text="✍️ O'zim kiritaman", callback_data=f"custom:{q_index}")]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def is_user_subscribed(bot: Bot, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        return member.status in (
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.CREATOR,
        )
    except TelegramBadRequest as e:
        logger.error(f"Obunani tekshirishda xato {user_id}: {e}")
        return False
    except Exception as e:
        logger.error(f"Obunani tekshirishda nomalum xato: {e}")
        return False


# =====================================================================
# 5. ОБРАБОТЧИКИ ПОЛЬЗОВАТЕЛЕЙ (ПОДПИСКА -> ОПРОС)
# =====================================================================

router = Router()


async def proceed_after_subscription(message: Message, state: FSMContext, user_id: int) -> None:
    uid_str = str(user_id)
    user_record = STATE["users"].get(uid_str, {})

    if user_record.get("completed"):
        await state.clear()
        await message.answer(
            "ℹ️ Siz so'rovnomani avvalroq tugatkansiz. Ishtirokingiz uchun rahmat!"
        )
        return

    await start_survey_flow(message, state)


async def start_survey_flow(message: Message, state: FSMContext) -> None:
    if not QUESTIONS:
        await message.answer("⚠️ Savollar ro'yxati bo'sh.")
        return

    await state.update_data(q_index=0, answers=[])
    await state.set_state(SurveyStates.answering_question)
    await message.answer(WELCOME_TEXT)
    await send_question(message, 0)


async def send_question(message: Message, q_index: int) -> None:
    question = QUESTIONS[q_index]
    await message.answer(
        text=f"<b>{len(QUESTIONS)} dan {q_index + 1} chi savol.</b>\n\n{html.escape(question['text'])}",
        reply_markup=get_question_keyboard(q_index),
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, bot: Bot) -> None:
    await state.clear()
    user = message.from_user
    if not user:
        return

    await register_or_update_user(user, bot)

    subscribed = await is_user_subscribed(bot, user.id)
    if not subscribed:
        await message.answer(
            "👋 Assalomu alaykum! So‘rovnomada ishtirok etish uchun rasmiy Telegram "
            "kanalimizga obuna bo‘lishingiz kerak. Obuna bo‘lganingizdan so‘ng, <b>«✅ "
            "Obunani tekshirish»</b> tugmasini bosing.",
            reply_markup=get_subscribe_keyboard(),
        )
        return

    await proceed_after_subscription(message, state, user.id)


@router.callback_query(F.data == "check_sub")
async def cb_check_subscription(callback: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    user = callback.from_user
    await register_or_update_user(user, bot)

    subscribed = await is_user_subscribed(bot, user.id)
    if not subscribed:
        await callback.answer(
            "❌ Siz hali kanalimizga obuna bo‘lmadingiz! Avval kanalga obuna bo‘ling, so‘ng «✅ Obunani tekshirish» tugmasini bosing.",
            show_alert=True,
        )
        return

    await callback.answer("✅ Obuna tasdiqlandi!")
    try:
        await callback.message.delete()
    except Exception:
        pass

    await proceed_after_subscription(callback.message, state, user.id)


@router.callback_query(SurveyStates.answering_question, F.data.startswith("ans:"))
async def handle_option_choice(callback: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    parts = callback.data.split(":")
    q_index = int(parts[1])
    opt_index = int(parts[2])

    fsm_data = await state.get_data()
    current_q = fsm_data.get("q_index", 0)
    if q_index != current_q:
        await callback.answer("Bu savoldan o'tgansiz.", show_alert=False)
        return

    question = QUESTIONS[q_index]
    chosen_option = question["options"][opt_index]

    await callback.answer()
    try:
        await callback.message.edit_text(
            text=(
                f"<b>Вопрос {q_index + 1} из {len(QUESTIONS)}</b>\n"
                f"{html.escape(question['text'])}\n\n"
                f"✔ Tanlovingiz: <b>{html.escape(chosen_option)}</b>"
            )
        )
    except Exception:
        pass

    answers = fsm_data.get("answers", [])
    answers.append(
        {
            "question_id": question["id"],
            "question_text": question["text"],
            "answer": chosen_option,
            "is_custom": False,
        }
    )

    next_q = q_index + 1
    if next_q < len(QUESTIONS):
        await state.update_data(q_index=next_q, answers=answers)
        await send_question(callback.message, next_q)
    else:
        await finish_survey(callback.message, callback.from_user, answers, state, bot)


@router.callback_query(SurveyStates.answering_question, F.data.startswith("custom:"))
async def handle_custom_button(callback: CallbackQuery, state: FSMContext) -> None:
    q_index = int(callback.data.split(":")[1])
    fsm_data = await state.get_data()
    current_q = fsm_data.get("q_index", 0)

    if q_index != current_q:
        await callback.answer("Bu savol tugallangan.", show_alert=False)
        return

    question = QUESTIONS[q_index]
    await callback.answer()
    try:
        await callback.message.edit_text(
            text=(
                f"<b>Вопрос {q_index + 1} из {len(QUESTIONS)}</b>\n"
                f"{html.escape(question['text'])}\n\n"
                f"✍️ <i>Siz o‘z variantingizni kiritishni tanladingiz. Iltimos, javobingizni quyida yozib yuboring.</i>"
            )
        )
    except Exception:
        pass

    await state.set_state(SurveyStates.waiting_for_custom_text)
    await callback.message.answer(
        "✍️O‘z javob variantingizni oddiy matn ko‘rinishida yozib, yuboring...:"
    )


@router.message(SurveyStates.waiting_for_custom_text, F.text)
async def handle_custom_text_input(message: Message, state: FSMContext, bot: Bot) -> None:
    custom_text = message.text.strip()
    if not custom_text:
        await message.answer("⚠️ Iltimos, bo‘sh bo‘lmagan matnli javob kiriting.:")
        return

    if len(custom_text) > 500:
        await message.answer("⚠️ Javobingiz juda uzun (eng ko‘pi 500 ta belgi). Iltimos, qisqartirib, qayta yuboring...:")
        return

    fsm_data = await state.get_data()
    q_index = fsm_data.get("q_index", 0)
    answers = fsm_data.get("answers", [])
    question = QUESTIONS[q_index]

    answers.append(
        {
            "question_id": question["id"],
            "question_text": question["text"],
            "answer": f"Свой вариант: {custom_text}",
            "is_custom": True,
            "raw_custom": custom_text,
        }
    )

    next_q = q_index + 1
    if next_q < len(QUESTIONS):
        await state.update_data(q_index=next_q, answers=answers)
        await state.set_state(SurveyStates.answering_question)
        await send_question(message, next_q)
    else:
        await finish_survey(message, message.from_user, answers, state, bot)


@router.message(SurveyStates.waiting_for_custom_text)
async def handle_non_text_in_custom_state(message: Message) -> None:
    await message.answer("⚠️ Iltimos, o‘z variantingizni aynan matnli xabar ko‘rinishida yuboring.")


async def finish_survey(
    message: Message,
    user: Any,
    answers: List[Dict[str, Any]],
    state: FSMContext,
    bot: Bot,
) -> None:
    await state.clear()
    uid_str = str(user.id)
    finished_at = now_str()

    async with data_lock:
        user_info = STATE["users"].setdefault(
            uid_str,
            {
                "user