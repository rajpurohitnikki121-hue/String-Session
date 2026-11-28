import re
from data import Data
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, Message
from pyrogram.errors import (
    AuthKeyUnregistered,
    SessionPasswordNeeded,
    UserDeactivated,
    UserDeactivatedBan,
)
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import AuthKeyUnregisteredError, SessionPasswordNeededError
from env import API_ID, API_HASH


def filter(cmd: str):
    return filters.private & filters.incoming & filters.command(cmd)


def extract_otp(text: str):
    if not text:
        return None
    match = re.search(r"\b(\d{5})\b", text)
    return match.group(1) if match else None


async def check_pyrogram_session(session_str: str):
    temp = Client(
        name="temp_pyro_myid",
        api_id=API_ID,
        api_hash=API_HASH,
        session_string=session_str,
        in_memory=True,
        no_updates=True,
    )
    try:
        await temp.start()
        me = await temp.get_me()

        otp_code = "Not found"
        latest_msg_preview = ""
        async for msg in temp.get_chat_history(777000, limit=5):
            if msg.text:
                code = extract_otp(msg.text)
                if code:
                    otp_code = code
                    latest_msg_preview = msg.text.replace("\n", " ")[:80]
                    break

        two_fa_status = "Enabled (Password hidden by Telegram)"
        try:
            hint = await temp.get_password_hint()
            two_fa_status = f"Enabled (Hint: `{hint}`)" if hint else "Disabled or No Hint Set"
        except Exception:
            two_fa_status = "Unknown"

        return {
            "type": "Pyrogram",
            "id": me.id,
            "name": f"{me.first_name or ''} {me.last_name or ''}".strip(),
            "username": f"@{me.username}" if me.username else "None",
            "phone": f"+{me.phone_number}" if me.phone_number else "Hidden",
            "otp": otp_code,
            "preview": latest_msg_preview,
            "two_fa": two_fa_status,
        }
    finally:
        if temp.is_connected:
            await temp.stop()


async def check_telethon_session(session_str: str):
    temp = TelegramClient(StringSession(session_str), API_ID, API_HASH)
    try:
        await temp.connect()
        if not await temp.is_user_authorized():
            raise AuthKeyUnregisteredError(request=None)

        me = await temp.get_me()
        otp_code = "Not found"
        latest_msg_preview = ""

        async for msg in temp.iter_messages(777000, limit=5):
            if msg.text:
                code = extract_otp(msg.text)
                if code:
                    otp_code = code
                    latest_msg_preview = msg.text.replace("\n", " ")[:80]
                    break

        return {
            "type": "Telethon",
            "id": me.id,
            "name": f"{me.first_name or ''} {me.last_name or ''}".strip(),
            "username": f"@{me.username}" if me.username else "None",
            "phone": f"+{me.phone}" if me.phone else "Hidden",
            "otp": otp_code,
            "preview": latest_msg_preview,
            "two_fa": "Check via Telegram Settings (Telegram never exposes raw 2FA password)",
        }
    finally:
        await temp.disconnect()


# Start Message
@Client.on_message(filter("start"))
async def start(bot: Client, msg: Message):
    user = await bot.get_me()
    mention = user.mention
    await bot.send_message(
        msg.chat.id,
        Data.START.format(msg.from_user.mention, mention),
        reply_markup=InlineKeyboardMarkup(Data.buttons),
    )


# Help Message
@Client.on_message(filter("help"))
async def _help(bot: Client, msg: Message):
    await bot.send_message(
        msg.chat.id,
        Data.HELP,
        reply_markup=InlineKeyboardMarkup(Data.home_buttons),
    )


# About Message
@Client.on_message(filter("about"))
async def about(bot: Client, msg: Message):
    await bot.send_message(
        msg.chat.id,
        Data.ABOUT,
        disable_web_page_preview=True,
        reply_markup=InlineKeyboardMarkup(Data.home_buttons),
    )


# Live Session & OTP Check Command
@Client.on_message(filter("myid"))
async def myid(bot: Client, msg: Message):
    if len(msg.command) < 2:
        return await msg.reply_text(
            "**Usage:** `/myid <string_session>`\n\n"
            "Send your Pyrogram or Telethon string session to check account details, latest OTP, and 2FA status."
        )

    session_str = msg.text.split(None, 1)[1].strip()
    status = await msg.reply_text("`Checking session and fetching live OTP...`")

    try:
        await msg.delete()
    except Exception:
        pass

    data = None
    try:
        try:
            data = await check_pyrogram_session(session_str)
        except Exception:
            data = await check_telethon_session(session_str)

        reply_text = (
            f"**Live Account Details ({data['type']})**\n\n"
            f"**User ID:** `{data['id']}`\n"
            f"**Name:** {data['name']}\n"
            f"**Username:** {data['username']}\n"
            f"**Phone:** `{data['phone']}`\n"
            f"**Latest OTP:** `{data['otp']}`\n"
            f"**2FA Status:** {data['two_fa']}\n"
        )
        if data["preview"]:
            reply_text += f"\n**Last Code Msg:** `{data['preview']}...`"

        await status.edit_text(reply_text)

    except (AuthKeyUnregistered, AuthKeyUnregisteredError):
        await status.edit_text("Invalid or expired string session.")
    except (UserDeactivated, UserDeactivatedBan):
        await status.edit_text("This Telegram account is banned or deactivated.")
    except (SessionPasswordNeeded, SessionPasswordNeededError):
        await status.edit_text("This session requires a 2FA password.")
    except Exception as e:
        await status.edit_text(f"Error: `{e}`")
