import ctypes
import subprocess
import socket
import struct
from telegram import Update
from telegram.ext import ContextTypes
from config import WOL_MAC, WOL_BROADCAST


def _run(cmd: list[str], **kwargs):
    return subprocess.run(
        cmd, capture_output=True, text=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
        **kwargs
    )


async def cmd_lock(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        ctypes.windll.user32.LockWorkStation()
        await update.message.reply_text("🔒 ПК заблокирован.")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")


async def cmd_sleep(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("💤 Перевожу в режим сна...")
    try:
        _run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")


async def cmd_hibernate(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🌙 Гибернация...")
    try:
        _run(["shutdown", "/h"])
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")


async def cmd_restart(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔄 Перезагрузка через 10 секунд...")
    try:
        _run(["shutdown", "/r", "/t", "10", "/c", "WinPilot: перезагрузка"])
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")


async def cmd_shutdown(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏻ Выключение через 10 секунд...")
    try:
        _run(["shutdown", "/s", "/t", "10", "/c", "WinPilot: выключение"])
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")


def _send_wol(mac: str, broadcast: str = "255.255.255.255"):
    """Отправить Magic Packet для Wake-on-LAN."""
    mac_clean = mac.replace(":", "").replace("-", "")
    if len(mac_clean) != 12:
        raise ValueError(f"Неверный MAC-адрес: {mac}")
    mac_bytes = bytes.fromhex(mac_clean)
    magic = b"\xff" * 6 + mac_bytes * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.sendto(magic, (broadcast, 9))


async def cmd_wake(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    mac = ctx.args[0] if ctx.args else WOL_MAC

    if not mac:
        await update.message.reply_text(
            "❌ MAC-адрес не указан.\n\n"
            "Использование: /wake AA:BB:CC:DD:EE:FF\n"
            "Или задайте WOL_MAC в config.py"
        )
        return

    try:
        _send_wol(mac, WOL_BROADCAST)
        await update.message.reply_text(
            f"📡 Magic Packet отправлен!\n"
            f"MAC: `{mac}`\n"
            f"Broadcast: `{WOL_BROADCAST}`",
            parse_mode="Markdown"
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка WoL: {e}")