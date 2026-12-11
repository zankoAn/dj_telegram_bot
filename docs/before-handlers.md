# Before handlers

A before handler runs on **every** update, before routing. Return `True` to stop: no route is looked up and no handler runs.

```python title="bot_handlers/access.py"
from dj_telegram_bot.core.handlers import before_handler

@before_handler
def ignore_banned(ctx):
    return ctx.user_id in BANNED_IDS
```

Or as a method of a class:

```python
from dj_telegram_bot.core.handlers import UpdateHandler, before_handler

class Guards(UpdateHandler):
    @before_handler
    def check(self):
        return self.is_user_block()
```

Rules:

- They run in registration order and stop at the first one that returns `True`.
- They run for every update type, even when no route would match.
- `ctx` is an `UpdateHandler`, so every member is available whatever the update type. See [Handler object](handler-object.md).
- The Telegram user is loaded before they run, so `ctx.user_obj` costs nothing extra.
- Returning `False` or `None` lets the update continue.
- Registering the same function twice is ignored.

!!! warning "Errors stop the whole update"
    If a before handler raises, the update is dropped and the error is only logged. Keep them small.

!!! tip "`user_obj` can be `None`"
    `ctx.user_obj` is `None` for someone who never started the bot (see [When users are created](users.md#when-users-are-created)). In a check that must work for everyone, use `ctx.user_id`.

!!! warning "Built-in checks are not automatic"
    The library gives you two checks, `is_update_mode()` and `is_user_block()`, but does **not** run them for you. Register the ones you need, as shown below.

## Maintenance mode

Optional. `ctx.is_update_mode()` returns `True` while the bot is paused and replies with your message. Admins (`is_admin`) are never blocked.

```python title="bot_handlers/access.py"
@before_handler
def maintenance(ctx):
    return ctx.is_update_mode()
```

Turn it on from the admin (**Bot update status**) or from code:

```python
from dj_telegram_bot.contrib.services import BotStatusService

BotStatusService.set_updating(True)
```

!!! note
    The status is cached for 60 seconds, so a change in the admin can take up to a minute to apply.

## Blocked users

Optional. Untick `tg_is_active` for a user in the admin, and `ctx.is_user_block()` returns `True` for them.

```python title="bot_handlers/access.py"
@before_handler
def blocked(ctx):
    return ctx.is_user_block(notify_user=True)
```

With `notify_user=True`, a blocked user in a private chat gets the message with step `block` from the admin ([Messages & keyboards](admin.md)). Without it, they are ignored silently.

To use both checks in one before handler:

```python
@before_handler
def access(ctx):
    return ctx.is_update_mode() or ctx.is_user_block(notify_user=True)
```