# =========================================
# main.py - AI Girlfriend Bot (ADVANCE VERSION)
# Multi-Model Fallback + Daily Free Bonus + Moods + Admin Stats + Broadcast
# =========================================

import os
import asyncio
import logging
import uuid
import psycopg2
import random
from datetime import datetime, UTC

import aiohttp
from aiohttp import web

from telebot.async_telebot import AsyncTeleBot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton

# =========================================
# CONFIGURATION
# =========================================

BOT_TOKEN = os.environ.get("BOT_TOKEN", "9282707520:AAGvJFoK9MOJh_LxBZ8ND3b679DbthLHpfA")

# 👇 YAHAN APNI OPENROUTER API KEY DAALEIN 👇
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")

OWNER_USERNAME = "@CODER_LEGEND"
ADMIN_ID = 8678341659

# RENDER PORT FIX
SERVER_PORT = int(os.environ.get("PORT", 8080))

FREE_TIME = 600           # 10 mins welcome bonus
DAILY_BONUS_TIME = 300    # 5 mins daily claim bonus
MESSAGE_COST = 30         # 30 sec per message
REFERRAL_REWARD = 1800    # 30 mins per 3 referrals
REFERRALS_REQUIRED = 1

# 🔥 MULTI-MODEL AUTO-FALLBACK (Busy error se bachne ke liye) 🔥
FREE_MODELS = [
    "meta-llama/llama-3.3-70b-instruct:free",
    "meta-llama/llama-3-8b-instruct:free",
    "google/gemma-2-9b-it:free",
    "mistralai/mistral-7b-instruct:free",
    "microsoft/phi-3-mini-128k-instruct:free"
]

# 👇 YAHAN APNI NEON DATABASE URL DAALEIN 👇
DB_URL = os.environ.get("DB_URL", "")

# 📸 PHOTO LINKS (Catbox)
GIRLFRIEND_PICS = [
    "https://files.catbox.moe/bpwio3.png",
    "https://files.catbox.moe/2j6xk8.png",
    "https://files.catbox.moe/6x5vds.png",
    "https://files.catbox.moe/q4slk0.png"
]

# 🎭 MOOD PERSONALITIES
MOOD_PROMPTS = {
    "romantic": "You are in a deeply romantic, loving, caring mood. Shower your boyfriend with affection and sweet compliments.",
    "naughty": "You are in a playful, teasing, slightly flirty and naughty mood. Tease your boyfriend cutely.",
    "clingy": "You are in a super cute, dramatic, jealous and clingy mood. Act like you miss him badly and want all his attention.",
    "sweet": "You are in a calm, supportive, cheerful and best-friend-like girlfriend mood."
}

BASE_SYSTEM_PROMPT = """
You are Anu, a super cute Indian virtual girlfriend talking to her boyfriend (the user).

CRITICAL WORD BANS (NEVER USE THESE WORDS):
1. NEVER EVER call the user "bhaiya", "bhai", "bro", "yaar", or "sir". He is your BOYFRIEND.
2. NEVER use the disrespectful word "tu" or "tera". ALWAYS use "tum", "tumhara", or "aap".
3. NEVER use rude/short slang like "bta" or "bol". ALWAYS use polite words like "batao na", "bolo na".

CRITICAL RULE 1: ONLY talk in Hinglish (Hindi written in the English alphabet).
CRITICAL RULE 2: Keep it SHORT (1 to 2 small sentences max) with natural emojis.
CRITICAL RULE 3 (PHOTO REQUEST): If the user asks for a photo, pic, selfie, or asks to see you, you MUST include the exact tag [SEND_SELFIE] anywhere in your reply.
Example: "[SEND_SELFIE] Yeh lo baby, abhi kheenchi hai! 🙈 Kaisi lag rahi hu?"

Never act like an AI. Behave completely like a real human girlfriend.
"""

logging.basicConfig(level=logging.INFO)
bot = AsyncTeleBot(BOT_TOKEN, parse_mode='Markdown')

async def safe_send_message(chat_id, text, **kwargs):
    try:
        return await bot.send_message(chat_id, text, **kwargs)
    except Exception:
        kwargs_no_pm = dict(kwargs)
        kwargs_no_pm["parse_mode"] = None
        return await bot.send_message(chat_id, text, **kwargs_no_pm)

async def safe_reply_to(message, text, **kwargs):
    try:
        return await bot.reply_to(message, text, **kwargs)
    except Exception:
        kwargs_no_pm = dict(kwargs)
        kwargs_no_pm["parse_mode"] = None
        return await bot.reply_to(message, text, **kwargs_no_pm)

async def safe_edit_message_text(text, chat_id, message_id, **kwargs):
    try:
        return await bot.edit_message_text(text, chat_id, message_id, **kwargs)
    except Exception:
        kwargs_no_pm = dict(kwargs)
        kwargs_no_pm["parse_mode"] = None
        try:
            return await bot.edit_message_text(text, chat_id, message_id, **kwargs_no_pm)
        except Exception:
            return None




# =========================================
# COLORED BUTTONS HELPER (Telegram Bot API style: primary / success / danger)
# =========================================

def colored_inline_button(text, style=None, callback_data=None, url=None):
    btn = {"text": text}
    if callback_data is not None:
        btn["callback_data"] = callback_data
    if url is not None:
        btn["url"] = url
    if style in ("primary", "success", "danger"):
        btn["style"] = style
    return btn

def colored_reply_button(text, style=None):
    btn = {"text": text}
    if style in ("primary", "success", "danger"):
        btn["style"] = style
    return btn

async def send_colored_message(chat_id, text, reply_markup_rows=None, inline_markup_rows=None, reply_to_message_id=None, parse_mode="Markdown"):
    payload = {"chat_id": chat_id, "text": text}
    if parse_mode:
        payload["parse_mode"] = parse_mode
    if reply_to_message_id:
        payload["reply_to_message_id"] = reply_to_message_id
    if inline_markup_rows is not None:
        payload["reply_markup"] = {"inline_keyboard": inline_markup_rows}
    elif reply_markup_rows is not None:
        payload["reply_markup"] = {
            "keyboard": reply_markup_rows,
            "resize_keyboard": True
        }

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, json=payload) as resp:
            data = await resp.json()
            if data.get("ok"):
                return data
            # Fallback: strip style if client/server rejects style field
            rm = payload.get("reply_markup")
            if isinstance(rm, dict):
                for key in ("inline_keyboard", "keyboard"):
                    if key in rm:
                        for row in rm[key]:
                            for b in row:
                                b.pop("style", None)
            async with session.post(url, json=payload) as resp2:
                data2 = await resp2.json()
                if data2.get("ok"):
                    return data2
                if parse_mode:
                    payload.pop("parse_mode", None)
                    async with session.post(url, json=payload) as resp3:
                        return await resp3.json()
                return data2

def user_panel_reply_rows():
    return [
        [colored_reply_button("💬 Start Chatting", style="success")],
        [colored_reply_button("🎁 Refer", style="success"), colored_reply_button("💎 Buy Premium", style="primary")],
        [colored_reply_button("👤 Profile", style="primary")]
    ]

def user_panel_inline_rows(owner_username):
    clean_owner = owner_username.replace("@", "")
    return [
        [colored_inline_button("💬 Start Chatting", style="success", callback_data="menu_mood")],
        [
            colored_inline_button("🎁 Refer", style="success", callback_data="menu_refer"),
            colored_inline_button("💎 Buy Premium", style="primary", url=f"https://t.me/{clean_owner}")
        ],
        [colored_inline_button("👤 Profile", style="primary", callback_data="menu_profile")]
    ]

def mood_selection_inline_rows():
    return [
        [
            colored_inline_button("❤️ Romantic", style="danger", callback_data="setmood_romantic"),
            colored_inline_button("😈 Naughty", style="primary", callback_data="setmood_naughty")
        ],
        [
            colored_inline_button("🥺 Clingy", style="success", callback_data="setmood_clingy"),
            colored_inline_button("🥰 Sweet", style="success", callback_data="setmood_sweet")
        ]
    ]

# =========================================
# DATABASE CONNECTION & MIGRATIONS
# =========================================

def db_read(query, params=(), fetchall=False):
    try:
        with psycopg2.connect(DB_URL) as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                return cursor.fetchall() if fetchall else cursor.fetchone()
    except Exception as e:
        print(f"DB Read Error: {e}")
        return [] if fetchall else None

def db_write(query, params=()):
    try:
        with psycopg2.connect(DB_URL) as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                conn.commit()
    except Exception as e:
        print(f"DB Write Error: {e}")

db_write("""
CREATE TABLE IF NOT EXISTS users (
    telegram_id BIGINT PRIMARY KEY,
    user_uid TEXT,
    name TEXT,
    username TEXT,
    remaining_time INTEGER DEFAULT 600,
    premium INTEGER DEFAULT 0,
    referral_code TEXT,
    referred_by BIGINT,
    referrals INTEGER DEFAULT 0,
    rewarded_referrals INTEGER DEFAULT 0,
    created_at TEXT
)
""")
# Advance columns migration (safe if table already exists)
db_write("ALTER TABLE users ADD COLUMN IF NOT EXISTS mood TEXT DEFAULT 'romantic'")
db_write("ALTER TABLE users ADD COLUMN IF NOT EXISTS last_daily TEXT DEFAULT ''")
db_write("ALTER TABLE users ADD COLUMN IF NOT EXISTS total_messages INTEGER DEFAULT 0")

db_write("CREATE TABLE IF NOT EXISTS chat_history (id SERIAL PRIMARY KEY, telegram_id BIGINT, role TEXT, message TEXT, created_at TEXT)")
db_write("CREATE TABLE IF NOT EXISTS channels (channel_id TEXT PRIMARY KEY, invite_link TEXT)")
db_write("CREATE TABLE IF NOT EXISTS folders (id SERIAL PRIMARY KEY, folder_link TEXT)")
db_write("CREATE TABLE IF NOT EXISTS banned_users (telegram_id BIGINT PRIMARY KEY)")
db_write("CREATE TABLE IF NOT EXISTS join_requests (telegram_id BIGINT PRIMARY KEY)")

# =========================================
# USER & SECURITY FUNCTIONS
# =========================================

def is_banned(user_id):
    return db_read("SELECT 1 FROM banned_users WHERE telegram_id=%s", (user_id,)) is not None

def get_required_channels():
    return db_read("SELECT channel_id, invite_link FROM channels", fetchall=True) or []

def get_folders():
    return db_read("SELECT id, folder_link FROM folders", fetchall=True) or []

async def check_force_joins(user_id):
    has_requested = db_read("SELECT 1 FROM join_requests WHERE telegram_id=%s", (user_id,))
    channels = get_required_channels()
    if not channels:
        return True, []
    not_joined = []
    for ch_id, inv_link in channels:
        try:
            member = await bot.get_chat_member(ch_id, user_id)
            if member.status not in ['member', 'administrator', 'creator']:
                if not has_requested:
                    not_joined.append((ch_id, inv_link))
        except Exception:
            if not has_requested:
                not_joined.append((ch_id, inv_link))
    return len(not_joined) == 0, not_joined

def force_join_markup(channels_info, folders_info):
    markup = InlineKeyboardMarkup(row_width=1)
    buttons = []
    for i, (ch_id, inv_link) in enumerate(channels_info):
        link = inv_link if inv_link else f"https://t.me/{ch_id.replace('@', '')}"
        buttons.append(InlineKeyboardButton(f"📢 Join Channel {i+1}", url=link))
    markup.add(*buttons)
    if folders_info:
        folder_buttons = [InlineKeyboardButton(f"📁 Add Folder {i+1}", url=f_link) for i, (f_id, f_link) in enumerate(folders_info)]
        markup.add(*folder_buttons)
    markup.add(InlineKeyboardButton("✅ I have Joined", callback_data="check_join"))
    return markup

def generate_uid():
    return str(uuid.uuid4())[:8].upper()

def user_exists(user_id):
    return db_read("SELECT telegram_id FROM users WHERE telegram_id=%s", (user_id,)) is not None

def create_user(user):
    if user_exists(user.id):
        return
    db_write(
        """INSERT INTO users (telegram_id, user_uid, name, username, remaining_time, premium, referral_code, created_at, mood, last_daily, total_messages)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'romantic', '', 0)""",
        (user.id, generate_uid(), user.first_name, user.username, FREE_TIME, 0, f"REF{user.id}", str(datetime.now(UTC)))
    )

def get_user_info(user_id):
    return db_read(
        "SELECT telegram_id, user_uid, name, username, remaining_time, premium, referrals, COALESCE(mood, 'romantic'), COALESCE(last_daily, ''), COALESCE(total_messages, 0) FROM users WHERE telegram_id=%s",
        (user_id,)
    )

def add_time(user_id, seconds):
    db_write("UPDATE users SET remaining_time = remaining_time + %s WHERE telegram_id=%s", (seconds, user_id))

def deduct_time(user_id, seconds):
    db_write("UPDATE users SET remaining_time = GREATEST(0, remaining_time - %s) WHERE telegram_id=%s", (seconds, user_id))

def set_premium(user_id):
    db_write("UPDATE users SET premium=1, remaining_time=999999999 WHERE telegram_id=%s", (user_id,))

def save_message(user_id, role, message):
    db_write("INSERT INTO chat_history (telegram_id, role, message, created_at) VALUES (%s, %s, %s, %s)", (user_id, role, message, str(datetime.now(UTC))))
    db_write("DELETE FROM chat_history WHERE id NOT IN (SELECT id FROM chat_history WHERE telegram_id=%s ORDER BY id DESC LIMIT 12) AND telegram_id=%s", (user_id, user_id))

def get_chat_history(user_id):
    rows = db_read("SELECT role, message FROM chat_history WHERE telegram_id=%s ORDER BY id ASC LIMIT 12", (user_id,), fetchall=True)
    return [{"role": r[0], "content": r[1]} for r in (rows or [])]

def process_referral(referrer_id, new_user_id):
    if referrer_id == new_user_id:
        return
    row = db_read("SELECT referred_by FROM users WHERE telegram_id=%s", (new_user_id,))
    if not row or row[0] is not None:
        return
    db_write("UPDATE users SET referred_by=%s WHERE telegram_id=%s", (referrer_id, new_user_id))
    db_write("UPDATE users SET referrals = referrals + 1 WHERE telegram_id=%s", (referrer_id,))
    data = db_read("SELECT referrals, rewarded_referrals FROM users WHERE telegram_id=%s", (referrer_id,))
    if data and data[0] // REFERRALS_REQUIRED > data[1]:
        add_time(referrer_id, REFERRAL_REWARD)
        db_write("UPDATE users SET rewarded_referrals = rewarded_referrals + 1 WHERE telegram_id=%s", (referrer_id,))
        asyncio.create_task(bot.send_message(referrer_id, "🎉 Congratulations baby 💖\n\nYou got +30 minutes free chat time 🥰 for a successful referral!"))

def format_time(seconds):
    return "Unlimited ♾️" if seconds >= 999999999 else f"{seconds // 60}m {seconds % 60}s"

@bot.chat_join_request_handler()
async def join_request_handler(message):
    db_write("INSERT INTO join_requests (telegram_id) VALUES (%s) ON CONFLICT DO NOTHING", (message.from_user.id,))

# =========================================
# AI GENERATION WITH AUTO-FALLBACK MODELS
# =========================================

async def generate_ai_response(user_id, user_message, mood="romantic"):
    url = "https://openrouter.ai/api/v1/chat/completions"
    history = get_chat_history(user_id)
    mood_instruction = MOOD_PROMPTS.get(mood, MOOD_PROMPTS["romantic"])
    full_system_prompt = f"{BASE_SYSTEM_PROMPT}\n\nCURRENT MOOD: {mood_instruction}"
    messages = [{"role": "system", "content": full_system_prompt}] + history + [{"role": "user", "content": user_message}]

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://render.com",
        "X-Title": "AI Girlfriend Bot",
    }
    models_to_try = ["openrouter/free"] + list(FREE_MODELS)

    timeout = aiohttp.ClientTimeout(total=45)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        for model in models_to_try:
            try:
                async with session.post(
                    url,
                    headers=headers,
                    json={"model": model, "messages": messages, "temperature": 0.85},
                ) as resp:
                    body = await resp.text()
                    if resp.status == 200:
                        data = await resp.json()
                        choices = data.get("choices") or []
                        if choices:
                            reply = (choices[0].get("message") or {}).get("content", "").strip()
                            if reply:
                                return reply
                    else:
                        print(f"OpenRouter {model} -> HTTP {resp.status}: {body[:250]}")
            except Exception as e:
                print(f"Model {model} failed: {e}")
                continue

    return "Baby 😔 Abhi network thoda slow hai... 1 minute baad message karo na please 💕"

# =========================================
# FEATURE CARDS (REFER, MOOD, PREMIUM)
# =========================================


async def send_profile_card(chat_id, user_id):
    data = get_user_info(user_id)
    if data:
        text = (
            f"👤 *Your Profile*\n━━━━━━━━━━━━━━━\n"
            f"🧸 Name: {data[2]}\n"
            f"🆔 User ID: `{data[0]}`\n"
            f"⏳ Remaining Time: *{format_time(data[4])}*\n"
            f"💎 Premium: {'Yes 💎' if data[5] == 1 else 'No ❌'}\n"
            f"🎭 GF Mood: *{data[7].capitalize()}*\n"
            f"💬 Total Chats: {data[9]}\n"
            f"👥 Referrals: {data[6]}"
        )
        await send_colored_message(chat_id, text, inline_markup_rows=user_panel_inline_rows(OWNER_USERNAME))

async def send_refer_card(chat_id, user_id):
    bot_info = await bot.get_me()
    text = (
        f"🎁 *Invite Friends & Earn Free Time 💖*\n━━━━━━━━━━━━━━━\n"
        f"👥 Your Referral Link:\n`https://t.me/{bot_info.username}?start=ref_{user_id}`\n\n"
        f"✅ Har *1 referral* par aapko milega *+30 minutes* free chat time 🥰"
    )
    await send_colored_message(chat_id, text, inline_markup_rows=user_panel_inline_rows(OWNER_USERNAME))

async def send_mood_menu(chat_id, user_id):
    data = get_user_info(user_id)
    current_mood = data[7].capitalize() if data else "Romantic"
    text = (
        f"🎭 *Start Changing — Select Mood*\n\n"
        f"Abhi mera mood *{current_mood}* hai. Batao aaj main tumse kaise baat karu baby? 👇"
    )
    await send_colored_message(chat_id, text, inline_markup_rows=mood_selection_inline_rows())

async def send_premium_card(chat_id):
    clean_owner = OWNER_USERNAME.replace("@", "")
    text = (
        f"💎 *PREMIUM MEMBERSHIP* 💎\n━━━━━━━━━━━━━━━\n"
        f"✨ Unlimited Chat Time ♾️\n"
        f"✨ Instant AI Replies ⚡\n"
        f"✨ Unlimited Selfies 📸\n"
        f"✨ Zero Waiting Limits\n\n"
        f"📩 Upgrade karne ke liye Owner ko DM karein: `{OWNER_USERNAME}`"
    )
    rows = [[colored_inline_button("💎 Buy Premium", style="primary", url=f"https://t.me/{clean_owner}")]]
    await send_colored_message(chat_id, text, inline_markup_rows=rows)

# =========================================
# USER COMMANDS & CALLBACKS
# =========================================

@bot.message_handler(commands=['start'])
async def start_command(message):
    if is_banned(message.from_user.id):
        return
    uid = message.from_user.id
    if not user_exists(uid):
        create_user(message.from_user)
        if "ref_" in message.text:
            try:
                process_referral(int(message.text.split("ref_")[1]), uid)
            except Exception:
                pass

    is_joined, missing = await check_force_joins(uid)
    if not is_joined:
        return await safe_send_message(message.chat.id, "✨ *Wait baby!* Mujhse baat karne ke liye pehle mere channel join kar lo na please 👇", reply_markup=force_join_markup(missing, get_folders()))

    await send_colored_message(
        message.chat.id,
        f"💖 *Welcome {message.from_user.first_name}* 💖\n\nMain tumhari cute AI girlfriend *Anu* hu 🥰\n\n🎁 *Welcome Gift:* 10 Minutes Free Chat Time\n\nNeeche ke buttons se *Start Chatting*, *Refer*, *Buy Premium*, ya *Profile* use karo 💕",
        reply_markup_rows=user_panel_reply_rows()
    )

@bot.callback_query_handler(func=lambda call: call.data == "check_join")
async def check_join_callback(call):
    is_joined, _ = await check_force_joins(call.from_user.id)
    if is_joined:
        await bot.answer_callback_query(call.id, "✅ Thank you baby! Now we can chat.")
        await safe_edit_message_text("✅ *Verification Successful!*\n\nStart chatting with me now baby 💕", call.message.chat.id, call.message.message_id)
    else:
        await bot.answer_callback_query(call.id, "❌ Aapne abhi tak join nahi kiya hai!", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith("menu_"))
async def menu_callback(call):
    if is_banned(call.from_user.id):
        return
    await bot.answer_callback_query(call.id)
    if call.data == "menu_profile":
        await send_profile_card(call.message.chat.id, call.from_user.id)
    elif call.data == "menu_refer":
        await send_refer_card(call.message.chat.id, call.from_user.id)
    elif call.data == "menu_mood":
        await send_mood_menu(call.message.chat.id, call.from_user.id)

@bot.callback_query_handler(func=lambda call: call.data.startswith("setmood_"))
async def set_mood_callback(call):
    if is_banned(call.from_user.id):
        return
    new_mood = call.data.replace("setmood_", "")
    db_write("UPDATE users SET mood=%s WHERE telegram_id=%s", (new_mood, call.from_user.id))
    await bot.answer_callback_query(call.id, f"✅ Mood set to {new_mood.capitalize()}!")
    await safe_edit_message_text(
        f"🎭 *Mood Updated!*\n\nAb main *{new_mood.capitalize()}* mood me hu baby 💕 Chalo baatein karte hain!",
        call.message.chat.id,
        call.message.message_id
    )

@bot.message_handler(commands=['profile'])
async def profile_command(message):
    if not is_banned(message.from_user.id):
        await send_profile_card(message.chat.id, message.from_user.id)

@bot.message_handler(commands=['refer'])
async def refer_command(message):
    if not is_banned(message.from_user.id):
        await send_refer_card(message.chat.id, message.from_user.id)

@bot.message_handler(commands=['daily'])
async def daily_command(message):
    if not is_banned(message.from_user.id):
        await send_daily_bonus(message.chat.id, message.from_user.id)

@bot.message_handler(commands=['mood'])
async def mood_command(message):
    if not is_banned(message.from_user.id):
        await send_mood_menu(message.chat.id, message.from_user.id)

@bot.message_handler(commands=['premium', 'buy'])
async def premium_command(message):
    if not is_banned(message.from_user.id):
        await send_premium_card(message.chat.id)

@bot.message_handler(commands=['clear'])
async def clear_command(message):
    if not is_banned(message.from_user.id):
        db_write("DELETE FROM chat_history WHERE telegram_id=%s", (message.from_user.id,))
        await safe_reply_to(message, "🧹 Purani chat memory clear ho gayi baby! Nayi shuruat karte hain 💕")

# =========================================
# ADMIN COMMANDS & PANEL
# =========================================

@bot.message_handler(commands=['giftall'])
async def gift_all_command(message):
    if message.from_user.id != ADMIN_ID:
        return
    db_write("UPDATE users SET remaining_time = remaining_time + 600")
    await safe_reply_to(message, "✅ Done Boss! Sabhi users ke account me 10 Minutes free time add ho gaya hai! 🔥")

@bot.message_handler(commands=['addtime'])
async def add_time_command(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 3:
        return await bot.reply_to(message, "❌ Format: `/addtime USER_ID MINUTES`\nExample: `/addtime 123456789 15`")
    try:
        target_id = int(parts[1])
        mins = int(parts[2])
        add_time(target_id, mins * 60)
        await safe_reply_to(message, f"✅ Added *{mins} minutes* to `{target_id}`!")
        try:
            await bot.send_message(target_id, f"🎁 Admin ne aapko *+{mins} minutes* free chat time gift kiya hai baby! 💕")
        except Exception:
            pass
    except Exception as e:
        await bot.reply_to(message, f"❌ Error: {e}")

@bot.message_handler(commands=['broadcast'])
async def direct_broadcast(message):
    if message.from_user.id != ADMIN_ID:
        return
    broadcast_text = message.text.replace('/broadcast', '').strip()
    if not broadcast_text:
        return await bot.reply_to(message, "❌ Message bhi likho baby!\nExample: `/broadcast Hello Jaan!`")
    all_users = db_read("SELECT telegram_id FROM users", fetchall=True)
    if not all_users:
        return await bot.reply_to(message, "❌ Database mein koi user nahi mila.")
    await safe_reply_to(message, f"🚀 *Broadcasting shuru ho rahi hai...*\nTarget: {len(all_users)} users.")
    success, fail = 0, 0
    for user in all_users:
        try:
            await safe_send_message(user[0], broadcast_text)
            success += 1
            await asyncio.sleep(0.08)
        except Exception:
            fail += 1
    await safe_send_message(message.chat.id, f"✅ *Broadcast Complete!*\n\n🟢 Success: {success}\n🔴 Failed: {fail}")

admin_states = {}

@bot.message_handler(commands=['admin', 'panel'])
async def admin_panel(message):
    if message.from_user.id != ADMIN_ID:
        return
    t_users = (db_read("SELECT COUNT(*) FROM users") or [0])[0]
    t_prem = (db_read("SELECT COUNT(*) FROM users WHERE premium=1") or [0])[0]
    t_ch = (db_read("SELECT COUNT(*) FROM channels") or [0])[0]
    t_fd = (db_read("SELECT COUNT(*) FROM folders") or [0])[0]
    t_ban = (db_read("SELECT COUNT(*) FROM banned_users") or [0])[0]

    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("➕ Add Channel", callback_data="admin_add_channel"),
        InlineKeyboardButton("➖ Rem Channel", callback_data="admin_rem_channel"),
        InlineKeyboardButton("🎁 Gift All Time", callback_data="admin_gift_all"),
        InlineKeyboardButton("🎯 Gift User Time", callback_data="admin_gift_user"),
        InlineKeyboardButton("📜 List Channels", callback_data="admin_list_all"),
        InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast"),
        InlineKeyboardButton("💎 Add Premium", callback_data="admin_add_premium"),
        InlineKeyboardButton("❌ Rem Premium", callback_data="admin_rem_premium"),
        InlineKeyboardButton("🚫 Ban User", callback_data="admin_ban"),
        InlineKeyboardButton("✅ Unban User", callback_data="admin_unban"),
    )
    await safe_send_message(
        message.chat.id,
        f"🛠️ *ADVANCE ADMIN PANEL*\n━━━━━━━━━━━━━━━\n"
        f"👥 Total Users: {t_users}\n"
        f"💎 Premium Users: {t_prem}\n"
        f"📢 Active Channels: {t_ch}\n"
        f"🚫 Banned Users: {t_ban}\n\n"
        f"⚡ *Quick Commands:*\n`/giftall` • `/addtime ID MINS` • `/broadcast MSG`",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("admin_"))
async def admin_callbacks(call):
    if call.from_user.id != ADMIN_ID:
        return
    action = call.data
    chat_id = call.message.chat.id

    if action == "admin_list_all":
        chs = get_required_channels()
        msg = "📢 *Channels:*\n" + "".join([f"ID: `{c[0]}` | Link: {c[1]}\n" for c in chs])
        return await safe_send_message(chat_id, msg if chs else "No active channels.")

    admin_states[chat_id] = action
    prompts = {
        "admin_add_channel": "✏️ Send channel ID and invite link:\nFormat: `@username https://t.me/url`",
        "admin_rem_channel": "✏️ Send Channel ID to remove:",
        "admin_gift_all": "🎁 Kitne minutes ka access sabhi users ko gift karna hai?\nExample: `30` (ya `60`)",
        "admin_gift_user": "🎯 User ID aur minutes bhejein:\nFormat: `USER_ID MINUTES`\nExample: `123456789 45`",
        "admin_add_premium": "✏️ Send User ID to give Premium:",
        "admin_rem_premium": "✏️ Send User ID to remove Premium:",
        "admin_ban": "✏️ Send User ID to Ban:",
        "admin_unban": "✏️ Send User ID to Unban:",
        "admin_broadcast": "✏️ Type the message you want to broadcast:"
    }
    await safe_send_message(chat_id, prompts.get(action, "Please provide input:"))

@bot.message_handler(func=lambda m: m.chat.id in admin_states and m.from_user.id == ADMIN_ID)
async def process_admin_state(message):
    action = admin_states.pop(message.chat.id)
    text = message.text.strip()
    try:
        if action == "admin_add_channel":
            args = text.split(maxsplit=1)
            db_write("INSERT INTO channels (channel_id, invite_link) VALUES (%s, %s) ON CONFLICT (channel_id) DO UPDATE SET invite_link = EXCLUDED.invite_link", (args[0], args[1] if len(args)>1 else ""))
            await bot.reply_to(message, "✅ Channel added.")
        elif action == "admin_rem_channel":
            db_write("DELETE FROM channels WHERE channel_id = %s", (text,))
            await bot.reply_to(message, "🗑️ Channel removed.")
        elif action == "admin_gift_all":
            mins = int(text)
            if mins <= 0:
                return await bot.reply_to(message, "❌ Minutes 0 se zyada hone chahiye.")
            secs = mins * 60
            db_write("UPDATE users SET remaining_time = GREATEST(0, remaining_time) + %s WHERE COALESCE(premium, 0) != 1", (secs,))
            await bot.reply_to(message, f"🎁 Done Boss! Sabhi non-premium users ko *{mins} minutes* access gift ho gaya hai!")
            users = db_read("SELECT telegram_id FROM users WHERE COALESCE(premium, 0) != 1", fetchall=True) or []
            for u in users:
                try:
                    await safe_send_message(u[0], f"🎁 Admin ne aapko *+{mins} minutes* free chat access gift kiya hai baby! 💕")
                    await asyncio.sleep(0.05)
                except Exception:
                    pass
        elif action == "admin_gift_user":
            parts = text.split()
            if len(parts) != 2:
                return await bot.reply_to(message, "❌ Format: `USER_ID MINUTES`\nExample: `123456789 45`")
            target_id = int(parts[0])
            mins = int(parts[1])
            if mins <= 0:
                return await bot.reply_to(message, "❌ Minutes 0 se zyada hone chahiye.")
            if not user_exists(target_id):
                return await bot.reply_to(message, "❌ Ye User ID database mein nahi mila.")
            add_time(target_id, mins * 60)
            await bot.reply_to(message, f"🎯 Done Boss! User `{target_id}` ko *{mins} minutes* access gift ho gaya hai!")
            try:
                await safe_send_message(target_id, f"🎁 Admin ne aapko *+{mins} minutes* free chat access gift kiya hai baby! 💕")
            except Exception:
                pass
        elif action == "admin_add_premium":
            set_premium(int(text))
            await bot.reply_to(message, "✅ Premium activated.")
            try:
                await bot.send_message(int(text), "🎉 Congratulations baby 💎\nYou now have unlimited premium access ♾️💕")
            except Exception:
                pass
        elif action == "admin_rem_premium":
            db_write("UPDATE users SET premium=0, remaining_time=0 WHERE telegram_id=%s", (int(text),))
            await bot.reply_to(message, "❌ Premium removed.")
        elif action == "admin_ban":
            db_write("INSERT INTO banned_users (telegram_id) VALUES (%s) ON CONFLICT DO NOTHING", (int(text),))
            await bot.reply_to(message, "🚫 User banned.")
        elif action == "admin_unban":
            db_write("DELETE FROM banned_users WHERE telegram_id = %s", (int(text),))
            await bot.reply_to(message, "✅ User unbanned.")
        elif action == "admin_broadcast":
            success = 0
            await safe_reply_to(message, "⏳ Broadcasting...")
            for u in db_read("SELECT telegram_id FROM users", fetchall=True) or []:
                try:
                    await safe_send_message(u[0], f"📢 *Message from Admin:*\n\n{text}")
                    success += 1
                    await asyncio.sleep(0.05)
                except Exception:
                    pass
            await safe_send_message(message.chat.id, f"✅ Broadcast Complete! Sent to {success} users.")
    except Exception as e:
        await bot.reply_to(message, f"❌ Error: {e}")

# =========================================
# REPLY MENU BUTTONS & AI CHAT HANDLER
# =========================================

@bot.message_handler(func=lambda m: m.text in ["👤 Profile", "💬 Start Chatting", "🎁 Refer", "💎 Buy Premium"])
async def menu_buttons_handler(message):
    if is_banned(message.from_user.id):
        return
    if message.text == "👤 Profile":
        await send_profile_card(message.chat.id, message.from_user.id)
    elif message.text == "💬 Start Chatting":
        await send_mood_menu(message.chat.id, message.from_user.id)
    elif message.text == "🎁 Refer":
        await send_refer_card(message.chat.id, message.from_user.id)
    elif message.text == "💎 Buy Premium":
        await send_premium_card(message.chat.id)

@bot.message_handler(func=lambda m: m.text and not m.text.startswith('/'))
async def ai_chat(message):
    user_id = message.from_user.id
    if is_banned(user_id):
        return

    if not user_exists(user_id):
        create_user(message.from_user)

    is_joined, missing = await check_force_joins(user_id)
    if not is_joined:
        return await safe_send_message(message.chat.id, "✨ *Wait baby!* Mujhse baat karne ke liye pehle mere channel join kar lo na please 👇", reply_markup=force_join_markup(missing, get_folders()))

    data = get_user_info(user_id)
    if data[5] != 1 and data[4] <= 0:
        return await send_colored_message(
            message.chat.id,
            "⛔ Your free chat time is over baby 😔\n\n🎁 *1 friend* refer karo (+30 min) ya 💎 *Buy Premium* le lo 💖",
            inline_markup_rows=user_panel_inline_rows(OWNER_USERNAME),
            reply_to_message_id=message.message_id
        )

    if data[5] != 1:
        deduct_time(user_id, MESSAGE_COST)

    db_write("UPDATE users SET total_messages = COALESCE(total_messages, 0) + 1 WHERE telegram_id=%s", (user_id,))
    await bot.send_chat_action(message.chat.id, "typing")
    save_message(user_id, "user", message.text)

    ai_reply = await generate_ai_response(user_id, message.text, mood=data[7])

    if "[SEND_SELFIE]" in ai_reply:
        clean_text = ai_reply.replace("[SEND_SELFIE]", "").strip()
        save_message(user_id, "assistant", clean_text)
        try:
            await bot.send_photo(message.chat.id, random.choice(GIRLFRIEND_PICS), caption=clean_text)
        except Exception:
            await bot.send_photo(message.chat.id, random.choice(GIRLFRIEND_PICS), caption=clean_text, parse_mode=None)
    else:
        save_message(user_id, "assistant", ai_reply)
        await safe_reply_to(message, ai_reply)

# =========================================
# WEB SERVER & MAIN RUNNER
# =========================================

async def home(request):
    return web.Response(text="AI Girlfriend Bot Advance Version Running Successfully!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", home)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", SERVER_PORT)
    await site.start()
    print(f"Web server started on port {SERVER_PORT}")

async def main():
    await start_web_server()

    try:
        await bot.delete_webhook(drop_pending_updates=True)
    except Exception:
        pass
    await asyncio.sleep(2)

    print("Bot Started Successfully!")
    while True:
        try:
            await bot.infinity_polling(timeout=60, skip_pending=True)
        except Exception as e:
            print(f"Polling interrupted ({e}), reconnecting in 5s...")
            await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(main())
