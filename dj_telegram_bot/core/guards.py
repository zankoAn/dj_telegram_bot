from functools import wraps

from django.core.cache import cache

from dj_telegram_bot.contrib.services import ChannelSponsorService, MessageService
from dj_telegram_bot.core.handlers import BaseHandler
from dj_telegram_bot.core.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQueryResultArticle,
    InputTextMessageContent,
)


class SponsorGuard:
    SPONSOR_CACHE_KEY = "sponsor_joined:{}:{}"
    SPONSOR_CACHE_TTL = 60  # 1m
    DEFAULT_CALLBACK_DATA = "sponsor_required"

    # keys (step in the database)
    SUBMIT_TEXT_KEY = "sponsor-submit-text"
    PROMPT_TEXT_KEY = "sponsor-prompt-text"
    ERROR_TEXT_KEY = "sponsor-join-error"

    # fallback texts
    DEFAULT_SUBMIT_TEXT = "Confirm membership ✅"
    DEFAULT_PROMPT_TEXT = "To use the bot, please join the channels below."
    DEFAULT_ERROR_TEXT = "Please join the sponsor channels first, then try again."

    def __init__(self, handler: "BaseHandler", on_inline=None, on_callback=None):
        self.h = handler
        self.custom_inline = on_inline
        self.custom_callback = on_callback

    @staticmethod
    def _db_text(key: str, default: str) -> str:
        msg = MessageService.get_msg_by_step(key)
        return msg.text if msg and msg.text else default

    def get_not_joined(self, use_cache: bool = True) -> list:
        not_joined = []
        for channel in ChannelSponsorService.get_active_channels():
            cache_key = self.SPONSOR_CACHE_KEY.format(self.h.user_id, channel.chat_id)

            if use_cache and cache.get(cache_key):
                continue

            if self.h.has_joined_channel(channel.chat_id, self.h.user_id):
                cache.set(cache_key, True, self.SPONSOR_CACHE_TTL)
            else:
                cache.delete(cache_key)
                not_joined.append(channel)

        return not_joined

    def build_markup(self, channels) -> InlineKeyboardMarkup:
        rows = [[InlineKeyboardButton(text=ch.name, url=ch.link)] for ch in channels]
        submit_text = self._db_text(self.SUBMIT_TEXT_KEY, self.DEFAULT_SUBMIT_TEXT)
        rows.append(
            [
                InlineKeyboardButton(
                    text=submit_text,
                    callback_data=self.DEFAULT_CALLBACK_DATA,
                    style="success",
                )
            ]
        )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    def is_exempt(self) -> bool:
        """No sponsor check for updates with no real user, or inside groups."""
        h = self.h
        if h.update.channel_post:
            return True

        # inline updates have no real chat: always check them
        if h.inline_query or h.is_inline_callback():
            return False

        return h.is_group()

    def ensure_joined(self, use_cache: bool = True) -> bool:
        if self.is_exempt():
            return True

        not_joined = self.get_not_joined(use_cache)
        if not_joined:
            self.send_prompt(not_joined)
            return False

        return True

    def send_prompt(self, channels) -> None:
        h = self.h
        if h.inline_query:
            return self.on_inline(channels)

        if h.callback_query and not h.chat_id:
            return self.on_inline_message_callback(channels)

        text = self._db_text(self.PROMPT_TEXT_KEY, self.DEFAULT_PROMPT_TEXT)
        h.bot.send_message(
            chat_id=h.chat_id,
            text=text,
            reply_markup=self.build_markup(channels),
        )

    def on_inline_message_callback(self, channels) -> None:
        if self.custom_callback:
            return self.custom_callback(self.h, channels)

        text = self._db_text(self.ERROR_TEXT_KEY, self.DEFAULT_ERROR_TEXT)
        self.h.bot.answer_callback_query(
            callback_query_id=self.h.callback_query.id, text=text, show_alert=True
        )

    def on_inline(self, channels) -> None:
        """Override or set handler.on_sponsor_inline to customize the inline answer."""
        if self.custom_inline:
            return self.custom_inline(self.h, channels)

        text = self._db_text(self.ERROR_TEXT_KEY, self.DEFAULT_ERROR_TEXT)
        article = InlineQueryResultArticle(
            id="sponsor-not-joined",
            title=text,
            input_message_content=InputTextMessageContent(message_text=text),
        )
        self.h.bot.answer_inline_query(
            inline_query_id=self.h.inline_query.id,
            results=[article],
            cache_time=0,
            is_personal=True,
        )

    enforce = ensure_joined  # backward compatibility


def sponsor_required(func=None, *, on_inline=None, on_callback=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(self: "BaseHandler", *args, **kwargs):
            guard = SponsorGuard(self, on_inline=on_inline, on_callback=on_callback)
            if not guard.ensure_joined():
                return False

            return fn(self, *args, **kwargs)

        return wrapper

    return decorator(func) if func is not None else decorator


def _user_flag_required(flag: str):
    """Build a decorator that runs the handler only if the DB user has `flag` truthy."""

    def decorator(func):
        @wraps(func)
        def wrapper(self: "BaseHandler", *args, **kwargs):
            try:
                user = self.user_obj
            except LookupError:
                return False

            if not getattr(user, flag, False):
                return False

            return func(self, *args, **kwargs)

        return wrapper

    return decorator


staff_required = _user_flag_required("is_staff")
superuser_required = _user_flag_required("is_superuser")
