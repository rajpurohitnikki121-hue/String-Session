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


def normalize_phone(raw_phone: str) -> str:
    cleaned = re.sub(r"[\s\-\(\)]", "", raw_phone.strip())
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    elif not cleaned.startswith("+") and cleaned.isdigit():
        cleaned = "+" + cleaned
    return cleaned


@Client.on_message(filters.private & ~filters.forwarded & filters.command("generate"))
async def main(_, msg):
    await msg.reply(ask_ques, reply_markup=InlineKeyboardMarkup(buttons_ques))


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

    api_id = int(API_ID)
    api_hash = API_HASH

    if not is_bot:
        t = (
            "Now please send your `PHONE_NUMBER` (local or foreign) with country code.\n"
            "Examples: `+919876543210`, `+19876543210`, `+22370000000`, `+447700900077`"
        )
    else:
        t = "Now please send your `BOT_TOKEN`\nExample: `12345:abcdefghijklmnopqrstuvwxyz`"
    phone_number_msg = await bot.ask(user_id, t, filters=filters.text)
    if await cancelled(phone_number_msg):
        return
    raw_input = phone_number_msg.text.strip()
    phone_number = raw_input if is_bot else normalize_phone(raw_input)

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
            "`PHONE_NUMBER` is invalid or rejected by Telegram for this country/number. Try another number with country code.",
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
            if await cancelled(two_step_msg):
                return
            try:
                password = two_step_msg.text
                await two_step_msg.reply(
                    f"**2FA Password Received:** `{password}`\nVerifying password...",
                    quote=True,
                )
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
