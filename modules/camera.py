import io
import os
import time
import cv2
from telegram import Update, InputFile
from telegram.ext import ContextTypes


def _open_camera() -> cv2.VideoCapture | None:
    for index in range(3):
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if cap.isOpened():
            return cap
    return None


async def cmd_cam(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📷 Снимаю с камеры...")

    cap = _open_camera()
    if cap is None:
        await update.message.reply_text("❌ Камера не найдена.")
        return

    for _ in range(5):
        cap.read()

    ret, frame = cap.read()
    cap.release()

    if not ret:
        await update.message.reply_text("❌ Не удалось получить кадр.")
        return

    _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
    bio = io.BytesIO(buf.tobytes())
    bio.seek(0)

    ts = time.strftime("%H:%M:%S")
    await update.message.reply_photo(
        photo=InputFile(bio, filename="cam.jpg"),
        caption=f"📷 Камера [{ts}]"
    )


async def cmd_camvideo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    seconds = 5
    if ctx.args and ctx.args[0].isdigit():
        seconds = min(int(ctx.args[0]), 30)

    await update.message.reply_text(f"🎥 Записываю {seconds} сек...")

    cap = _open_camera()
    if cap is None:
        await update.message.reply_text("❌ Камера не найдена.")
        return

    fps = 20
    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    out_path = "cam_temp.avi"
    out = cv2.VideoWriter(
        out_path,
        cv2.VideoWriter_fourcc(*"XVID"),
        fps, (width, height)
    )

    start = time.time()
    while time.time() - start < seconds:
        ret, frame = cap.read()
        if ret:
            out.write(frame)

    cap.release()
    out.release()

    if not os.path.exists(out_path) or os.path.getsize(out_path) == 0:
        await update.message.reply_text("❌ Не удалось записать видео.")
        return

    with open(out_path, "rb") as f:
        await update.message.reply_video(
            video=f,
            caption=f"🎥 Запись {seconds} сек",
            supports_streaming=True
        )

    os.remove(out_path)