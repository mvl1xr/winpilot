import logging
from telegram import BotCommand, Update
from telegram.error import InvalidToken
from telegram.ext import Application, CommandHandler, ContextTypes

from modules.atexit_handler import get_lock_on_exit, install_exit_lock_handlers, set_lock_on_exit
from modules.auth import auth_manager
from modules.config import ADMIN_ID, BOT_TOKEN, PASSWORD, SESSION_TIMEOUT
from modules.apps import cmd_apps, cmd_close, cmd_process, cmd_run
from modules.browser import cmd_browsers, cmd_browserwindows, cmd_closetab, cmd_open, cmd_tab, cmd_tabs
from modules.camera import cmd_cam, cmd_camvideo
from modules.microphone import cmd_micro
from modules.power import cmd_hibernate, cmd_lock, cmd_restart, cmd_shutdown, cmd_sleep, cmd_unlock, cmd_unsleep, cmd_wake
from modules.screen import cmd_screenshot, cmd_video
from modules.system import cmd_status, cmd_wifi

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
    handlers=[
        logging.FileHandler("winpilot.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("WinPilot")


def is_admin(update: Update) -> bool:
    return bool(update.effective_user and update.effective_user.id == ADMIN_ID)


def is_authed(user_id: int) -> bool:
    return auth_manager.is_authed(user_id)


def require_auth(func):
    async def wrapper(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not update.effective_user or not update.message:
            return

        uid = update.effective_user.id
        if not is_admin(update):
            await update.message.reply_text("⛔ Нет доступа.")
            log.warning("Чужой запрос от ID %s", uid)
            return

        if not is_authed(uid):
            await update.message.reply_text("🔐 Нужна авторизация.\nВведите: /auth <пароль>")
            return

        await func(update, ctx)
        auth_manager.refresh(uid)

    wrapper.__name__ = func.__name__
    return wrapper


async def cmd_auth(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or not update.message:
        return

    uid = update.effective_user.id
    if not is_admin(update):
        await update.message.reply_text("⛔ Нет доступа.")
        return

    if not PASSWORD:
        await update.message.reply_text("❌ В .env не задан WINPILOT_PASSWORD или PASSWORD.")
        return

    if not ctx.args:
        await update.message.reply_text("Использование: /auth <пароль>")
        return

    if ctx.args[0] == PASSWORD:
        auth_manager.authorize(uid)
        minutes = max(1, SESSION_TIMEOUT // 60)
        await update.message.reply_text(
            f"✅ Авторизация успешна.\nСессия активна {minutes} мин.\n\n📋 /help — список команд"
        )
        log.info("Авторизован пользователь %s", uid)
    else:
        await update.message.reply_text("❌ Неверный пароль.")
        log.warning("Неверный пароль от %s", uid)


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message or not is_admin(update):
        return

    text = (
        "🖥 *WinPilot* — команды\n\n"
        "*Система*\n"
        "`/status` — CPU, RAM, диск, аптайм\n"
        "`/wifi` — интернет и пинг\n\n"
        "*Экран*\n"
        "`/screenshot` — скриншот активного экрана\n"
        "`/screenshot all` — скриншоты всех мониторов\n"
        "`/video [сек]` — запись видео экрана\n\n"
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
        "`/lock` — перейти на экран входа\n"
        "`/unlock` — попытаться разблокировать\n"
        "`/pilot on|off` — автоблокировка при выходе\n"
        "`/sleep on|off` — сон или Wake-on-LAN\n"
        "`/unsleep [mac]` — Wake-on-LAN\n"
        "`/hibernate` — гибернация\n"
        "`/restart` — перезагрузка\n"
        "`/shutdown` — выключение\n"
        "`/wake [mac]` — Wake-on-LAN\n\n"
        "*Камера и микрофон*\n"
        "`/cam` — снимок с камеры\n"
        "`/camvideo [сек]` — видео с камеры\n"
        "`/micro on|off|status` — микрофон\n\n"
        "*Авторизация*\n"
        "`/auth <пароль>` — войти"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


@require_auth
async def h_status(u, c):
    await cmd_status(u, c)


@require_auth
async def h_wifi(u, c):
    await cmd_wifi(u, c)


@require_auth
async def h_screenshot(u, c):
    await cmd_screenshot(u, c)


@require_auth
async def h_video(u, c):
    await cmd_video(u, c)


@require_auth
async def h_apps(u, c):
    await cmd_apps(u, c)


@require_auth
async def h_run(u, c):
    await cmd_run(u, c)


@require_auth
async def h_close(u, c):
    await cmd_close(u, c)


@require_auth
async def h_process(u, c):
    await cmd_process(u, c)


@require_auth
async def h_browsers(u, c):
    await cmd_browsers(u, c)


@require_auth
async def h_tabs(u, c):
    await cmd_tabs(u, c)


@require_auth
async def h_tab(u, c):
    await cmd_tab(u, c)


@require_auth
async def h_closetab(u, c):
    await cmd_closetab(u, c)


@require_auth
async def h_browserwindows(u, c):
    await cmd_browserwindows(u, c)


@require_auth
async def h_open(u, c):
    await cmd_open(u, c)


@require_auth
async def h_lock(u, c):
    await cmd_lock(u, c)


@require_auth
async def h_unlock(u, c):
    await cmd_unlock(u, c)


@require_auth
async def h_pilot(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    if not ctx.args:
        state = "включена" if get_lock_on_exit() else "выключена"
        await update.message.reply_text(f"🛡 Автоблокировка при выходе: {state}.")
        return

    action = ctx.args[0].lower()
    if action == "on":
        set_lock_on_exit(True)
        await update.message.reply_text("🛡 Автоблокировка при выходе включена.")
    elif action == "off":
        set_lock_on_exit(False)
        await update.message.reply_text("🛡 Автоблокировка при выходе выключена.")
    else:
        await update.message.reply_text("Использование: /pilot on или /pilot off")


@require_auth
async def h_sleep(u, c):
    await cmd_sleep(u, c)


@require_auth
async def h_unsleep(u, c):
    await cmd_unsleep(u, c)


@require_auth
async def h_hibernate(u, c):
    await cmd_hibernate(u, c)


@require_auth
async def h_restart(u, c):
    await cmd_restart(u, c)


@require_auth
async def h_shutdown(u, c):
    await cmd_shutdown(u, c)


@require_auth
async def h_wake(u, c):
    await cmd_wake(u, c)


@require_auth
async def h_cam(u, c):
    await cmd_cam(u, c)


@require_auth
async def h_camvideo(u, c):
    await cmd_camvideo(u, c)


@require_auth
async def h_micro(u, c):
    await cmd_micro(u, c)


async def post_init(app: Application):
    commands = [
        BotCommand("auth", "Авторизация"),
        BotCommand("help", "Список команд"),
        BotCommand("status", "Система"),
        BotCommand("wifi", "Интернет"),
        BotCommand("screenshot", "Скриншот"),
        BotCommand("video", "Видео экрана"),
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
        BotCommand("lock", "Экран входа Windows"),
        BotCommand("unlock", "Разблокировка"),
        BotCommand("pilot", "Автоблокировка при выходе"),
        BotCommand("sleep", "Сон"),
        BotCommand("unsleep", "Wake-on-LAN"),
        BotCommand("hibernate", "Гибернация"),
        BotCommand("restart", "Перезагрузка"),
        BotCommand("shutdown", "Выключение"),
        BotCommand("wake", "Wake-on-LAN"),
        BotCommand("cam", "Снимок с камеры"),
        BotCommand("camvideo", "Видео с камеры"),
        BotCommand("micro", "Микрофон"),
    ]
    await app.bot.set_my_commands(commands)
    log.info("WinPilot запущен")


def main():
    from telegram.request import HTTPXRequest

    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN не задан в .env")
    if not ADMIN_ID:
        raise RuntimeError("ADMIN_ID не задан в .env")

    install_exit_lock_handlers()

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
        ("video", h_video),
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
        ("unlock", h_unlock),
        ("pilot", h_pilot),
        ("sleep", h_sleep),
        ("unsleep", h_unsleep),
        ("hibernate", h_hibernate),
        ("restart", h_restart),
        ("shutdown", h_shutdown),
        ("wake", h_wake),
        ("cam", h_cam),
        ("camvideo", h_camvideo),
        ("micro", h_micro),
    ]

    for command, handler in handlers:
        app.add_handler(CommandHandler(command, handler))

    log.info("Запуск polling")
    try:
        app.run_polling(drop_pending_updates=True)
    except InvalidToken as exc:
        log.error("Telegram отклонил BOT_TOKEN из .env. Проверьте токен в BotFather и обновите .env.")
        raise SystemExit("BOT_TOKEN отклонен Telegram. Перевыпустите токен в BotFather и обновите .env.") from None


if __name__ == "__main__":
    main()
