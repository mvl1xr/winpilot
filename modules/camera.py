import io
import os
import tempfile
import time
import uuid
import cv2
from telegram import InputFile, Update
from telegram.ext import ContextTypes

from modules.config import CAMERA_VIDEO_MAX_SECONDS, CAMERA_VIDEO_SECONDS, TELEGRAM_MAX_FILE_MB


def _open_camera() -> cv2.VideoCapture | None:
    for index in range(3):
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if cap.isOpened():
            return cap
    return None


async def cmd_cam(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    await update.message.reply_text("📷 Снимаю с камеры...")

    cap = _open_camera()
    if cap is None:
        await update.message.reply_text("❌ Камера не найдена.")
        return

    try:
        for _ in range(5):
            cap.read()

        ok, frame = cap.read()
    finally:
        cap.release()

    if not ok:
        await update.message.reply_text("❌ Не удалось получить кадр.")
        return

    encoded_ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not encoded_ok:
        await update.message.reply_text("❌ Не удалось сохранить кадр.")
        return

    bio = io.BytesIO(buffer.tobytes())
    bio.seek(0)
    timestamp = time.strftime("%H:%M:%S")
    await update.message.reply_photo(
        photo=InputFile(bio, filename="cam.jpg"),
        caption=f"📷 Камера [{timestamp}]",
    )


async def cmd_camvideo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    seconds = CAMERA_VIDEO_SECONDS
    if ctx.args:
        try:
            seconds = int(ctx.args[0])
        except ValueError:
            await update.message.reply_text("Использование: /camvideo [секунды]")
            return

    seconds = max(1, min(seconds, CAMERA_VIDEO_MAX_SECONDS))
    await update.message.reply_text(f"🎥 Записываю {seconds} сек...")

    cap = _open_camera()
    if cap is None:
        await update.message.reply_text("❌ Камера не найдена.")
        return

    path = os.path.join(tempfile.gettempdir(), f"winpilot_cam_{uuid.uuid4().hex}.mp4")
    out = None

    try:
        fps = 20
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 640
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480
        width -= width % 2
        height -= height % 2
        out = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))

        if not out.isOpened():
            await update.message.reply_text("❌ Не удалось начать запись камеры.")
            return

        started = time.time()
        while time.time() - started < seconds:
            ok, frame = cap.read()
            if ok:
                out.write(frame[:height, :width])
    finally:
        cap.release()
        if out is not None:
            out.release()

    if not os.path.exists(path) or os.path.getsize(path) == 0:
        await update.message.reply_text("❌ Не удалось записать видео.")
        return

    try:
        if os.path.getsize(path) > TELEGRAM_MAX_FILE_MB * 1024 * 1024:
            await update.message.reply_text(f"⚠️ Видео больше {TELEGRAM_MAX_FILE_MB} МБ. Файл сохранен локально: {path}")
            return

        with open(path, "rb") as file:
            await update.message.reply_video(
                video=InputFile(file, filename="camera_recording.mp4"),
                caption=f"🎥 Запись {seconds} сек",
                supports_streaming=True,
            )
    finally:
        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass
