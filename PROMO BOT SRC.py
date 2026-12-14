import os
import json
import time
import html
import logging
import telebot

from telebot import types


# =========================================================
# CONFIGURATION
# =========================================================

BOT_TOKEN = "9048539733:AAEB3uzzctkN-VtZMzyEQSXl2kGtSVDrVNo"

SUPER_ADMIN_ID = 8696441527

DATA_FILE = "bot_data.json"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

bot = telebot.TeleBot(BOT_TOKEN)


# =========================================================
# EMOJI IDS
# =========================================================

EMOJI_STATS = "5244837092042750681"
EMOJI_FIRE = "6010495964098337416"
EMOJI_STAR = "6118640912739339856"
EMOJI_LINK = "5271604874419647061"


# =========================================================
# CUSTOM INLINE BUTTON
# =========================================================

class StyledInlineButton(types.InlineKeyboardButton):

    def __init__(
        self,
        text,
        style=None,
        icon_custom_emoji_id=None,
        **kwargs
    ):
        super().__init__(text, **kwargs)

        self.style = style
        self.icon_custom_emoji_id = (
            str(icon_custom_emoji_id)
            if icon_custom_emoji_id
            else None
        )

    def to_dict(self):

        result = super().to_dict()

        if self.style:
            result["style"] = self.style

        if self.icon_custom_emoji_id:
            result["icon_custom_emoji_id"] = (
                self.icon_custom_emoji_id
            )

        return result


# =========================================================
# DEFAULT DATA
# =========================================================

DEFAULT_DATA = {
    "admins": [SUPER_ADMIN_ID],

    "users": [],

    "channels": [],

    "bonus_key": "DEFAULT_KEY",

    "generate_key_link": "https://t.me/+D3yrVWu4zwM4NTFl",

    "get_key_link": "https://t.me/+OYIO0fNJPbFkMzg9",

    "btn_emojis": {
        "gen_key": EMOJI_STAR,
        "verify": EMOJI_LINK
    },

    "start_text": (
        f"<tg-emoji emoji-id='{EMOJI_FIRE}'>🔔</tg-emoji> "
        "<b>WELCOME TO BOT</b> 🥷\n\n"

        "🟢 <b>JOIN ALL CHANNELS TO UNLOCK</b> ↗️\n\n"

        f"<tg-emoji emoji-id='{EMOJI_STAR}'>⭐</tg-emoji> "
        "<b>HOW TO GET KEY</b> 🛡️\n"

        f"<tg-emoji emoji-id='{EMOJI_LINK}'>🔗</tg-emoji> "
        "<b>JOIN ALL</b> ✅"
    ),

    "media_type": None,

    "media_file_id": None,

    "voice_file_id": None,

    "voice_caption": (
        f"<tg-emoji emoji-id='{EMOJI_FIRE}'>🔥</tg-emoji> "
        "<b>VOICE MESSAGE</b> ✅"
    ),

    "success_text": (
        f"<tg-emoji emoji-id='{EMOJI_STAR}'>⭐</tg-emoji> "
        "<b>VERIFICATION COMPLETE</b>\n\n"
        "🎉 You've joined all channels!\n"
        "🔑 <b>Your Key:</b> <code>{key}</code>"
    )
}


# =========================================================
# DATA MANAGEMENT
# =========================================================

def save_data():

    temp_file = DATA_FILE + ".tmp"

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )

    os.replace(temp_file, DATA_FILE)


def load_data():

    if not os.path.exists(DATA_FILE):
        return json.loads(json.dumps(DEFAULT_DATA))

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            saved = json.load(file)

        if not isinstance(saved, dict):
            raise ValueError("Invalid data format")

        defaults = json.loads(json.dumps(DEFAULT_DATA))

        for key, value in defaults.items():

            if key not in saved:
                saved[key] = value

        for key, value in defaults["btn_emojis"].items():

            saved.setdefault("btn_emojis", {})

            if key not in saved["btn_emojis"]:
                saved["btn_emojis"][key] = value

        if not isinstance(saved.get("users"), list):
            saved["users"] = []

        if not isinstance(saved.get("admins"), list):
            saved["admins"] = [SUPER_ADMIN_ID]

        if not isinstance(saved.get("channels"), list):
            saved["channels"] = []

        if SUPER_ADMIN_ID not in saved["admins"]:
            saved["admins"].append(SUPER_ADMIN_ID)

        return saved

    except Exception:

        logger.exception("Could not load saved data")

        return json.loads(json.dumps(DEFAULT_DATA))


data = load_data()


def is_admin(user_id):

    return user_id in data.get(
        "admins",
        [SUPER_ADMIN_ID]
    )


def register_user(user_id):

    if user_id not in data["users"]:

        data["users"].append(user_id)

        save_data()


# =========================================================
# KEYBOARD HELPER
# =========================================================

def make_button(
    text,
    callback_data=None,
    url=None,
    style=None,
    emoji_id=None
):

    kwargs = {}

    if callback_data is not None:
        kwargs["callback_data"] = callback_data

    if url is not None:
        kwargs["url"] = url

    return StyledInlineButton(
        text,
        style=style,
        icon_custom_emoji_id=emoji_id,
        **kwargs
    )


# =========================================================
# JOIN VERIFICATION
# =========================================================

def check_user_joined(user_id):

    channels = data.get("channels", [])

    if not channels:
        return True

    valid_statuses = {
        "creator",
        "administrator",
        "member"
    }

    for channel in channels:

        chat_id = channel.get("chat_id")

        if not chat_id:
            return False

        try:

            if isinstance(chat_id, str):

                if chat_id.lstrip("-").isdigit():
                    chat_id = int(chat_id)

            member = bot.get_chat_member(
                chat_id=chat_id,
                user_id=user_id
            )

            if member.status in valid_statuses:
                continue

            if (
                member.status == "restricted"
                and getattr(member, "is_member", False)
            ):
                continue

            return False

        except Exception:

            logger.exception(
                "Membership check failed for channel %s",
                chat_id
            )

            return False

    return True


# =========================================================
# SUCCESS MESSAGE
# =========================================================

def get_success_message():

    template = data.get(
        "success_text",
        DEFAULT_DATA["success_text"]
    )

    key_value = html.escape(
        str(data.get("bonus_key", "DEFAULT_KEY"))
    )

    return template.replace("{key}", key_value)


# =========================================================
# START KEYBOARD
# =========================================================

def get_start_keyboard():

    markup = types.InlineKeyboardMarkup(
        row_width=2
    )

    channels = data.get("channels", [])

    # IMPORTANT:
    # Buttons must be added in pairs.
    # Calling markup.add(button) separately puts each
    # channel button on its own row.

    channel_buttons = []

    for index, channel in enumerate(channels):

        name = str(
            channel.get("name", f"CHANNEL {index + 1}")
        )

        link = channel.get("link", "https://t.me/+D3yrVWu4zwM4NTFl")

        emoji_id = (
            channel.get("5271604874419647061")
            or EMOJI_FIRE
        )

        channel_buttons.append(
            make_button(
                name,
                url=link,
                style="success",
                emoji_id=emoji_id
            )
        )

    # Two channel buttons per row.
    for index in range(0, len(channel_buttons), 2):

        row = channel_buttons[index:index + 2]

        markup.row(*row)

    # Generate and verify buttons on the same row.

    btn_emojis = data.get("btn_emojis", {})

    generate_emoji = btn_emojis.get(
        "gen_key",
        EMOJI_STAR
    )

    verify_emoji = btn_emojis.get(
        "verify",
        5271604874419647061
    )

    generate_link = data.get(
        "generate_key_link",
        "https://t.me/+D3yrVWu4zwM4NTFl"
    )

    markup.row(
        make_button(
            "𝐆𝐄𝐓 𝐊𝐄𝐘 ",
            url=generate_link,
            style="success",
            emoji_id=generate_emoji
        ),

        make_button(
            "Verify JOIN ",
            callback_data="verify_sub",
            style="primary",
            emoji_id=verify_emoji
        )
    )

    return markup


# =========================================================
# ADMIN KEYBOARD
# =========================================================

def get_admin_keyboard():

    markup = types.InlineKeyboardMarkup(
        row_width=2
    )

    buttons = [

        make_button(
            "Photo",
            callback_data="set_photo",
            style="primary",
            emoji_id=EMOJI_STAR
        ),

        make_button(
            "Video",
            callback_data="set_video",
            style="primary",
            emoji_id=EMOJI_FIRE
        ),

        make_button(
            "Voice",
            callback_data="set_voice",
            style="primary",
            emoji_id=EMOJI_STAR
        ),

        make_button(
            "Caption",
            callback_data="set_caption",
            style="primary",
            emoji_id=EMOJI_LINK
        ),

        make_button(
            "Add Channel",
            callback_data="add_channel",
            style="success",
            emoji_id=EMOJI_LINK
        ),

        make_button(
            "Delete Channel",
            callback_data="remove_channel",
            style="danger",
            emoji_id=EMOJI_FIRE
        ),

        make_button(
            "Button Emojis",
            callback_data="manage_emojis_menu",
            style="primary",
            emoji_id=EMOJI_STAR
        ),

        make_button(
            "Generate Link",
            callback_data="set_gen_link",
            style="success",
            emoji_id=EMOJI_LINK
        ),

        make_button(
            "GET KEY Link",
            callback_data="set_get_link",
            style="success",
            emoji_id=EMOJI_LINK
        ),

        make_button(
            "Change Key",
            callback_data="change_key_prompt",
            style="primary",
            emoji_id=EMOJI_STAR
        ),

        make_button(
            "Add Admin",
            callback_data="add_admin_prompt",
            style="primary",
            emoji_id=EMOJI_STAR
        ),

        make_button(
            "Remove Admin",
            callback_data="remove_admin_prompt",
            style="danger",
            emoji_id=EMOJI_FIRE
        ),

        make_button(
            "Broadcast",
            callback_data="start_broadcast",
            style="success",
            emoji_id=EMOJI_FIRE
        ),

        make_button(
            "Refresh",
            callback_data="refresh_panel",
            style="primary",
            emoji_id=EMOJI_STATS
        )
    ]

    for index in range(0, len(buttons), 2):

        markup.row(*buttons[index:index + 2])

    return markup


# =========================================================
# ADMIN PANEL TEXT
# =========================================================

def get_admin_text():

    total_users = len(data.get("users", []))

    total_admins = len(data.get("admins", []))

    current_key = html.escape(
        str(data.get("bonus_key", "DEFAULT_KEY"))
    )

    return (
        f"<tg-emoji emoji-id='{EMOJI_FIRE}'>🔥</tg-emoji> "
        "<b>PREMIUM ADMIN PANEL</b>\n\n"

        f"<tg-emoji emoji-id='{EMOJI_STATS}'>📈</tg-emoji> "
        f"<b>Total Users:</b> {total_users}\n"

        f"<tg-emoji emoji-id='{EMOJI_STATS}'>📊</tg-emoji> "
        f"<b>Total Channels:</b> "
        f"{len(data.get('channels', []))}\n"

        f"<tg-emoji emoji-id='{EMOJI_STAR}'>⭐</tg-emoji> "
        f"<b>Total Admins:</b> {total_admins}/20\n\n"

        f"<tg-emoji emoji-id='{EMOJI_LINK}'>🔑</tg-emoji> "
        f"<b>Current Key:</b> <code>{current_key}</code>"
    )


# =========================================================
# SEND START MESSAGE
# =========================================================

@bot.message_handler(commands=["start"])
def start_cmd(message):

    try:

        user_id = message.from_user.id

        register_user(user_id)

        text = data.get(
            "start_text",
            DEFAULT_DATA["start_text"]
        )

        keyboard = get_start_keyboard()

        media_type = data.get("media_type")

        media_id = data.get("media_file_id")

        # Send configured media if available.

        if media_type == "photo" and media_id:

            bot.send_photo(
                message.chat.id,
                media_id,
                caption=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )

        elif media_type == "video" and media_id:

            bot.send_video(
                message.chat.id,
                media_id,
                caption=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )

        else:

            bot.send_message(
                message.chat.id,
                text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )

        # Voice message is sent separately.

        voice_id = data.get("voice_file_id")

        if voice_id:

            voice_caption = data.get(
                "voice_caption",
                DEFAULT_DATA["voice_caption"]
            )

            bot.send_voice(
                message.chat.id,
                voice_id,
                caption=voice_caption,
                parse_mode="HTML"
            )

    except Exception:

        logger.exception("/start failed")

        try:

            bot.send_message(
                message.chat.id,
                "⚠️ Bot message send korte problem hoyeche. "
                "Admin-ke log check korte bolo."
            )

        except Exception:
            logger.exception("Could not send error message")


# =========================================================
# ADMIN COMMAND
# =========================================================

@bot.message_handler(commands=["admin"])
def admin_cmd(message):

    if not is_admin(message.from_user.id):

        bot.reply_to(
            message,
            "⛔ You are not authorized to access this panel."
        )

        return

    try:

        bot.send_message(
            message.chat.id,
            get_admin_text(),
            reply_markup=get_admin_keyboard(),
            parse_mode="HTML"
        )

    except Exception:

        logger.exception("Admin panel failed")

        bot.send_message(
            message.chat.id,
            "Admin panel load korte problem hoyeche."
        )


# =========================================================
# VERIFY CALLBACK
# =========================================================

@bot.callback_query_handler(
    func=lambda call: call.data == "verify_sub"
)
def verify_callback(call):

    user_id = call.from_user.id

    try:

        if not check_user_joined(user_id):

            bot.answer_callback_query(
                call.id,
                "❌ Please join all channels first!",
                show_alert=True
            )

            return

        bot.answer_callback_query(
            call.id,
            "✅ Verification successful!"
        )

        bot.send_message(
            call.message.chat.id,
            get_success_message(),
            parse_mode="HTML"
        )

    except Exception:

        logger.exception("Verification callback failed")

        try:

            bot.answer_callback_query(
                call.id,
                "Something went wrong. Please try again.",
                show_alert=True
            )

        except Exception:
            pass


# =========================================================
# ADMIN CALLBACKS
# =========================================================

@bot.callback_query_handler(
    func=lambda call: True
)
def admin_callback(call):

    user_id = call.from_user.id

    if not is_admin(user_id):

        bot.answer_callback_query(
            call.id,
            "⛔ Admin only!",
            show_alert=True
        )

        return

    try:

        action = call.data

        bot.answer_callback_query(call.id)

        # ---------------- REFRESH ----------------

        if action == "refresh_panel":

            bot.edit_message_text(
                get_admin_text(),
                call.message.chat.id,
                call.message.message_id,
                reply_markup=get_admin_keyboard(),
                parse_mode="HTML"
            )

        # ---------------- PHOTO ----------------

        elif action == "set_photo":

            msg = bot.send_message(
                call.message.chat.id,
                "📸 Send the welcome photo."
            )

            bot.register_next_step_handler(
                msg,
                process_save_photo
            )

        # ---------------- VIDEO ----------------

        elif action == "set_video":

            msg = bot.send_message(
                call.message.chat.id,
                "🎥 Send the welcome video."
            )

            bot.register_next_step_handler(
                msg,
                process_save_video
            )

        # ---------------- VOICE ----------------

        elif action == "set_voice":

            msg = bot.send_message(
                call.message.chat.id,
                "🎙️ Send a voice message."
            )

            bot.register_next_step_handler(
                msg,
                process_save_voice
            )

        # ---------------- CAPTION ----------------

        elif action == "set_caption":

            msg = bot.send_message(
                call.message.chat.id,
                "📝 Send the new welcome text."
            )

            bot.register_next_step_handler(
                msg,
                process_save_caption
            )

        # ---------------- ADD CHANNEL ----------------

        elif action == "add_channel":

            bot.send_message(
                call.message.chat.id,

                "🔔 <b>ADD CHANNEL</b>\n\n"

                "Send the details in this format:\n\n"

                "<code>CHANNEL 1 | @username | "
                "https://t.me/username</code>\n\n"

                "Optional custom emoji ID:\n"

                "<code>CHANNEL 1 | @username | "
                "https://t.me/username | 123456789</code>\n\n"

                "For private channels, use the numeric "
                "chat ID and invite link.",

                parse_mode="HTML"
            )

            msg = bot.send_message(
                call.message.chat.id,
                "Now send the channel details."
            )

            bot.register_next_step_handler(
                msg,
                process_add_channel
            )

        # ---------------- REMOVE CHANNEL ----------------

        elif action == "remove_channel":

            channels = data.get("channels", [])

            if not channels:

                bot.send_message(
                    call.message.chat.id,
                    "There are no channels to remove."
                )

                return

            markup = types.InlineKeyboardMarkup(
                row_width=2
            )

            for index, channel in enumerate(channels):

                markup.add(
                    make_button(
                        channel.get("name", "CHANNEL"),
                        callback_data=f"delete_channel_{index}",
                        style="danger",
                        emoji_id=EMOJI_FIRE
                    )
                )

            bot.send_message(
                call.message.chat.id,
                "Select a channel to delete:",
                reply_markup=markup
            )

        # ---------------- DELETE CHANNEL ----------------

        elif action.startswith("delete_channel_"):

            index = int(
                action.replace("delete_channel_", "")
            )

            channels = data.get("channels", [])

            if 0 <= index < len(channels):

                removed = channels.pop(index)

                save_data()

                bot.send_message(
                    call.message.chat.id,
                    "✅ Channel removed: "
                    + html.escape(removed.get("name", "CHANNEL")),
                    parse_mode="HTML"
                )

        # ---------------- EMOJI MENU ----------------

        elif action == "manage_emojis_menu":

            markup = types.InlineKeyboardMarkup(
                row_width=2
            )

            for index, channel in enumerate(
                data.get("channels", [])
            ):

                markup.add(
                    make_button(
                        f"Channel {index + 1} Emoji",
                        callback_data=f"setch_emj_{index}",
                        style="primary"
                    )
                )

            markup.row(
                make_button(
                    "Generate Emoji",
                    callback_data="set_btn_emj_gen_key",
                    style="success"
                ),

                make_button(
                    "Verify Emoji",
                    callback_data="set_btn_emj_verify",
                    style="primary"
                )
            )

            markup.add(
                make_button(
                    "Back",
                    callback_data="refresh_panel",
                    style="danger"
                )
            )

            bot.send_message(
                call.message.chat.id,
                "🎨 Select a button to change its emoji:",
                reply_markup=markup
            )

        # ---------------- CHANNEL EMOJI ----------------

        elif action.startswith("setch_emj_"):

            index = int(
                action.replace("setch_emj_", "")
            )

            if index >= len(data.get("channels", [])):
                return

            msg = bot.send_message(
                call.message.chat.id,
                "Send the numeric custom emoji ID, "
                "or send reset."
            )

            bot.register_next_step_handler(
                msg,
                process_save_channel_emoji,
                index
            )

        # ---------------- BUTTON EMOJI ----------------

        elif action.startswith("set_btn_emj_"):

            target = action.replace(
                "set_btn_emj_", ""
            )

            msg = bot.send_message(
                call.message.chat.id,
                "Send the numeric custom emoji ID, "
                "or send reset."
            )

            bot.register_next_step_handler(
                msg,
                process_save_btn_emoji,
                target
            )

        # ---------------- GENERATE LINK ----------------

        elif action == "set_gen_link":

            msg = bot.send_message(
                call.message.chat.id,
                "🔗 Send the Generate Key URL."
            )

            bot.register_next_step_handler(
                msg,
                process_save_gen_link
            )

        # ---------------- GET KEY LINK ----------------

        elif action == "set_get_link":

            msg = bot.send_message(
                call.message.chat.id,
                "🔗 Send the GET KEY URL."
            )

            bot.register_next_step_handler(
                msg,
                process_save_get_link
            )

        # ---------------- CHANGE KEY ----------------

        elif action == "change_key_prompt":

            msg = bot.send_message(
                call.message.chat.id,
                "🔑 Send the new key."
            )

            bot.register_next_step_handler(
                msg,
                process_save_key
            )

        # ---------------- ADD ADMIN ----------------

        elif action == "add_admin_prompt":

            msg = bot.send_message(
                call.message.chat.id,
                "Send the new admin's numeric Telegram ID."
            )

            bot.register_next_step_handler(
                msg,
                process_add_admin
            )

        # ---------------- REMOVE ADMIN ----------------

        elif action == "remove_admin_prompt":

            msg = bot.send_message(
                call.message.chat.id,
                "Send the admin ID to remove."
            )

            bot.register_next_step_handler(
                msg,
                process_remove_admin
            )

        # ---------------- BROADCAST ----------------

        elif action == "start_broadcast":

            msg = bot.send_message(
                call.message.chat.id,
                "📢 Send the broadcast text."
            )

            bot.register_next_step_handler(
                msg,
                process_broadcast
            )

    except Exception:

        logger.exception("Admin callback failed")

        try:

            bot.send_message(
                call.message.chat.id,
                "❌ An error occurred. Check the terminal logs."
            )

        except Exception:
            pass


# =========================================================
# SAVE CHANNEL EMOJI
# =========================================================

def process_save_channel_emoji(message, index):

    if not message.text:
        return

    value = message.text.strip()

    channels = data.get("channels", [])

    if index >= len(channels):
        return

    if value.lower() == "reset":

        channels[index]["emoji_id"] = EMOJI_FIRE

    elif value.isdigit():

        channels[index]["emoji_id"] = value

    else:

        bot.send_message(
            message.chat.id,
            "❌ Send a numeric emoji ID or reset."
        )

        return

    save_data()

    bot.send_message(
        message.chat.id,
        "✅ Channel emoji updated."
    )


# =========================================================
# SAVE BUTTON EMOJI
# =========================================================

def process_save_btn_emoji(message, target):

    if not message.text:
        return

    value = message.text.strip()

    if target not in ("gen_key", "verify"):
        return

    default_emoji = (
        EMOJI_STAR
        if target == "gen_key"
        else EMOJI_LINK
    )

    if value.lower() == "reset":

        data["btn_emojis"][target] = default_emoji

    elif value.isdigit():

        data["btn_emojis"][target] = value

    else:

        bot.send_message(
            message.chat.id,
            "❌ Send a numeric emoji ID or reset."
        )

        return

    save_data()

    bot.send_message(
        message.chat.id,
        "✅ Button emoji updated."
    )


# =========================================================
# SAVE PHOTO
# =========================================================

def process_save_photo(message):

    if not message.photo:

        bot.send_message(
            message.chat.id,
            "❌ Please send a photo."
        )

        return

    data["media_type"] = "photo"

    data["media_file_id"] = message.photo[-1].file_id

    save_data()

    bot.send_message(
        message.chat.id,
        "✅ Welcome photo saved."
    )


# =========================================================
# SAVE VIDEO
# =========================================================

def process_save_video(message):

    if not message.video:

        bot.send_message(
            message.chat.id,
            "❌ Please send a video."
        )

        return

    data["media_type"] = "video"

    data["media_file_id"] = message.video.file_id

    save_data()

    bot.send_message(
        message.chat.id,
        "✅ Welcome video saved."
    )


# =========================================================
# SAVE VOICE
# =========================================================

def process_save_voice(message):

    if not message.voice:

        bot.send_message(
            message.chat.id,
            "❌ Please send a voice message."
        )

        return

    data["voice_file_id"] = message.voice.file_id

    save_data()

    bot.send_message(
        message.chat.id,
        "✅ Voice message saved."
    )


# =========================================================
# SAVE CAPTION
# =========================================================

def process_save_caption(message):

    if not message.text:

        bot.send_message(
            message.chat.id,
            "❌ Please send text."
        )

        return

    data["start_text"] = message.text

    save_data()

    bot.send_message(
        message.chat.id,
        "✅ Welcome text updated."
    )


# =========================================================
# SAVE GENERATE LINK
# =========================================================

def process_save_gen_link(message):

    if not message.text:
        return

    link = message.text.strip()

    if not link.startswith(("https://", "http://")):

        bot.send_message(
            message.chat.id,
            "❌ Send a valid URL."
        )

        return

    data["generate_key_link"] = link

    save_data()

    bot.send_message(
        message.chat.id,
        "✅ Generate Key link updated."
    )


# =========================================================
# SAVE GET KEY LINK
# =========================================================

def process_save_get_link(message):

    if not message.text:
        return

    link = message.text.strip()

    if not link.startswith(("https://", "http://")):

        bot.send_message(
            message.chat.id,
            "❌ Send a valid URL."
        )

        return

    data["get_key_link"] = link

    save_data()

    bot.send_message(
        message.chat.id,
        "✅ GET KEY link updated."
    )


# =========================================================
# SAVE KEY
# =========================================================

def process_save_key(message):

    if not message.text:
        return

    data["bonus_key"] = message.text.strip()

    save_data()

    bot.send_message(
        message.chat.id,
        "✅ Key updated successfully."
    )


# =========================================================
# ADD CHANNEL
# =========================================================

def process_add_channel(message):

    if not message.text:
        return

    parts = [
        item.strip()
        for item in message.text.split("|")
    ]

    if len(parts) < 3:

        bot.send_message(
            message.chat.id,
            "❌ Invalid format.\n\n"
            "Example:\n"
            "CHANNEL 1 | @username | https://t.me/username"
        )

        return

    name = parts[0]

    chat_id = parts[1]

    link = parts[2]

    emoji_id = (
        parts[3]
        if len(parts) > 3 and parts[3].isdigit()
        else EMOJI_FIRE
    )

    if not name or not chat_id:

        bot.send_message(
            message.chat.id,
            "❌ Channel name and chat ID are required."
        )

        return

    if not link.startswith("https://"):

        bot.send_message(
            message.chat.id,
            "❌ The channel URL must start with https://"
        )

        return

    # Convert numeric chat IDs to integers.
    if chat_id.lstrip("-").isdigit():
        chat_id = int(chat_id)

    data.setdefault("channels", []).append({
        "name": name,
        "chat_id": chat_id,
        "link": link,
        "emoji_id": emoji_id
    })

    save_data()

    bot.send_message(
        message.chat.id,
        f"✅ Channel added: {html.escape(name)}",
        parse_mode="HTML"
    )


# =========================================================
# ADD ADMIN
# =========================================================

def process_add_admin(message):

    if not message.text:
        return

    try:

        admin_id = int(message.text.strip())

        admins = data.setdefault(
            "admins",
            [SUPER_ADMIN_ID]
        )

        if admin_id in admins:

            bot.send_message(
                message.chat.id,
                "⚠️ This user is already an admin."
            )

            return

        if len(admins) >= 20:

            bot.send_message(
                message.chat.id,
                "❌ Maximum admin limit reached."
            )

            return

        admins.append(admin_id)

        save_data()

        bot.send_message(
            message.chat.id,
            "✅ Admin added successfully."
        )

    except ValueError:

        bot.send_message(
            message.chat.id,
            "❌ Send a numeric Telegram ID."
        )


# =========================================================
# REMOVE ADMIN
# =========================================================

def process_remove_admin(message):

    if not message.text:
        return

    try:

        admin_id = int(message.text.strip())

        if admin_id == SUPER_ADMIN_ID:

            bot.send_message(
                message.chat.id,
                "❌ Main admin cannot be removed."
            )

            return

        if admin_id not in data.get("admins", []):

            bot.send_message(
                message.chat.id,
                "❌ Admin not found."
            )

            return

        data["admins"].remove(admin_id)

        save_data()

        bot.send_message(
            message.chat.id,
            "✅ Admin removed successfully."
        )

    except ValueError:

        bot.send_message(
            message.chat.id,
            "❌ Send a numeric Telegram ID."
        )


# =========================================================
# BROADCAST
# =========================================================

def process_broadcast(message):

    if not message.text:
        return

    sent = 0

    failed = 0

    for user_id in list(data.get("users", [])):

        try:

            bot.send_message(
                user_id,
                message.text
            )

            sent += 1

            time.sleep(0.05)

        except Exception:

            failed += 1

            logger.warning(
                "Broadcast failed for user %s",
                user_id
            )

    bot.send_message(
        message.chat.id,

        "📢 <b>BROADCAST COMPLETE</b>\n\n"
        f"✅ Sent: {sent}\n"
        f"❌ Failed: {failed}",

        parse_mode="HTML"
    )


# =========================================================
# RUN BOT
# =========================================================

if __name__ == "__main__":

    if (
        not BOT_TOKEN
        or BOT_TOKEN == "PASTE_YOUR_NEW_BOT_TOKEN_HERE"
    ):

        raise SystemExit(
            "ERROR: Please set your new Telegram bot token."
        )

    print("===================================")
    print(" PREMIUM TELEGRAM BOT STARTING")
    print("===================================")

    try:

        bot.remove_webhook()

        bot.infinity_polling(
            skip_pending=True,
            timeout=30,
            long_polling_timeout=30
        )

    except KeyboardInterrupt:

        print("Bot stopped.")

    except Exception:

        logger.exception("Bot stopped due to an error")

        raise