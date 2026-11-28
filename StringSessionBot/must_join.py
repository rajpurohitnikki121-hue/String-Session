from env import MUST_JOIN
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message
from pyrogram.errors import ChatAdminRequired, UserNotParticipant, ChatWriteForbidden

DEFAULT_CHANNEL = "@pixiiela"


@Client.on_message(filters.incoming & filters.private, group=-1)
async def must_join_channel(bot: Client, msg: Message):
    channel_target = (MUST_JOIN or DEFAULT_CHANNEL).strip()
    if not channel_target:
        return

    clean_join = channel_target.lstrip("@").strip()
    target_chat = (
        f"@{clean_join}"
        if clean_join.replace("_", "").isalnum() and not clean_join.lstrip("-").isdigit()
        else channel_target
    )

    try:
        try:
            await bot.get_chat_member(target_chat, msg.from_user.id)
        except UserNotParticipant:
            if clean_join.replace("_", "").isalnum() and not clean_join.lstrip("-").isdigit():
                link = f"https://t.me/{clean_join}"
            else:
                chat_info = await bot.get_chat(target_chat)
                link = chat_info.invite_link
            try:
                await msg.reply(
                    f"You must join [this channel]({link}) to use me. After joining, try again!",
                    disable_web_page_preview=True,
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("📢 Join Channel", url=link)]
                    ])
                )
                await msg.stop_propagation()
            except ChatWriteForbidden:
                pass
    except ChatAdminRequired:
        print(f"I'm not admin in the MUST_JOIN chat : {channel_target} !")
