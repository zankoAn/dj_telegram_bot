from django.urls import path

from dj_telegram_bot.contrib.views import TelegramWebhookView

app_name = "dj_telegram_bot"
urlpatterns = [
    path("webhook/", TelegramWebhookView.as_view(), name="webhook"),
]
