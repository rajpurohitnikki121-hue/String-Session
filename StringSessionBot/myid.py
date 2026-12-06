import re
from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.errors import (
    AuthKeyUnregistered,
    SessionPasswordNeeded,
    UserDeactivated,
    UserDeactivatedBan,
)
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import AuthKeyUnregisteredError, SessionPasswordNeededError
from telethon.tl.functions.account import GetPasswordRequest
from env import API_ID, API_HASH


def extract_otp(text: str):
    if not text:
        return None
    match = re.search(r"\b(\d{5,6})\b", text)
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

        two_fa_status = "Enabled (2FA Active)"
        try:
            hint = await temp.get_password_hint()
            if hint:
                two_fa_status = f"Enabled | Hint: `{hint}`"
            else:
                two_fa_status = "Enabled (No hint set)"
        except Exception:
            two_fa_status = "Check Account Settings (Unable to read hint)"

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

        two_fa_status = "Unknown"
        try:
            pwd_info = await temp(GetPasswordRequest())
            if getattr(pwd_info, "has_password", False):
                hint = getattr(pwd_info, "hint", None)
                two_fa_status = f"Enabled | Hint: `{hint}`" if hint else "Enabled (No hint set)"
            else:
                two_fa_status = "Disabled"
        except Exception:
            two_fa_status = "Check Account Settings"

        return {
            "type": "Telethon",
            "id": me.id,
            "name": f"{me.first_name or ''} {me.last_name or ''}".strip(),
            "username": f"@{me.username}" if me.username else "None",
            "phone": f"+{me.phone}" if me.phone else "Hidden",
            "otp": otp_code,
            "preview": latest_msg_preview,
            "two_fa": two_fa_status,
        }
    finally:
        await temp.disconnect()


@Client.on_message(filters.command("myid") & filters.private)
async def myid_command(client: Client, message: Message):
    if len(message.command) < 2:
        return await message.reply_text(
            "**Usage:** `/myid <string_session>`\n\n"
            "Send your Pyrogram or Telethon string session."
        )

    session_str = message.text.split(None, 1)[1].strip()
    status = await message.reply_text("`Checking session, 2FA & live OTP...`")

    try:
        await message.delete()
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
