from ctypes import POINTER, cast
from telegram import Update
from telegram.ext import ContextTypes


def _endpoint_volume():
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

    device = AudioUtilities.GetMicrophone()
    if device is None:
        raise RuntimeError("микрофон не найден")

    interface = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(interface, POINTER(IAudioEndpointVolume))


def _set_microphone_enabled(enabled: bool) -> None:
    volume = _endpoint_volume()
    volume.SetMute(0 if enabled else 1, None)


def _is_microphone_enabled() -> bool:
    volume = _endpoint_volume()
    return not bool(volume.GetMute())


async def cmd_micro(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    action = ctx.args[0].lower() if ctx.args else "status"

    try:
        if action == "on":
            _set_microphone_enabled(True)
            await update.message.reply_text("🎤 Микрофон включен.")
        elif action == "off":
            _set_microphone_enabled(False)
            await update.message.reply_text("🔇 Микрофон выключен.")
        elif action == "status":
            state = "включен" if _is_microphone_enabled() else "выключен"
            await update.message.reply_text(f"🎤 Микрофон: {state}.")
        else:
            await update.message.reply_text("Использование: /micro on, /micro off или /micro status")
    except Exception as exc:
        await update.message.reply_text(
            f"❌ Не удалось управлять микрофоном: {exc}\n"
            "Проверьте, что установлены pycaw и comtypes."
        )
