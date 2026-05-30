import os
import subprocess
import psutil
from telegram import Update
from telegram.ext import ContextTypes
from config import KNOWN_APPS

_IGNORE_PROCS = {
    "system idle process", "system", "registry", "smss.exe", "csrss.exe",
    "wininit.exe", "services.exe", "lsass.exe", "svchost.exe", "fontdrvhost.exe",
    "dwm.exe", "winlogon.exe", "dllhost.exe", "conhost.exe", "runtimebroker.exe",
    "searchindexer.exe", "wmiprvse.exe", "spoolsv.exe", "msdtc.exe",
    "securityhealthservice.exe", "sgrmbroker.exe", "audiodg.exe",
    "taskhostw.exe", "sihost.exe", "ctfmon.exe", "startmenuexperiencehost.exe",
    "shellexperiencehost.exe", "searchapp.exe", "securityhealthsystray.exe",
    "applicationframehost.exe", "backgroundtaskhost.exe", "useroobebroker.exe",
    "winpilot.py", "python.exe", "pythonw.exe",
}


def _visible_processes() -> list[dict]:
    """Возвращает список пользовательских процессов с окнами."""
    result = []
    seen_names = set()
    for proc in psutil.process_iter(["pid", "name", "memory_info", "cpu_percent", "status"]):
        try:
            name = proc.info["name"] or ""
            lname = name.lower()
            if lname in _IGNORE_PROCS:
                continue
            if lname.startswith("svchost") or lname.startswith("msedge"):
                continue
            mem = proc.info["memory_info"]
            if mem and mem.rss < 5 * 1024 * 1024:  # < 5 МБ — пропускаем
                continue
            if name not in seen_names:
                seen_names.add(name)
                result.append({
                    "pid": proc.info["pid"],
                    "name": name,
                    "mem_mb": mem.rss / 1024 / 1024 if mem else 0,
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return sorted(result, key=lambda x: x["mem_mb"], reverse=True)[:30]


async def cmd_apps(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    procs = _visible_processes()
    if not procs:
        await update.message.reply_text("Нет запущенных приложений.")
        return

    lines = ["🗂 *Запущенные приложения*\n"]
    for p in procs:
        lines.append(f"• `{p['name']}` — {p['mem_mb']:.0f} МБ (PID {p['pid']})")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_run(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Использование: /run <имя>\nПример: /run chrome")
        return

    name = ctx.args[0].lower()
    path = KNOWN_APPS.get(name)

    if path:
        username = os.environ.get("USERNAME", "User")
        path = path.replace("{USERNAME}", username)

        if not os.path.exists(path) and not path.endswith(".exe"):
            await update.message.reply_text(f"❌ Файл не найден: `{path}`", parse_mode="Markdown")
            return
        try:
            subprocess.Popen([path], creationflags=subprocess.DETACHED_PROCESS)
            await update.message.reply_text(f"✅ Запущено: `{name}`", parse_mode="Markdown")
        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка запуска: {e}")
    else:
        try:
            subprocess.Popen([name], creationflags=subprocess.DETACHED_PROCESS, shell=True)
            await update.message.reply_text(f"✅ Запущено: `{name}`\n_(системная команда)_", parse_mode="Markdown")
        except Exception as e:
            await update.message.reply_text(
                f"❌ Приложение не найдено: `{name}`\n\n"
                f"Добавьте путь в `config.py` → `KNOWN_APPS`",
                parse_mode="Markdown"
            )


async def cmd_close(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Использование: /close <имя>")
        return

    name = ctx.args[0].lower()
    killed = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            pname = (proc.info["name"] or "").lower()
            if name in pname:
                proc.terminate()
                killed.append(proc.info["name"])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    if killed:
        await update.message.reply_text(
            f"✅ Завершено:\n" + "\n".join(f"• {k}" for k in set(killed))
        )
    else:
        await update.message.reply_text(f"❌ Процесс `{name}` не найден.", parse_mode="Markdown")


async def cmd_process(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Использование: /process <имя>")
        return

    name = ctx.args[0].lower()
    found = []
    for proc in psutil.process_iter(["pid", "name", "status", "memory_info",
                                       "cpu_percent", "create_time", "exe", "username"]):
        try:
            pname = (proc.info["name"] or "").lower()
            if name in pname:
                mem = proc.info["memory_info"]
                found.append({
                    "pid": proc.info["pid"],
                    "name": proc.info["name"],
                    "status": proc.info["status"],
                    "mem": mem.rss / 1024 / 1024 if mem else 0,
                    "exe": proc.info["exe"] or "н/д",
                    "user": proc.info["username"] or "н/д",
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    if not found:
        await update.message.reply_text(f"❌ Процесс `{name}` не найден.", parse_mode="Markdown")
        return

    lines = [f"🔍 *Процессы: {name}*\n"]
    for p in found[:5]:
        lines.append(
            f"*{p['name']}* (PID {p['pid']})\n"
            f"  Статус: {p['status']}\n"
            f"  RAM: {p['mem']:.1f} МБ\n"
            f"  Пользователь: {p['user']}\n"
            f"  Путь: `{p['exe'][:60]}`\n"
        )
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")