"""
WinPilot — удалённое управление Windows 11 через Telegram
Запуск: python winpilot.py
"""

import asyncio
import logging
from telegram import Update, BotCommand
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from config import BOT_TOKEN, ADMIN_ID, PASSWORD
from auth import auth_manager
from modules.system import cmd_status, cmd_wifi
from modules.screen import cmd_screenshot
from modules.apps import cmd_apps, cmd_run, cmd_close, cmd_process
from modules.browser import cmd_browsers, cmd_tabs, cmd_tab, cmd_closetab, cmd_browserwindows, cmd_open
from modules.power import cmd_lock, cmd_sleep, cmd_hibernate, cmd_restart, cmd_shutdown, cmd_wake
from modules.camera import cmd_cam, cmd_camvideo

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
    handlers=[
        logging.FileHandler("winpilot.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger("WinPilot")


def is_admin(update: Update) -> bool:
    return update.effective_user.id == ADMIN_ID


def is_authed(user_id: int) -> bool:
    return auth_manager.is_authed(user_id)


def require_auth(func):
    """Декоратор: требует авторизацию перед выполнением команды."""
    async def wrapper(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        uid = update.effective_user.id
        if not is_admin(update):
            await update.message.reply_text("⛔ Нет доступа.")
            log.warning(f"Чужой запрос от ID {uid}")
            return
        if not is_authed(uid):
            await update.message.reply_text(
                "🔐 Нужна авторизация.\n"
                "Введите: /auth <пароль>"
            )
            return
        await func(update, ctx)
    wrapper.__name__ = func.__name__
    return wrapper



async def cmd_auth(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not is_admin(update):
        await update.message.reply_text("⛔ Нет доступа.")
        return

    args = ctx.args
    if not args:
        await update.message.reply_text("Использование: /auth <пароль>")
        return

    if args[0] == PASSWORD:
        auth_manager.authorize(uid)
        await update.message.reply_text(
            "✅ Авторизация успешна!\n"
            "Сессия активна 30 минут.\n\n"
            "📋 /help — список команд"
        )
        log.info(f"Авторизован пользователь {uid}")
    else:
        await update.message.reply_text("❌ Неверный пароль.")
        log.warning(f"Неверный пароль от {uid}")


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    text = (
        "🖥 *WinPilot* — команды\n\n"
        "*Система*\n"
        "`/status` — CPU, RAM, диск, аптайм\n"
        "`/wifi` — интернет и пинг\n\n"
        "*Экран*\n"
        "`/screenshot` — скриншот активного монитора\n"
        "`/screenshot all` — все мониторы\n\n"
        "*Приложения*\n"
        "`/apps` — список запущенных\n"
        "`/run <имя>` — запустить\n"
        "`/close <имя>` — закрыть\n"
        "`/process <имя>` — инфо о процессе\n\n"
        "*Браузер*\n"
        "`/browsers` — установленные браузеры\n"
        "`/tabs` — список вкладок\n"
        "`/tab <N>` — переключить вкладку\n"
        "`/closetab <N>` — закрыть вкладку\n"
        "`/browserwindows` — окна браузеров\n"
        "`/open <url>` — открыть сайт\n\n"
        "*Питание*\n"
        "`/lock` — заблокировать\n"
        "`/sleep` — сон\n"
        "`/hibernate` — гибернация\n"
        "`/restart` — перезагрузка\n"
        "`/shutdown` — выключение\n"
        "`/wake <mac>` — Wake-on-LAN\n\n"
        "*Авторизация*\n"
        "`/auth <пароль>` — войти (сессия 30 мин)"
    )
    await update.message.reply_text(text, parse_mode="Markdown")



@require_auth
async def h_status(u, c): await cmd_status(u, c)

@require_auth
async def h_wifi(u, c): await cmd_wifi(u, c)

@require_auth
async def h_screenshot(u, c): await cmd_screenshot(u, c)

@require_auth
async def h_apps(u, c): await cmd_apps(u, c)

@require_auth
async def h_run(u, c): await cmd_run(u, c)

@require_auth
async def h_close(u, c): await cmd_close(u, c)

@require_auth
async def h_process(u, c): await cmd_process(u, c)

@require_auth
async def h_browsers(u, c): await cmd_browsers(u, c)

@require_auth
async def h_tabs(u, c): await cmd_tabs(u, c)

@require_auth
async def h_tab(u, c): await cmd_tab(u, c)

@require_auth
async def h_closetab(u, c): await cmd_closetab(u, c)

@require_auth
async def h_browserwindows(u, c): await cmd_browserwindows(u, c)

@require_auth
async def h_open(u, c): await cmd_open(u, c)

@require_auth
async def h_lock(u, c): await cmd_lock(u, c)

@require_auth
async def h_sleep(u, c): await cmd_sleep(u, c)

@require_auth
async def h_hibernate(u, c): await cmd_hibernate(u, c)

@require_auth
async def h_restart(u, c): await cmd_restart(u, c)

@require_auth
async def h_shutdown(u, c): await cmd_shutdown(u, c)

@require_auth
async def h_wake(u, c): await cmd_wake(u, c)

@require_auth
async def h_cam(u, c): await cmd_cam(u, c)

@require_auth
async def h_camvideo(u, c): await cmd_camvideo(u, c)



async def post_init(app: Application):
    commands = [
        BotCommand("auth", "Авторизация"),
        BotCommand("help", "Список команд"),
        BotCommand("status", "Система"),
        BotCommand("wifi", "Интернет"),
        BotCommand("screenshot", "Скриншот"),
        BotCommand("apps", "Приложения"),
        BotCommand("run", "Запустить приложение"),
        BotCommand("close", "Закрыть приложение"),
        BotCommand("process", "Инфо о процессе"),
        BotCommand("browsers", "Браузеры"),
        BotCommand("tabs", "Вкладки"),
        BotCommand("tab", "Переключить вкладку"),
        BotCommand("closetab", "Закрыть вкладку"),
        BotCommand("browserwindows", "Окна браузеров"),
        BotCommand("open", "Открыть URL"),
        BotCommand("lock", "Заблокировать ПК"),
        BotCommand("sleep", "Сон"),
        BotCommand("hibernate", "Гибернация"),
        BotCommand("restart", "Перезагрузка"),
        BotCommand("shutdown", "Выключение"),
        BotCommand("wake", "Wake-on-LAN"),
        BotCommand("cam", "Снимок с камеры"),
        BotCommand("camvideo", "Видео с камеры"),
    ]
    await app.bot.set_my_commands(commands)
    log.info("✅ WinPilot запущен")


def main():
    from telegram.request import HTTPXRequest
    request = HTTPXRequest(
        connection_pool_size=8,
        connect_timeout=60,
        read_timeout=60,
        write_timeout=60,
        media_write_timeout=120,
    )
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .request(request)
        .post_init(post_init)
        .build()
    )

    handlers = [
        ("auth", cmd_auth),
        ("help", cmd_help),
        ("status", h_status),
        ("wifi", h_wifi),
        ("screenshot", h_screenshot),
        ("apps", h_apps),
        ("run", h_run),
        ("close", h_close),
        ("process", h_process),
        ("browsers", h_browsers),
        ("tabs", h_tabs),
        ("tab", h_tab),
        ("closetab", h_closetab),
        ("browserwindows", h_browserwindows),
        ("open", h_open),
        ("lock", h_lock),
        ("sleep", h_sleep),
        ("hibernate", h_hibernate),
        ("restart", h_restart),
        ("shutdown", h_shutdown),
        ("wake", h_wake),
        ("cam", h_cam),
        ("camvideo", h_camvideo),
    ]

    for cmd, handler in handlers:
        app.add_handler(CommandHandler(cmd, handler))

    log.info("Запуск polling...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()