import os
import subprocess
import psutil
from telegram import Update
from telegram.ext import ContextTypes
from modules.config import KNOWN_APPS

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
    result = []
    seen_names = set()
    for proc in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            name = proc.info["name"] or ""
            lower_name = name.lower()
            if lower_name in _IGNORE_PROCS:
                continue
            if lower_name.startswith("svchost") or lower_name.startswith("msedge"):
                continue

            memory = proc.info["memory_info"]
            if memory and memory.rss < 5 * 1024 * 1024:
                continue
            if name not in seen_names:
                seen_names.add(name)
                result.append({
                    "pid": proc.info["pid"],
                    "name": name,
                    "mem_mb": memory.rss / 1024 / 1024 if memory else 0,
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    return sorted(result, key=lambda item: item["mem_mb"], reverse=True)[:30]


async def cmd_apps(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    procs = _visible_processes()
    if not procs:
        await update.message.reply_text("Нет запущенных приложений.")
        return

    lines = ["🗂 *Запущенные приложения*\n"]
    for proc in procs:
        lines.append(f"• `{proc['name']}` — {proc['mem_mb']:.0f} МБ (PID {proc['pid']})")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_run(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    if not ctx.args:
        await update.message.reply_text("Использование: /run <имя>\nПример: /run chrome")
        return

    name = ctx.args[0].lower()
    path = KNOWN_APPS.get(name)

    if path:
        username = os.environ.get("USERNAME", "User")
        command = os.path.expandvars(path.replace("{USERNAME}", username))
        if ("\\" in command or "/" in command) and not os.path.exists(command):
            await update.message.reply_text(f"❌ Файл не найден: `{command}`", parse_mode="Markdown")
            return

        try:
            subprocess.Popen([command], creationflags=subprocess.DETACHED_PROCESS)
            await update.message.reply_text(f"✅ Запущено: `{name}`", parse_mode="Markdown")
        except Exception as exc:
            await update.message.reply_text(f"❌ Ошибка запуска: {exc}")
        return

    try:
        subprocess.Popen(name, creationflags=subprocess.DETACHED_PROCESS, shell=True)
        await update.message.reply_text(
            f"✅ Запущено: `{name}`\n_системная команда_",
            parse_mode="Markdown",
        )
    except Exception:
        await update.message.reply_text(
            f"❌ Приложение не найдено: `{name}`\n\n"
            "Добавьте путь через APP_* в .env",
            parse_mode="Markdown",
        )


async def cmd_close(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    if not ctx.args:
        await update.message.reply_text("Использование: /close <имя>")
        return

    name = ctx.args[0].lower()
    killed = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            proc_name = (proc.info["name"] or "").lower()
            if name in proc_name:
                proc.terminate()
                killed.append(proc.info["name"])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    if killed:
        await update.message.reply_text("✅ Завершено:\n" + "\n".join(f"• {item}" for item in sorted(set(killed))))
    else:
        await update.message.reply_text(f"❌ Процесс `{name}` не найден.", parse_mode="Markdown")


async def cmd_process(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    if not ctx.args:
        await update.message.reply_text("Использование: /process <имя>")
        return

    name = ctx.args[0].lower()
    found = []
    for proc in psutil.process_iter(["pid", "name", "status", "memory_info", "exe", "username"]):
        try:
            proc_name = (proc.info["name"] or "").lower()
            if name in proc_name:
                memory = proc.info["memory_info"]
                found.append({
                    "pid": proc.info["pid"],
                    "name": proc.info["name"],
                    "status": proc.info["status"],
                    "mem": memory.rss / 1024 / 1024 if memory else 0,
                    "exe": proc.info["exe"] or "н/д",
                    "user": proc.info["username"] or "н/д",
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    if not found:
        await update.message.reply_text(f"❌ Процесс `{name}` не найден.", parse_mode="Markdown")
        return

    lines = [f"🔍 *Процессы: {name}*\n"]
    for proc in found[:5]:
        lines.append(
            f"*{proc['name']}* (PID {proc['pid']})\n"
            f"  Статус: {proc['status']}\n"
            f"  RAM: {proc['mem']:.1f} МБ\n"
            f"  Пользователь: {proc['user']}\n"
            f"  Путь: `{proc['exe'][:60]}`\n"
        )

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")
