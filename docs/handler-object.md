# Handler object

This page is a reference. You do not need to read it top to bottom: come here when you want to know what `ctx` (in a function handler) or `self` (in a class handler) can do.

## On every handler

| Member | Description |
| --- | --- |
| `bot` | the [Telegram client](bot-api.md) |
| `update` | the raw `Update` |
| `text` | message or `channel_post` text/caption (`""` if none) |
| `message` | the `Message` (for a callback query with a message, that message; otherwise `update.message` or `None`) |
| `callback_query`, `inline_query`, `chosen` | the matching part of the update (`callback_query` and `inline_query` are cast from `update`; `chosen` is `update.chosen_inline_result` or `None`) |
| `query` | the inline query text (`""` if none) |
| `inline_message_id` | set for buttons on inline messages, otherwise `None` |
| `chat`, `chat_id` | where to answer (`chat` may be `None` or a user object for inline updates/callbacks; `chat_id` is `0` if there is no `chat`) |
| `user`, `user_id` | the Telegram `User` who sent the update (`None` and `0` for channel posts) |
| `sender_chat` | `channel_post.sender_chat or channel_post.chat` for channel posts, `message.sender_chat` for messages, or `None` |
| `sender` | `sender_chat` if present, otherwise `user` |
| `is_private()`, `is_group()`, `is_inline_callback()` | where the update came from |
| `has_joined_channel(chat_id, user_id)` | membership check (`status != "left"` via `get_chat_member`) |
| `is_update_mode()`, `is_user_block(notify_user=False)` | the [built-in checks](before-handlers.md) |

!!! note "Groups, channels and inline updates"
    For channel posts there is no `user`: use `sender` or `sender_chat`. For buttons on inline messages `chat` is `callback_query.from_user`, because the real chat is unknown.

!!! info "`is_private()`"
    `is_private()` is `True` only when `chat.type == "private"` (or `inline_query.chat_type == "private"` when `inline_query.from_user` is present). For inline callbacks (`is_inline_callback()` is `True`) it is always `False`, because the real location is unknown.

## The database user

See [User model](users.md) for setup and custom user models.

| Member | Description |
| --- | --- |
| `user_obj` | cached DB user instance (`TelegramUser` or your `USER_MODEL`), or `None` if there is no `user` |
| `has_started_bot` | `True` if `user_obj` is not `None`, otherwise `False` |
| `user_step` | current `step` on `user_obj` (`"home"` by default on `AbstractTelegramUser`), or `""` if `user_obj` is `None` |
| `set_step(step)` | save a new `step` (raises `LookupError` if there is no user) |


## Per update type

These also exist on `UpdateHandler`.

| Member | Class | Description |
| --- | --- | --- |
| `command` | `CommandHandler` | `text.lstrip("/")` if `text` starts with `/`, otherwise `""` |
| `callback_data` | `CallBackQueryHandler` | `str(callback_query.data)` if `callback_query` exists, otherwise `""` |
| `result_id` | `ChosenInlineResultHandler` | `chosen.result_id` if `chosen` exists, otherwise `""` |
| `chosen_query` | `ChosenInlineResultHandler` | `chosen.query` if `chosen` exists, otherwise `""` |