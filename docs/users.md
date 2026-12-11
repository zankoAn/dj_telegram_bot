# User model

`dj_telegram_bot` stores every Telegram user who writes to your bot. It is used for [steps](handlers.md#steps), blocking users, and admin checks.

The Telegram user lives in **its own table**, separate from Django's `AUTH_USER_MODEL`.

## Three ways to use it

| You want | Do this |
| --- | --- |
| Just a working bot | [Nothing](#default-model). The built-in `TelegramUser` is used |
| Extra fields (balance, phone, ...) | [Inherit `AbstractTelegramUser`](#your-own-model) |
| One table with Django's `User`, with or without extra fields | [Inherit both](#combine-with-djangos-user) |

## Fields

| Field | Type | Used by the library for |
| --- | --- | --- |
| `user_id` | `BigIntegerField`, unique | the Telegram user id; finding and creating the user |
| `step` | `CharField(max_length=30)`, default `"home"` | [steps](handlers.md#steps), `ctx.user_step`, `ctx.set_step()` |
| `tg_is_active` | `BooleanField`, default `True` | `is_user_block()`: `False` means the user is blocked |
| `is_admin` | `BooleanField`, default `False` | `@admin_required`, and admins skip maintenance mode in `is_update_mode()` |
| `tg_username` | `CharField(max_length=64)` | information only |
| `tg_first_name` | `CharField(max_length=255)` | information only |
| `tg_last_name` | `CharField(max_length=255)` | information only |

!!! note
    `is_admin` belongs to the bot. It has nothing to do with Django's `is_staff` or `is_superuser`, and it does not give access to the Django admin site. You can tick it for any user in the Django admin.

!!! note
    `tg_is_active` is only checked if you register `is_user_block()` as a [before handler](before-handlers.md). Without it, blocked users are not stopped.

## When users are created

By default, users are created only in **private chats**, the first time someone writes to the bot. Everywhere else (groups, channels, inline messages) the bot only looks the user up, so `ctx.user_obj` is `None` for anyone who has not started the bot.

Use `ctx.has_started_bot` to check whether the user exists.

## Using the user

| Member | What it is |
| --- | --- |
| `ctx.user` | the Telegram `User` who sent the update |
| `ctx.user_id` | its id (`0` if the update has no user) |
| `ctx.user_obj` | your Telegram user model instance, or `None` if there is none |
| `ctx.has_started_bot` | `True` if the user exists |
| `ctx.user_step` | the current step (`"home"` by default), or `""` if there is no user |
| `ctx.set_step(step)` | save a new `step` (raises `LookupError` if there is no user) |

## Default model

Nothing to configure. The bot uses the built-in `TelegramUser` and creates users for you.

## Your own model

Need extra fields (a balance, a phone number, a referral)? Inherit from `AbstractTelegramUser` in your app and point `USER_MODEL` at it:

```python title="shop/models.py"
from django.db import models
from dj_telegram_bot.contrib.models import AbstractTelegramUser

class BotUser(AbstractTelegramUser):
    balance = models.IntegerField(default=0)
    phone = models.CharField(max_length=20, blank=True)
```

```python title="settings.py"
DJ_TELEGRAM_BOT = {
    "BOT_TOKEN": "123:ABC",
    "USER_MODEL": "shop.BotUser",  # "app_label.ModelName"
}
```

Then run `makemigrations` and `migrate` for your app.

Everything works as before, and `ctx.user_obj` is now a `BotUser`:

```python
user = ctx.user_obj
user.balance
user.is_admin
```

## Combine with Django's `User`

Want one table: your site `User` that is also the Telegram user? Inherit from both. Extra fields are optional, add them if you need them:

```python title="account/models.py"
from django.contrib.auth.models import AbstractUser
from dj_telegram_bot.contrib.models import AbstractTelegramUser

class User(AbstractUser, AbstractTelegramUser):
    balance = models.IntegerField(default=0)  # optional

    @classmethod
    def get_or_create_telegram_user(cls, tg_user):
        obj, created = cls.objects.get_or_create(
            user_id=tg_user.id,
            defaults={
                "username": str(tg_user.id),
                "tg_username": tg_user.username or "",
                "tg_first_name": tg_user.first_name or "",
                "tg_last_name": tg_user.last_name or "",
            },
        )
        if created:
            obj.set_unusable_password()
            obj.save(update_fields=["password"])

        return obj
```

```python title="settings.py"
AUTH_USER_MODEL = "account.User"

DJ_TELEGRAM_BOT = {
    "BOT_TOKEN": "123:ABC",
    "USER_MODEL": "account.User",
}
```

The two classes share no field names (the bot's fields are `user_id`, `step`, `is_admin` and `tg_*`), so they do not clash. The override is needed because `AbstractUser` has a required, unique `username` and a `password`, which the default method does not fill. The Telegram id is a safe `username`: it is unique.


## Customizing creation

Override `get_or_create_telegram_user()` on your model. It receives the Telegram `User` and must return a model instance.

```python title="shop/models.py"
class BotUser(AbstractTelegramUser):
    referred_by = models.BigIntegerField(null=True, blank=True)

    @classmethod
    def get_or_create_telegram_user(cls, tg_user):
        obj, created = cls.objects.get_or_create(
            user_id=tg_user.id,
            defaults={
                "tg_username": tg_user.username or "",
                "tg_first_name": tg_user.first_name or "",
                "tg_last_name": tg_user.last_name or "",
            },
        )
        if created:
            ...  # welcome bonus, analytics, ...

        return obj
```

## Guards on your own fields

`@admin_required` checks `is_admin`. To guard a handler with any other boolean field on your model, use `@user_flag_required`. Put it under the route decorator:

```python title="bot_handlers/vip.py"
from dj_telegram_bot.core.guards import user_flag_required
from dj_telegram_bot.core.handlers import command_handler

@command_handler("vip")
@user_flag_required("is_premium")
def vip(ctx):
    ctx.bot.send_message(chat_id=ctx.chat_id, text="Welcome to the VIP area")
```

The handler runs only when `ctx.user_obj.is_premium` is true. Everyone else is ignored silently. The name must match a field on your model exactly.

See [Access control](access-control.md).