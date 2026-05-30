"""
Управление браузерами через:
1. pywinauto — для переключения вкладок (Ctrl+N)
2. subprocess / os.startfile — для открытия URL
3. psutil — список процессов браузеров
"""
import os
import subprocess
import webbrowser
import psutil
import pygetwindow as gw
from telegram import Update
from telegram.ext import ContextTypes

BROWSER_NAMES = {
    "chrome":   {"exe": "chrome.exe",   "label": "Chrome"},
    "msedge":   {"exe": "msedge.exe",   "label": "Edge"},
    "firefox":  {"exe": "firefox.exe",  "label": "Firefox"},
    "opera":    {"exe": "opera.exe",    "label": "Opera"},
    "brave":    {"exe": "brave.exe",    "label": "Brave"},
    "vivaldi":  {"exe": "vivaldi.exe",  "label": "Vivaldi"},
}


def _running_browsers() -> list[str]:
    running = []
    seen = set()
    for proc in psutil.process_iter(["name"]):
        try:
            name = (proc.info["name"] or "").lower()
            if name in BROWSER_NAMES and name not in seen:
                seen.add(name)
                running.append(BROWSER_NAMES[name]["label"])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return running


def _get_browser_windows() -> list[str]:
    """Список окон всех браузеров через pygetwindow."""
    windows = []
    browser_keywords = ["chrome", "edge", "firefox", "opera", "brave", "vivaldi",
                        "mozilla", "internet explorer"]
    try:
        all_windows = gw.getAllTitles()
        for title in all_windows:
            tl = title.lower()
            if any(kw in tl for kw in browser_keywords) and title.strip():
                windows.append(title)
    except Exception:
        pass
    return windows


def _get_tabs_from_windows() -> list[str]:
    """Приближённый список вкладок — заголовки окон браузеров."""
    windows = _get_browser_windows()
    tabs = []
    strip_suffixes = [
        " - Google Chrome", " - Microsoft​ Edge", " - Microsoft Edge",
        " - Mozilla Firefox", " - Opera", " - Brave", " - Vivaldi"
    ]
    for w in windows:
        title = w
        for suf in strip_suffixes:
            if title.endswith(suf):
                title = title[:-len(suf)]
                break
        if title.strip():
            tabs.append(title.strip())
    return tabs


async def cmd_browsers(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    browsers = _running_browsers()
    if not browsers:
        await update.message.reply_text("🌐 Нет запущенных браузеров.")
        return
    lines = ["🌐 *Запущенные браузеры:*\n"]
    for b in browsers:
        lines.append(f"• {b}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_tabs(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    tabs = _get_tabs_from_windows()
    if not tabs:
        await update.message.reply_text(
            "🔍 Вкладки не найдены.\n\n"
            "_Примечание: показываются заголовки окон браузеров. "
            "Для полного списка всех вкладок требуется расширение браузера._",
            parse_mode="Markdown"
        )
        return

    lines = ["📑 *Вкладки браузеров:*\n"]
    for i, tab in enumerate(tabs, 1):
        title = tab[:60] + "…" if len(tab) > 60 else tab
        lines.append(f"{i}. {title}")

    await update.message.reply_text(
        "\n".join(lines) + "\n\n_Используйте /tab <N> для переключения_",
        parse_mode="Markdown"
    )


async def cmd_tab(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("Использование: /tab <номер>\nПример: /tab 2")
        return

    n = int(ctx.args[0])
    tabs = _get_tabs_from_windows()

    if n < 1 or n > len(tabs):
        await update.message.reply_text(f"❌ Вкладки #{n} нет. Всего вкладок: {len(tabs)}")
        return

    target_title = tabs[n - 1]
    try:
        windows = gw.getWindowsWithTitle(target_title)
        if not windows:
            all_w = gw.getAllWindows()
            windows = [w for w in all_w if target_title[:20] in w.title]

        if windows:
            win = windows[0]
            win.activate()
            await update.message.reply_text(f"✅ Переключено на: _{target_title[:50]}_", parse_mode="Markdown")
        else:
            await update.message.reply_text(f"❌ Не удалось активировать вкладку.")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")


async def cmd_closetab(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("Использование: /closetab <номер>")
        return

    n = int(ctx.args[0])
    tabs = _get_tabs_from_windows()

    if n < 1 or n > len(tabs):
        await update.message.reply_text(f"❌ Вкладки #{n} нет.")
        return

    target_title = tabs[n - 1]
    try:
        import pygetwindow as gw
        import keyboard  # pip install keyboard
        windows = gw.getWindowsWithTitle(target_title)
        if windows:
            win = windows[0]
            win.activate()
            import time; time.sleep(0.3)
            keyboard.send("ctrl+w")
            await update.message.reply_text(f"✅ Вкладка закрыта: _{target_title[:50]}_", parse_mode="Markdown")
        else:
            await update.message.reply_text(f"❌ Окно не найдено.")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")


async def cmd_browserwindows(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    windows = _get_browser_windows()
    if not windows:
        await update.message.reply_text("🌐 Окна браузеров не найдены.")
        return

    groups: dict[str, list[str]] = {}
    browser_map = {
        "chrome": "Chrome",
        "edge": "Edge",
        "firefox": "Firefox",
        "opera": "Opera",
        "brave": "Brave",
        "vivaldi": "Vivaldi",
    }
    for w in windows:
        wl = w.lower()
        label = "Другой"
        for key, name in browser_map.items():
            if key in wl:
                label = name
                break
        groups.setdefault(label, []).append(w)

    lines = ["🗃 *Окна браузеров:*\n"]
    for browser, wins in groups.items():
        for i, w in enumerate(wins, 1):
            title = w[:55] + "…" if len(w) > 55 else w
            lines.append(f"• {browser} #{i}: _{title}_")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_open(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Использование: /open <url>\nПример: /open https://google.com")
        return

    url = ctx.args[0]
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        subprocess.Popen(
            f'start "" "{url}"',
            shell=True,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        await update.message.reply_text(f"🌐 Открываю: `{url}`", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")