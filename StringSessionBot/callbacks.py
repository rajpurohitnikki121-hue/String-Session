import re
from data import Data
from env import API_ID, API_HASH
from pyrogram.types import Message
from telethon import TelegramClient
from pyrogram import Client, filters
from asyncio.exceptions import TimeoutError
from telethon.sessions import StringSession
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.errors import (
    ApiIdInvalid,
    PhoneNumberInvalid,
    PhoneCodeInvalid,
    PhoneCodeExpired,
    SessionPasswordNeeded,
    PasswordHashInvalid,
    AuthKeyUnregistered,
    SessionPasswordNeeded as SessionPasswordNeeded2,
    UserDeactivated,
    UserDeactivatedBan,
)

try:
    from pyrogram1 import Client as Client1
    from pyrogram1.errors import (
        ApiIdInvalid as ApiIdInvalid1,
        PhoneNumberInvalid as PhoneNumberInvalid1,
        PhoneCodeInvalid as PhoneCodeInvalid1,
        PhoneCodeExpired as PhoneCodeExpired1,
        SessionPasswordNeeded as SessionPasswordNeeded1,
        PasswordHashInvalid as PasswordHashInvalid1,
    )
except Exception as _e:
    print(f"pyrogram1 load nahi hua ({_e}); old Pyrogram option v2 client use karega.")
    Client1 = Client
    ApiIdInvalid1 = ApiIdInvalid
    PhoneNumberInvalid1 = PhoneNumberInvalid
    PhoneCodeInvalid1 = PhoneCodeInvalid
    PhoneCodeExpired1 = PhoneCodeExpired
    SessionPasswordNeeded1 = SessionPasswordNeeded
    PasswordHashInvalid1 = PasswordHashInvalid

from telethon.errors import (
    ApiIdInvalidError,
    PhoneNumberInvalidError,
    PhoneCodeInvalidError,
    PhoneCodeExpiredError,
    SessionPasswordNeededError,
    PasswordHashInvalidError,
    AuthKeyUnregisteredError,
    SessionPasswordNeededError as SessionPasswordNeededError2,
)


ask_ques = "Please choose the python library you want to generate string session for"
buttons_ques = [
    [
        InlineKeyboardButton("Pyrogram", callback_data="pyrogram1"),
        InlineKeyboardButton("Telethon", callback_data="telethon"),
    ],
    [
        InlineKeyboardButton("Pyrogram v2 [New]", callback_data="pyrogram"),
    ],
    [
        InlineKeyboardButton("Pyrogram Bot", callback_data="pyrogram_bot"),
        InlineKeyboardButton("Telethon Bot", callback_data="telethon_bot"),
    ],
]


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


@Client.on_message(filters.private & ~filters.forwarded & filters.command("generate"))
async def main(_, msg):
    await msg.reply(ask_ques, reply_markup=InlineKeyboardMarkup(buttons_ques))


@Client.on_message(filters.private & ~filters.forwarded & filters.command("myid"))
async def myid_command(bot: Client, msg: Message):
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
    except (SessionPasswordNeeded2, SessionPasswordNeededError2):
        await status.edit_text("This session requires a 2FA password.")
    except Exception as e:
        await status.edit_text(f"Error: `{e}`")


async def generate_session(
    bot: Client,
    msg: Message,
    telethon=False,
    old_pyro: bool = False,
    is_bot: bool = False,
):
    if telethon:
        ty = "Telethon"
    else:
        ty = "Pyrogram"
        if not old_pyro:
            ty += " v2"
    if is_bot:
        ty += " Bot"
    await msg.reply(f"Starting {ty} Session Generation...")
    user_id = msg.chat.id

    # Bot ke env se API_ID aur API_HASH automatic use honge
    api_id = int(API_ID)
    api_hash = API_HASH

    if not is_bot:
        t = "Now please send your `PHONE_NUMBER` along with the country code.\nExample: `+19876543210`"
    else:
        t = "Now please send your `BOT_TOKEN`\nExample: `12345:abcdefghijklmnopqrstuvwxyz`"
    phone_number_msg = await bot.ask(user_id, t, filters=filters.text)
    if await cancelled(phone_number_msg):
        return
    phone_number = phone_number_msg.text.strip()

    if not is_bot:
        await msg.reply("Sending OTP...")
    else:
        await msg.reply("Logging as Bot User...")

    if telethon and is_bot:
        client = TelegramClient(StringSession(), api_id, api_hash)
    elif telethon:
        client = TelegramClient(StringSession(), api_id, api_hash)
    elif is_bot:
        client = Client(
            name="bot",
            api_id=api_id,
            api_hash=api_hash,
            bot_token=phone_number,
            in_memory=True,
        )
    elif old_pyro:
        client = Client1(":memory:", api_id=api_id, api_hash=api_hash)
    else:
        client = Client(name="user", api_id=api_id, api_hash=api_hash, in_memory=True)

    await client.connect()
    try:
        code = None
        if not is_bot:
            if telethon:
                code = await client.send_code_request(phone_number)
            else:
                code = await client.send_code(phone_number)
    except (ApiIdInvalid, ApiIdInvalidError, ApiIdInvalid1):
        await msg.reply(
            "Bot's `API_ID` and `API_HASH` combination in config is invalid.",
            reply_markup=InlineKeyboardMarkup(Data.generate_button),
        )
        return
    except (PhoneNumberInvalid, PhoneNumberInvalidError, PhoneNumberInvalid1):
        await msg.reply(
            "`PHONE_NUMBER` is invalid. Please start generating session again.",
            reply_markup=InlineKeyboardMarkup(Data.generate_button),
        )
        return

    try:
        phone_code_msg = None
        if not is_bot:
            phone_code_msg = await bot.ask(
                user_id,
                "Please check for an OTP in official telegram account. If you got it, send OTP here after reading the below format.\nIf OTP is `12345`, **please send it as** `1 2 3 4 5`.",
                filters=filters.text,
                timeout=600,
            )
            if await cancelled(phone_code_msg):
                return
    except TimeoutError:
        await msg.reply(
            "Time limit reached of 10 minutes. Please start generating session again.",
            reply_markup=InlineKeyboardMarkup(Data.generate_button),
        )
        return

    if not is_bot:
        phone_code = phone_code_msg.text.replace(" ", "")
        try:
            if telethon:
                await client.sign_in(phone_number, phone_code, password=None)
            else:
                await client.sign_in(phone_number, code.phone_code_hash, phone_code)
        except (PhoneCodeInvalid, PhoneCodeInvalidError, PhoneCodeInvalid1):
            await msg.reply(
                "OTP is invalid. Please start generating session again.",
                reply_markup=InlineKeyboardMarkup(Data.generate_button),
            )
            return
        except (PhoneCodeExpired, PhoneCodeExpiredError, PhoneCodeExpired1):
            await msg.reply(
                "OTP is expired. Please start generating session again.",
                reply_markup=InlineKeyboardMarkup(Data.generate_button),
            )
            return
        except (SessionPasswordNeeded, SessionPasswordNeededError, SessionPasswordNeeded1):
            try:
                two_step_msg = await bot.ask(
                    user_id,
                    "Your account has enabled two-step verification. Please provide the password.",
                    filters=filters.text,
                    timeout=300,
                )
            except TimeoutError:
                await msg.reply(
                    "Time limit reached of 5 minutes. Please start generating session again.",
                    reply_markup=InlineKeyboardMarkup(Data.generate_button),
                )
                return
            try:
                password = two_step_msg.text
                if telethon:
                    await client.sign_in(password=password)
                else:
                    await client.check_password(password=password)
            except (PasswordHashInvalid, PasswordHashInvalidError, PasswordHashInvalid1):
                await two_step_msg.reply(
                    "Invalid Password Provided. Please start generating session again.",
                    quote=True,
                    reply_markup=InlineKeyboardMarkup(Data.generate_button),
                )
                return
    else:
        if telethon:
            await client.start(bot_token=phone_number)
        else:
            await client.sign_in_bot(phone_number)

    if telethon:
        string_session = client.session.save()
    else:
        string_session = await client.export_session_string()

    text = (
        f"**{ty.upper()} STRING SESSION**\n\n"
        f"`{string_session}`\n\n"
        f"Generated by @pixiiela\n"
        f"Do not share with anyone your string session."
    )
    try:
        if not is_bot:
            await client.send_message("me", text)
        else:
            await bot.send_message(msg.chat.id, text)
    except KeyError:
        pass

    await client.disconnect()
    await bot.send_message(
        msg.chat.id,
        "Successfully generated {} string session.\n\nPlease check your saved messages!\n\nBy @pixiiela".format(
            "telethon" if telethon else "pyrogram"
        ),
    )


async def cancelled(msg):
    if "/cancel" in msg.text:
        await msg.reply(
            "Cancelled the Process!",
            quote=True,
            reply_markup=InlineKeyboardMarkup(Data.generate_button),
        )
        return True
    elif "/restart" in msg.text:
        await msg.reply(
            "Restarted the Bot!",
            quote=True,
            reply_markup=InlineKeyboardMarkup(Data.generate_button),
        )
        return True
    elif msg.text.startswith("/"):
        await msg.reply("Cancelled the generation process!", quote=True)
        return True
    else:
        return False
