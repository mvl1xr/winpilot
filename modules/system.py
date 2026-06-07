import platform
import subprocess
import time
import psutil
from telegram import Update
from telegram.ext import ContextTypes

try:
    import wmi
    _WMI = True
except ImportError:
    _WMI = False


def _uptime() -> str:
    boot = psutil.boot_time()
    delta = int(time.time() - boot)
    hours, rem = divmod(delta, 3600)
    minutes, seconds = divmod(rem, 60)
    days, hours = divmod(hours, 24)
    parts = []
    if days:
        parts.append(f"{days}д")
    if hours:
        parts.append(f"{hours}ч")
    if minutes:
        parts.append(f"{minutes}м")
    if not parts:
        parts.append(f"{seconds}с")
    return " ".join(parts)


def _cpu_temp() -> str:
    if not _WMI:
        return "н/д"

    for namespace in ("root\\OpenHardwareMonitor", "root\\LibreHardwareMonitor"):
        try:
            sensors = wmi.WMI(namespace=namespace).Sensor()
            for sensor in sensors:
                if sensor.SensorType == "Temperature" and "CPU" in sensor.Name:
                    return f"{sensor.Value:.0f}°C"
        except Exception:
            pass

    return "н/д"


def _bar(percent: float, width: int = 10) -> str:
    filled = round(percent / 100 * width)
    return "█" * filled + "░" * (width - filled)


async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage("C:\\")
    net = psutil.net_io_counters()

    ram_used = ram.used / 1024**3
    ram_total = ram.total / 1024**3
    disk_used = disk.used / 1024**3
    disk_total = disk.total / 1024**3
    net_sent = net.bytes_sent / 1024**2
    net_recv = net.bytes_recv / 1024**2

    text = (
        "🖥 *Статус системы*\n\n"
        f"💻 *CPU*: {cpu:.1f}%\n"
        f"`{_bar(cpu)}`\n\n"
        f"🧠 *RAM*: {ram_used:.1f} / {ram_total:.1f} ГБ ({ram.percent:.0f}%)\n"
        f"`{_bar(ram.percent)}`\n\n"
        f"💾 *Диск C:*: {disk_used:.1f} / {disk_total:.1f} ГБ ({disk.percent:.0f}%)\n"
        f"`{_bar(disk.percent)}`\n\n"
        f"🌡 *Температура CPU*: {_cpu_temp()}\n"
        f"⏱ *Аптайм*: {_uptime()}\n"
        f"🌐 *Сеть*: ↑{net_sent:.1f} МБ  ↓{net_recv:.1f} МБ\n"
        f"🪟 *ОС*: {platform.version()[:40]}"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_wifi(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    await update.message.reply_text("🔍 Проверяю подключение...")

    try:
        result = subprocess.run(
            ["ping", "-n", "4", "8.8.8.8"],
            capture_output=True,
            text=True,
            timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        output = result.stdout

        if "TTL=" in output or "ttl=" in output:
            average = "н/д"
            for line in output.splitlines():
                if "Среднее" in line or "Average" in line:
                    average = line.split("=")[-1].strip().replace("мс", "ms").strip()
                    break

            wifi_name = "н/д"
            try:
                interfaces = subprocess.run(
                    ["netsh", "wlan", "show", "interfaces"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                for line in interfaces.stdout.splitlines():
                    if "SSID" in line and "BSSID" not in line:
                        wifi_name = line.split(":", 1)[-1].strip()
                        break
            except Exception:
                pass

            text = (
                "📶 *Интернет*: ✅ Онлайн\n"
                f"📡 *Сеть*: {wifi_name}\n"
                f"⚡ *Пинг (8.8.8.8)*: {average}"
            )
        else:
            text = "📶 *Интернет*: ❌ Нет подключения"
    except subprocess.TimeoutExpired:
        text = "📶 *Интернет*: ⏱ Тайм-аут"
    except Exception as exc:
        text = f"📶 *Ошибка*: {exc}"

    await update.message.reply_text(text, parse_mode="Markdown")
