import io
import time
from telegram import Update, InputFile
from telegram.ext import ContextTypes
from PIL import ImageGrab
import mss
import mss.tools


async def cmd_screenshot(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.args
    all_monitors = args and args[0].lower() == "all"

    await update.message.reply_text("📸 Делаю снимок...")

    try:
        if all_monitors:
            with mss.mss() as sct:
                monitors = sct.monitors[1:]  # [0] — весь экран суммарно
                if not monitors:
                    monitors = [sct.monitors[0]]

                files = []
                for i, mon in enumerate(monitors, 1):
                    img = sct.grab(mon)
                    buf = io.BytesIO()
                    from PIL import Image
                    pil_img = Image.frombytes("RGB", img.size, img.bgra, "raw", "BGRX")
                    pil_img.save(buf, format="PNG")
                    buf.seek(0)
                    files.append((f"monitor_{i}.png", buf))

                if len(files) == 1:
                    await update.message.reply_photo(
                        photo=InputFile(files[0][1], filename=files[0][0]),
                        caption="🖥 Монитор 1"
                    )
                else:
                    from telegram import InputMediaPhoto
                    media = [InputMediaPhoto(media=buf, filename=fname) for fname, buf in files]
                    await update.message.reply_media_group(media=media)
        else:
            img = ImageGrab.grab(all_screens=False)
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            buf.seek(0)
            ts = time.strftime("%H:%M:%S")
            await update.message.reply_photo(
                photo=InputFile(buf, filename="screenshot.png"),
                caption=f"📸 Снимок экрана [{ts}]"
            )
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")