from data import Data
from pyrogram import Client, filters
from pyrogram.types import CallbackQuery, InlineKeyboardMarkup
from StringSessionBot.generate import ask_ques, buttons_ques, generate_session


@Client.on_callback_query()
async def callback_router(bot: Client, query: CallbackQuery):
    data = query.data
    msg = query.message

    if data == "home":
        me = await bot.get_me()
        user_mention = query.from_user.mention if query.from_user else "there"
        await msg.edit_text(
            Data.START.format(user_mention, me.mention),
            reply_markup=InlineKeyboardMarkup(Data.buttons),
            disable_web_page_preview=True,
        )
        await query.answer()
        return

    if data == "help":
        await msg.edit_text(
            Data.HELP,
            reply_markup=InlineKeyboardMarkup(Data.home_buttons),
            disable_web_page_preview=True,
        )
        await query.answer()
        return

    if data == "about":
        await msg.edit_text(
            Data.ABOUT,
            reply_markup=InlineKeyboardMarkup(Data.home_buttons),
            disable_web_page_preview=True,
        )
        await query.answer()
        return

    if data == "generate":
        await query.answer()
        await msg.reply(
            ask_ques,
            reply_markup=InlineKeyboardMarkup(buttons_ques),
        )
        return

    if data == "pyrogram1":
        await query.answer()
        await generate_session(bot, msg, old_pyro=True)
        return

    if data == "pyrogram":
        await query.answer()
        await generate_session(bot, msg)
        return

    if data == "pyrogram_bot":
        await query.answer()
        await generate_session(bot, msg, is_bot=True)
        return

    if data == "telethon":
        await query.answer()
        await generate_session(bot, msg, telethon=True)
        return

    if data == "telethon_bot":
        await query.answer()
        await generate_session(bot, msg, telethon=True, is_bot=True)
        return

    await query.answer()
