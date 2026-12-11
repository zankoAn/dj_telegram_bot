# Configuration

## Settings

All settings live in one dict, `DJ_TELEGRAM_BOT`, in your `settings.py`:

```python title="settings.py"
DJ_TELEGRAM_BOT = {
    "BOT_TOKEN": "123:ABC",
    "WEBHOOK_URL": "https://api.telegram.org",  # optional
    "PROXY_SOCKS": None,  # optional
    "USER_MODEL": "contrib.TelegramUser",  # optional
}
```

| Key | Required | Description |
| --- | --- | --- |
| `BOT_TOKEN` | Yes | Bot token from BotFather. |
| `WEBHOOK_URL` | No | Base URL of the Bot API: `https://api.telegram.org` (default) or your local Bot API server. |
| `PROXY_SOCKS` | No | SOCKS5 proxy as `IP:PORT`, used for every request to the Bot API. |
| `USER_MODEL` | No | The model that stores Telegram users, as `"app_label.ModelName"`. Defaults to the built-in `contrib.TelegramUser`. See [User model](users.md#your-own-model). |

!!! note
    The client is created lazily on the first update. A missing `BOT_TOKEN` raises `ImproperlyConfigured` at that point.

## Proxy

You can configure a SOCKS5 proxy for your bot requests, including optional authentication credentials.

```python title="settings.py"
DJ_TELEGRAM_BOT = {
    "BOT_TOKEN": "123:ABC",
    # Format: username:password@host:port
    "PROXY_SOCKS": "127.0.0.1:1080",
}
```

Requests go through `socks5h://PROXY_SOCKS`.

## Cache

The Django cache is used for:

- the sponsor membership check (60 seconds per user and channel)
- the maintenance-mode status (60 seconds)

!!! tip
    If you run several processes, use a shared cache backend (Redis, Memcached), otherwise each process keeps its own copy.

## Logging

All logs use the `dj_telegram_bot` logger namespace. The webhook view logs every incoming update at `INFO` and every unhandled exception at `ERROR`.


```python title="settings.py"
LOGGING = {
    "version": 1,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"dj_telegram_bot": {"handlers": ["console"], "level": "INFO"}},
}
```

## Defaults of the send methods

- `parse_mode` defaults to `"html"` on **almost all** methods that accept it.
- Link previews are **disabled** by default in `send_message`. Pass `link_preview_options=LinkPreviewOptions(is_disabled=False)` to enable them.