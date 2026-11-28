from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

WELCOME_TEXT = (
    "**Welcome to String Session Bot!** ✨\n\n"
    "Generate **Pyrogram** and **Telethon** string sessions easily, or send "
    "`/myid <string_session>` in private chat to view account details, fetch the "
    "latest login OTP (`777000`), and check 2FA status.\n\n"
    "**Available Commands:**\n"
    "• `/generate` — Generate a new string session\n"
    "• `/myid <string_session>` — Check session info, live OTP & 2FA\n"
    "• `/about` — View bot information"
)

ABOUT_TEXT = (
    "**About String Session Bot**\n\n"
    "A clean and reliable Telegram bot for generating **Pyrogram** and "
    "**Telethon** string sessions and inspecting session info.\n\n"
    "• **Owner:** `@pixieiii`\n"
    "• **Channel:** `@pixiiela`\n"
    "• **Privacy Note:** Always use `/myid` in private chat so your string session stays safe."
)


def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Generate Session", callback_data="generate"),
                InlineKeyboardButton("Channel", url="https://t.me/pixiiela"),
            ],
            [
                InlineKeyboardButton("About", callback_data="about_info"),
            ],
        ]
    )


@Client.on_message(filters.command("start") & filters.private)
async def custom_start(client: Client, message: Message):
    await message.reply_text(
        WELCOME_TEXT,
        reply_markup=main_keyboard(),
        disable_web_page_preview=True,
    )


@Client.on_message(filters.command("about") & filters.private)
async def custom_about(client: Client, message: Message):
    await message.reply_text(
        ABOUT_TEXT,
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("Back to Start", callback_data="back_start")]]
        ),
        disable_web_page_preview=True,
    )


@Client.on_callback_query(filters.regex("^about_info$"))
async def about_callback(client: Client, query):
    await query.message.edit_text(
        ABOUT_TEXT,
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("Back to Start", callback_data="back_start")]]
        ),
        disable_web_page_preview=True,
    )


@Client.on_callback_query(filters.regex("^back_start$"))
async def back_start_callback(client: Client, query):
    await query.message.edit_text(
        WELCOME_TEXT,
        reply_markup=main_keyboard(),
        disable_web_page_preview=True,
    )
