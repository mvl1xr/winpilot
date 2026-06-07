import asyncio
import ctypes
import io
import os
import tempfile
import threading
import time
import uuid
from telegram import InputFile, InputMediaPhoto, Update
from telegram.ext import ContextTypes
from PIL import Image, ImageGrab
import cv2
import mss
import numpy as np

from modules.config import SCREEN_VIDEO_FPS, SCREEN_VIDEO_MAX_SECONDS, SCREEN_VIDEO_SECONDS, TELEGRAM_MAX_FILE_MB

_recording_event: threading.Event | None = None
_recording_task: asyncio.Task | None = None


def _set_process_dpi_aware() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _release_dxcam(camera) -> None:
    for name in ("stop", "release"):
        method = getattr(camera, name, None)
        if method:
            try:
                method()
            except Exception:
                pass


def _capture_dxgi_rgb() -> np.ndarray | None:
    try:
        import dxcam

        camera = dxcam.create(output_color="RGB")
        if camera is None:
            return None
        try:
            frame = camera.grab()
            if frame is None:
                return None
            return frame
        finally:
            _release_dxcam(camera)
    except Exception:
        return None


def _capture_mss_rgb(monitor_index: int = 0) -> np.ndarray | None:
    try:
        with mss.mss() as sct:
            monitor = sct.monitors[monitor_index]
            image = sct.grab(monitor)
            return cv2.cvtColor(np.array(image), cv2.COLOR_BGRA2RGB)
    except Exception:
        return None


def _capture_pil_rgb(all_screens: bool = True) -> np.ndarray | None:
    try:
        return np.array(ImageGrab.grab(all_screens=all_screens).convert("RGB"))
    except Exception:
        return None


def _capture_screen_rgb() -> np.ndarray:
    _set_process_dpi_aware()
    frame = _capture_dxgi_rgb()
    if frame is not None:
        return frame
    frame = _capture_mss_rgb(0)
    if frame is not None:
        return frame
    frame = _capture_pil_rgb(True)
    if frame is not None:
        return frame
    raise RuntimeError("не удалось получить изображение экрана")


def _png_buffer(frame: np.ndarray) -> io.BytesIO:
    buffer = io.BytesIO()
    Image.fromarray(frame).save(buffer, format="PNG")
    buffer.seek(0)
    return buffer


async def cmd_screenshot(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    all_monitors = bool(ctx.args and ctx.args[0].lower() == "all")
    await update.message.reply_text("📸 Делаю снимок...")

    try:
        _set_process_dpi_aware()

        if all_monitors:
            files: list[tuple[str, io.BytesIO]] = []
            try:
                with mss.mss() as sct:
                    monitors = sct.monitors[1:] or [sct.monitors[0]]
                    for index, monitor in enumerate(monitors, 1):
                        image = sct.grab(monitor)
                        frame = cv2.cvtColor(np.array(image), cv2.COLOR_BGRA2RGB)
                        files.append((f"monitor_{index}.png", _png_buffer(frame)))
            except Exception:
                files.append(("all_monitors.png", _png_buffer(_capture_screen_rgb())))

            if len(files) == 1:
                name, buffer = files[0]
                await update.message.reply_photo(
                    photo=InputFile(buffer, filename=name),
                    caption="🖥 Монитор 1",
                )
                return

            media = [
                InputMediaPhoto(media=InputFile(buffer, filename=name))
                for name, buffer in files
            ]
            await update.message.reply_media_group(media=media)
            return

        frame = _capture_screen_rgb()
        timestamp = time.strftime("%H:%M:%S")
        await update.message.reply_photo(
            photo=InputFile(_png_buffer(frame), filename="screenshot.png"),
            caption=f"📸 Снимок экрана [{timestamp}]",
        )
    except Exception as exc:
        await update.message.reply_text(f"❌ Ошибка: {exc}")


async def cmd_video(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    global _recording_event, _recording_task

    if not update.message or not update.effective_chat:
        return

    if _recording_event is not None:
        if not _recording_event.is_set():
            _recording_event.set()
            await update.message.reply_text("⏹ Останавливаю запись. Видео отправится после обработки.")
        else:
            await update.message.reply_text("⏳ Предыдущая запись еще обрабатывается.")
        return

    duration = SCREEN_VIDEO_SECONDS
    if ctx.args:
        try:
            duration = int(ctx.args[0])
        except ValueError:
            await update.message.reply_text("Использование: /video [секунды]")
            return

    if duration < 5 or duration > SCREEN_VIDEO_MAX_SECONDS:
        await update.message.reply_text(f"⚠️ Длительность должна быть от 5 до {SCREEN_VIDEO_MAX_SECONDS} секунд.")
        return

    path = os.path.join(tempfile.gettempdir(), f"winpilot_screen_{uuid.uuid4().hex}.mp4")
    stop_event = threading.Event()
    _recording_event = stop_event

    await update.message.reply_text(
        f"🔴 Начинаю запись экрана на {duration} сек.\n"
        "Отправьте /video повторно, чтобы остановить раньше."
    )

    _recording_task = asyncio.create_task(
        _record_and_send(ctx, update.effective_chat.id, duration, path, stop_event)
    )


async def _record_and_send(
    ctx: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    duration: int,
    path: str,
    stop_event: threading.Event,
) -> None:
    global _recording_event, _recording_task

    try:
        frames = await asyncio.to_thread(_record_screen, duration, path, stop_event)
        if frames <= 0 or not os.path.exists(path) or os.path.getsize(path) == 0:
            await ctx.bot.send_message(chat_id=chat_id, text="❌ Не удалось записать видео экрана.")
            return

        size_limit = TELEGRAM_MAX_FILE_MB * 1024 * 1024
        if os.path.getsize(path) > size_limit:
            await ctx.bot.send_message(
                chat_id=chat_id,
                text=f"⚠️ Видео больше {TELEGRAM_MAX_FILE_MB} МБ. Файл сохранен локально: {path}",
            )
            return

        with open(path, "rb") as file:
            await ctx.bot.send_video(
                chat_id=chat_id,
                video=InputFile(file, filename="screen_recording.mp4"),
                caption="🎬 Запись экрана",
                supports_streaming=True,
            )
    except Exception as exc:
        await ctx.bot.send_message(chat_id=chat_id, text=f"❌ Ошибка записи видео: {exc}")
    finally:
        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass
        if _recording_event is stop_event:
            _recording_event = None
            _recording_task = None


def _create_dxcam_bgr():
    try:
        import dxcam

        return dxcam.create(output_color="BGR")
    except Exception:
        return None


def _record_screen(duration: int, path: str, stop_event: threading.Event) -> int:
    _set_process_dpi_aware()

    fps = max(1.0, min(float(SCREEN_VIDEO_FPS), 60.0))
    frame_interval = 1.0 / fps
    frames_target = int(duration * fps)
    frames_written = 0
    camera = _create_dxcam_bgr()
    sct = None
    monitor = None
    writer = None

    try:
        def grab_mss_frame() -> np.ndarray | None:
            nonlocal sct, monitor
            if sct is None:
                sct = mss.mss()
                monitor = sct.monitors[0]
            image = sct.grab(monitor)
            return cv2.cvtColor(np.array(image), cv2.COLOR_BGRA2BGR)

        def grab_frame() -> np.ndarray | None:
            if camera is not None:
                frame = camera.grab()
                if frame is not None:
                    return frame
            return grab_mss_frame()

        first_frame = grab_frame()
        if first_frame is None:
            return 0

        height, width = first_frame.shape[:2]
        width -= width % 2
        height -= height % 2
        writer = cv2.VideoWriter(
            path,
            cv2.VideoWriter_fourcc(*"mp4v"),
            fps,
            (width, height),
        )

        if not writer.isOpened():
            return 0

        frame = first_frame[:height, :width]
        writer.write(frame)
        frames_written += 1

        for _ in range(max(0, frames_target - 1)):
            if stop_event.is_set():
                break

            started = time.time()
            frame = grab_frame()
            if frame is not None:
                writer.write(frame[:height, :width])
                frames_written += 1

            delay = frame_interval - (time.time() - started)
            if delay > 0:
                time.sleep(delay)

        return frames_written
    finally:
        if writer is not None:
            writer.release()
        if sct is not None:
            sct.close()
        if camera is not None:
            _release_dxcam(camera)
