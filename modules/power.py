import asyncio
import ctypes
import socket
import subprocess
import time
from ctypes import wintypes
from telegram import Update
from telegram.ext import ContextTypes

from modules.config import ENABLE_KEYBOARD_UNLOCK, WOL_BROADCAST, WOL_MAC, WINDOWS_UNLOCK_PASSWORD

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN = 0x0D
ULONG_PTR = getattr(wintypes, "ULONG_PTR", ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong)


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", INPUTUNION)]


def _run(cmd: list[str], **kwargs):
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
        **kwargs,
    )


def _is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


async def cmd_lock(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    try:
        ctypes.windll.user32.LockWorkStation()
        await update.message.reply_text("🔒 ПК переведен на экран входа.")
    except Exception as exc:
        await update.message.reply_text(f"❌ Ошибка: {exc}")


async def cmd_unlock(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    await update.message.reply_text("🔓 Пытаюсь разблокировать ПК...")

    try:
        session, rdp_error = _unlock_rdp_session()
        if session:
            await update.message.reply_text(f"✅ Сессия {session} переключена на консоль.")
            return

        if ENABLE_KEYBOARD_UNLOCK and WINDOWS_UNLOCK_PASSWORD:
            success, keyboard_error = await _try_keyboard_unlock(WINDOWS_UNLOCK_PASSWORD)
            if success:
                await update.message.reply_text(
                    "✅ Пароль отправлен с клавиатуры.\n"
                    "Если Windows была на защищенном экране входа, ввод может быть проигнорирован системой."
                )
                return
        else:
            keyboard_error = None

        await update.message.reply_text(_unlock_failure_text(rdp_error, keyboard_error))
    except Exception as exc:
        await update.message.reply_text(f"❌ Ошибка: {exc}")


def _unlock_rdp_session() -> tuple[str | None, str | None]:
    result = _run(["query", "user"])
    if result.returncode != 0:
        return None, (result.stderr or result.stdout or "query user завершился с ошибкой").strip()

    errors = []
    for line in result.stdout.splitlines()[1:]:
        parts = line.split()
        if not parts:
            continue

        session_id = next((part for part in parts if part.isdigit()), None)
        if not session_id:
            continue

        switch = _run(["tscon", session_id, "/dest:console"])
        if switch.returncode == 0:
            return session_id, None

        message = (switch.stderr or switch.stdout or f"tscon {session_id} завершился с ошибкой").strip()
        if message:
            errors.append(message)

    return None, errors[-1] if errors else "RDP-сессия для переключения не найдена"


async def _try_keyboard_unlock(password: str) -> tuple[bool, str | None]:
    errors = []

    try:
        await asyncio.to_thread(_send_password_with_winapi, password)
        return True, None
    except Exception as exc:
        errors.append(f"WinAPI: {exc}")

    try:
        import keyboard

        def send_password() -> None:
            keyboard.press_and_release("enter")
            time.sleep(0.7)
            keyboard.write(password)
            time.sleep(0.2)
            keyboard.press_and_release("enter")

        await asyncio.to_thread(send_password)
        return True, None
    except Exception as exc:
        errors.append(f"keyboard: {exc}")

    return False, "; ".join(errors)


def _send_password_with_winapi(password: str) -> None:
    _press_virtual_key(VK_RETURN)
    time.sleep(0.7)
    for char in password:
        _send_unicode_char(char)
        time.sleep(0.02)
    time.sleep(0.2)
    _press_virtual_key(VK_RETURN)


def _press_virtual_key(vk: int) -> None:
    events = (INPUT * 2)(
        INPUT(INPUT_KEYBOARD, INPUTUNION(ki=KEYBDINPUT(vk, 0, 0, 0, 0))),
        INPUT(INPUT_KEYBOARD, INPUTUNION(ki=KEYBDINPUT(vk, 0, KEYEVENTF_KEYUP, 0, 0))),
    )
    _send_input(events)


def _send_unicode_char(char: str) -> None:
    code = ord(char)
    if code > 0xFFFF:
        raise ValueError("пароль содержит символ вне BMP, который SendInput не поддерживает")

    events = (INPUT * 2)(
        INPUT(INPUT_KEYBOARD, INPUTUNION(ki=KEYBDINPUT(0, code, KEYEVENTF_UNICODE, 0, 0))),
        INPUT(INPUT_KEYBOARD, INPUTUNION(ki=KEYBDINPUT(0, code, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0, 0))),
    )
    _send_input(events)


def _send_input(events) -> None:
    sent = ctypes.windll.user32.SendInput(len(events), ctypes.byref(events), ctypes.sizeof(INPUT))
    if sent != len(events):
        raise ctypes.WinError()


def _unlock_failure_text(rdp_error: str | None, keyboard_error: str | None) -> str:
    lines = ["⚠️ Авторазблокировка не сработала."]

    if not _is_admin():
        lines.append("WinPilot не запущен от администратора, поэтому RDP `tscon` может не сработать.")
    if rdp_error:
        lines.append(f"RDP: {rdp_error}")
    if not WINDOWS_UNLOCK_PASSWORD:
        lines.append("В `.env` не задан `WINDOWS_UNLOCK_PASSWORD`.")
    if not ENABLE_KEYBOARD_UNLOCK:
        lines.append("В `.env` не включен `ENABLE_KEYBOARD_UNLOCK=true`.")
    if keyboard_error:
        lines.append(f"Клавиатурный ввод: {keyboard_error}")

    lines.append("После изменения `.env` полностью перезапустите WinPilot.")
    return "\n".join(lines)


async def cmd_sleep(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    action = ctx.args[0].lower() if ctx.args else "on"
    if action in {"off", "wake", "unsleep"}:
        await _wake_from_context(update, ctx, arg_index=1)
        return
    if action not in {"on", "sleep"}:
        await update.message.reply_text("Использование: /sleep on или /sleep off")
        return

    await update.message.reply_text("💤 Перевожу в режим сна...")
    try:
        _run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
    except Exception as exc:
        await update.message.reply_text(f"❌ Ошибка: {exc}")


async def cmd_unsleep(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await _wake_from_context(update, ctx, arg_index=0)


async def _wake_from_context(update: Update, ctx: ContextTypes.DEFAULT_TYPE, arg_index: int = 0):
    if not update.message:
        return

    mac = ctx.args[arg_index] if len(ctx.args) > arg_index else WOL_MAC
    if not mac:
        await update.message.reply_text(
            "❌ MAC-адрес не указан.\n\n"
            "Использование: /unsleep AA:BB:CC:DD:EE:FF\n"
            "Или задайте WOL_MAC в .env"
        )
        return

    try:
        _send_wol(mac, WOL_BROADCAST)
        await update.message.reply_text(
            f"📡 Wake-on-LAN отправлен.\n"
            f"MAC: `{mac}`\n"
            f"Broadcast: `{WOL_BROADCAST}`\n\n"
            "Если WinPilot запущен на этом же спящем ПК, команда не придет до пробуждения устройства.",
            parse_mode="Markdown",
        )
    except Exception as exc:
        await update.message.reply_text(f"❌ Ошибка Wake-on-LAN: {exc}")


async def cmd_hibernate(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    await update.message.reply_text("🌙 Гибернация...")
    try:
        _run(["shutdown", "/h"])
    except Exception as exc:
        await update.message.reply_text(f"❌ Ошибка: {exc}")


async def cmd_restart(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    await update.message.reply_text("🔄 Перезагрузка через 10 секунд...")
    try:
        _run(["shutdown", "/r", "/t", "10", "/c", "WinPilot: перезагрузка"])
    except Exception as exc:
        await update.message.reply_text(f"❌ Ошибка: {exc}")


async def cmd_shutdown(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    await update.message.reply_text("⏻ Выключение через 10 секунд...")
    try:
        _run(["shutdown", "/s", "/t", "10", "/c", "WinPilot: выключение"])
    except Exception as exc:
        await update.message.reply_text(f"❌ Ошибка: {exc}")


def _send_wol(mac: str, broadcast: str = "255.255.255.255") -> None:
    mac_clean = mac.replace(":", "").replace("-", "")
    if len(mac_clean) != 12:
        raise ValueError(f"Неверный MAC-адрес: {mac}")

    mac_bytes = bytes.fromhex(mac_clean)
    magic = b"\xff" * 6 + mac_bytes * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto(magic, (broadcast, 9))


async def cmd_wake(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await _wake_from_context(update, ctx, arg_index=0)
