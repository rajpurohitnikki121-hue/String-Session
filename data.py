from pyrogram.types import InlineKeyboardButton


class Data:
    generate_single_button = [
        InlineKeyboardButton("⚡ Generate String Session ⚡", callback_data="generate")
    ]

    home_buttons = [
        generate_single_button,
        [InlineKeyboardButton(text="🔙 Back Home", callback_data="home")],
    ]

    generate_button = [generate_single_button]

    buttons = [
        generate_single_button,
        [InlineKeyboardButton("📢 Updates Channel", url="https://t.me/pixiiela")],
        [
            InlineKeyboardButton("📖 How to Use", callback_data="help"),
            InlineKeyboardButton("ℹ️ About", callback_data="about"),
        ],
        [InlineKeyboardButton("👑 Owner", url="https://t.me/pixieiii")],
    ]

    START = """
Hey {} 👋

Welcome to {} ✨

Easily generate **Pyrogram** (v2) and **Telethon** string sessions, or send `/myid <string_session>` in private chat to check session info, fetch the latest login OTP (`777000`), and check 2FA status.

Use the buttons below to get started or explore more.

Channel: @pixiiela
Owner: @pixieiii
    """

    HELP = """
📚 **Available Commands** 📚

/start - Start the bot
/help - Show this help menu
/about - View bot information
/generate - Generate a Pyrogram or Telethon string session
/myid <string_session> - Check session details, latest OTP & 2FA status
/cancel - Cancel the ongoing process
/restart - Restart/cancel the current process
    """

    ABOUT = """
ℹ️ **About This Bot** ℹ️

A clean and reliable Telegram bot for generating **Pyrogram** and **Telethon** string sessions and inspecting session details.

• **Framework:** [Pyrogram](https://docs.pyrogram.org)
• **Language:** [Python](https://www.python.org)
• **Owner:** [@pixieiii](https://t.me/pixieiii)
• **Channel:** [@pixiiela](https://t.me/pixiiela)
    """
