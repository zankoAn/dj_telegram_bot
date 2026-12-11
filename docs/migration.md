# Migration guide

## 0.2.x → 0.3

0.3 changes how settings and users work. Most bots need three mechanical changes.

!!! tip "The short version"
    Move your settings into `DJ_TELEGRAM_BOT`, replace `TelegramUserMixin` with `AbstractTelegramUser`, and replace `@staff_required` and `@superuser_required` with `@admin_required`.

### 1. Settings

All settings now live in one dict. The separate `BOT_TOKEN`, `WEBHOOK_URL` and `PROXY_SOCKS` settings are no longer read.

=== "Before (0.2)"

    ```python title="settings.py"
    BOT_TOKEN = "123:ABC"
    WEBHOOK_URL = "https://api.telegram.org"
    PROXY_SOCKS = None
    ```

=== "After (0.3)"

    ```python title="settings.py"
    DJ_TELEGRAM_BOT = {
        "BOT_TOKEN": "123:ABC",
        "WEBHOOK_URL": "https://api.telegram.org",  # optional
        "PROXY_SOCKS": None,  # optional
    }
    ```

Only `BOT_TOKEN` is required. A missing token raises `ImproperlyConfigured`. `WEBHOOK_URL` defaults to `https://api.telegram.org`.
### 2. User model

Telegram users now live in their own table, separate from `AUTH_USER_MODEL`. `TelegramUserMixin` is removed. **Pick one option:**

=== "Option 1: Use the built-in model"

    Nothing to add. Remove `TelegramUserMixin` from your `User`, and the bot uses `TelegramUser`. Users start from zero: they are created again when they write to the bot.

=== "Option 2: Keep your current table"

    If your `User` already holds your bot users, keep it and inherit from `AbstractTelegramUser` instead of the mixin:

    ```diff
    - from dj_telegram_bot.contrib.mixins import TelegramUserMixin
    + from dj_telegram_bot.contrib.models import AbstractTelegramUser

    - class User(AbstractUser, TelegramUserMixin):
    + class User(AbstractUser, AbstractTelegramUser):
          ...
    ```

    ```python title="settings.py"
    DJ_TELEGRAM_BOT = {
        "BOT_TOKEN": "123:ABC",
        "USER_MODEL": "account.User",
    }
    ```

    `user_id` and `step` already exist on your table, so `makemigrations` only adds the new columns: `tg_username`, `tg_first_name`, `tg_last_name`, `tg_is_active` and `is_admin`.

    The mixin created users with a `username` and a password. `AbstractTelegramUser` does not, so override `get_or_create_telegram_user()` as shown in [Add it to your existing User](users.md#add-it-to-your-existing-user).

    Then copy your old data into the new columns. For example, in a data migration or the shell:

    ```python
    from django.db.models import F

    User.objects.update(tg_is_active=F("is_active"))
    User.objects.filter(is_superuser=True).update(is_admin=True)
    ```

### 3. Guards

`@staff_required` and `@superuser_required` are replaced by `@admin_required`, which checks `is_admin` on the Telegram user. Tick `is_admin` for your admins in the Django admin.

```diff
- from dj_telegram_bot.core.guards import staff_required
+ from dj_telegram_bot.core.guards import admin_required

  @command_handler("stats")
- @staff_required
+ @admin_required
  def stats(ctx):
      ...
```

### Behavior changes

| Change | Action |
| --- | --- |
| `is_user_block()` reads `tg_is_active` (was `is_active`) | none if you copied the data as above |
| `is_update_mode()` lets `is_admin` users through (was `is_superuser`) | set `is_admin` for the users who should skip maintenance mode |
| No Django user is created for Telegram users: no `username`, no password | none, unless you rely on them; then override creation |
| `ctx.message` can be `None` | check for `None` before using it |
| `ctx.sender` returns the sender chat first when there is one (anonymous admins, messages sent as a channel) | check handlers that use `ctx.sender` |
| `TelegramUserMixin` and `user_model_supported` are removed | use `AbstractTelegramUser` |

### New features worth adopting

- `@user_flag_required("field")`: guard a handler with any boolean field on your user model. See [Access control](access-control.md)
- Your own user model with extra fields, set with `USER_MODEL`. See [User model](users.md)
- The keyboard builder works offline: its CSS, JS and fonts ship with the package

## 0.1.x → 0.2

The routing layer was rewritten. Most bots need only a few mechanical changes.

!!! info
    The "before" examples come from the 0.1.4 README. If you used other 0.1.x APIs, check them against the [Handlers](handlers.md) page.

!!! tip "The short version"
    Replace `@Class.register(...)` with a decorator, import routing from `dj_telegram_bot.core.handlers`, and register [`@before_handler`](before-handlers.md) checks if you used maintenance mode or blocked users.

### 1. Handlers: `register` → decorators

`HandlerRegistry` was replaced by a `Router`, and `CommandHandler.register(...)` no longer exists. Use decorators directly on your handler methods.

=== "Before (0.1.x)"

    ```python
    from dj_telegram_bot.core.handlers import CommandHandler

    class StartHandler(CommandHandler):
        @CommandHandler.register("start")
        def start(self):
            self.bot.send_message(chat_id=self.chat_id, text="Hello!")
    ```

=== "After (0.2)"

    ```python
    from dj_telegram_bot.core.handlers import CommandHandler, command_handler

    class StartHandler(CommandHandler):
        @command_handler("start")
        def start(self):
            self.bot.send_message(chat_id=self.chat_id, text="Hello!")
    ```

| Update | Decorator |
| --- | --- |
| command | `@command_handler` |
| message | `@message_handler`, `@message_step_handler` |
| callback | `@callback_handler`, `@callback_step_handler` |
| inline query | `@inline_handler` |
| chosen inline result | `@chosen_handler` |

### 2. Imports

Handler classes, every route decorator and `before_handler` are imported from one module, `dj_telegram_bot.core.handlers`:

```python
from dj_telegram_bot.core.handlers import (
    UpdateHandler,
    before_handler,
    command_handler,
    message_handler,
    callback_handler,
)
```

The routing code lives in `core/routing.py`, but that module is internal. Don't import from it.

`sponsor_required` moved from `contrib.decorators` to `core.guards`:

```diff
- from dj_telegram_bot.contrib.decorators import sponsor_required
+ from dj_telegram_bot.core.guards import sponsor_required
```

### 3. Maintenance mode and user blocking are optional

In 0.1.x these checks ran automatically. Now you register them as [before handlers](before-handlers.md). To keep the old behavior, including the reply to blocked users:

```python
from dj_telegram_bot.core.handlers import before_handler

@before_handler
def check_user_and_bot_status(ctx):
    return ctx.is_update_mode() or ctx.is_user_block(notify_user=True)
```

Without these, blocked users and maintenance mode have **no effect**.

### 4. Sponsor confirmation button

Handle the `sponsor_required` callback, see [Access control](access-control.md#3-handle-the-confirmation-button).

### Behavior changes

| Change | Action |
| --- | --- |
| Maintenance mode applies to private chats only | none, unless you relied on it in groups |
| `is_user_block()` stays silent unless you pass `notify_user=True` | pass it to keep the reply |
| Blocked users are ignored in every chat type, not just private | none |
| Database users are created only in private chats. In groups and inline mode they are only looked up, and there is no `typing` chat action | none; `ctx.user_obj` can now be `None`, so check `ctx.has_started_bot` |
| `ctx.user` is `None` for channel posts (it used to be the channel) | use `ctx.sender` |
| `ChosenInlineResultHandler.query` is now `chosen_query`. `query` is the inline query text | rename the attribute |
| `SponsorGuard.enforce()` is now `ensure_joined()`; `enforce` still works | none |
| The sponsor check is skipped in groups and for channel posts | none, unless you relied on it in groups |
| New users get their Telegram id as password. In 0.1.x it was unusable | set a real password before giving them `is_staff`, or override `get_or_create_telegram_user()` |
| Link previews are disabled by default in `send_message` | pass `link_preview_options=LinkPreviewOptions(is_disabled=False)` to restore |
| `AUTH_USER_MODEL` is optional; the startup check for `TelegramUserMixin` is gone | none |
| In methods that take `business_connection_id`, it is no longer the first parameter. `edit_message_text` now takes `chat_id`, `message_id`, `text` in that order | pass arguments by keyword; a positional call can silently send the wrong value |
| Telegram types follow the newer Bot API, so some fields changed or were added | re-run your type checker |

### New features worth adopting

- [`UpdateHandler`](handlers.md#class-handlers) as the one class to inherit from, and one import path for routing: `dj_telegram_bot.core.handlers`
- [`@before_handler`](before-handlers.md) for your own pre-routing checks, including [a channel membership check for every update](before-handlers.md#channel-membership-for-every-update)
- Your own user model, and `get_or_create_telegram_user()` to customize creation
- `ctx.has_started_bot` and `ctx.sender`
- [`@staff_required` and `@superuser_required`](access-control.md)
- [Step handlers](handlers.md#steps) and `ctx.set_step()`
- [Channel posts and chosen inline results](handlers.md#pick-a-decorator)
- Wildcard `priority`