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
    h, rem = divmod(delta, 3600)
    m, s = divmod(rem, 60)
    d, h = divmod(h, 24)
    parts = []
    if d: parts.append(f"{d}д")
    if h: parts.append(f"{h}ч")
    if m: parts.append(f"{m}м")
    if not parts: parts.append(f"{s}с")
    return " ".join(parts)


def _cpu_temp() -> str:
    """Температура CPU (только Windows, через WMI или LibreHardwareMonitor)."""
    if not _WMI:
        return "н/д"
    try:
        w = wmi.WMI(namespace="root\\OpenHardwareMonitor")
        sensors = w.Sensor()
        for s in sensors:
            if s.SensorType == "Temperature" and "CPU" in s.Name:
                return f"{s.Value:.0f}°C"
    except Exception:
        pass
    try:
        w = wmi.WMI(namespace="root\\LibreHardwareMonitor")
        sensors = w.Sensor()
        for s in sensors:
            if s.SensorType == "Temperature" and "CPU" in s.Name:
                return f"{s.Value:.0f}°C"
    except Exception:
        pass
    return "н/д (нужен OpenHardwareMonitor)"


def _bar(pct: float, width: int = 10) -> str:
    filled = round(pct / 100 * width)
    return "█" * filled + "░" * (width - filled)


async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage("C:\\")
    uptime = _uptime()
    temp = _cpu_temp()
    net = psutil.net_io_counters()

    ram_used = ram.used / 1024**3
    ram_total = ram.total / 1024**3
    disk_used = disk.used / 1024**3
    disk_total = disk.total / 1024**3
    net_sent = net.bytes_sent / 1024**2
    net_recv = net.bytes_recv / 1024**2

    text = (
        f"🖥 *Статус системы*\n\n"
        f"💻 *CPU*: {cpu:.1f}%\n"
        f"`{_bar(cpu)}`\n\n"
        f"🧠 *RAM*: {ram_used:.1f} / {ram_total:.1f} ГБ ({ram.percent:.0f}%)\n"
        f"`{_bar(ram.percent)}`\n\n"
        f"💾 *Диск C:*: {disk_used:.1f} / {disk_total:.1f} ГБ ({disk.percent:.0f}%)\n"
        f"`{_bar(disk.percent)}`\n\n"
        f"🌡 *Температура CPU*: {temp}\n"
        f"⏱ *Аптайм*: {uptime}\n"
        f"🌐 *Сеть*: ↑{net_sent:.1f} МБ  ↓{net_recv:.1f} МБ\n"
        f"🪟 *ОС*: {platform.version()[:40]}"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_wifi(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔍 Проверяю подключение...")

    try:
        result = subprocess.run(
            ["ping", "-n", "4", "8.8.8.8"],
            capture_output=True, text=True, timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        output = result.stdout

        if "TTL=" in output or "ttl=" in output:
            for line in output.splitlines():
                if "Среднее" in line or "Average" in line:
                    avg = line.split("=")[-1].strip().replace("мс", "ms").strip()
                    break
            else:
                avg = "н/д"

            wifi_name = "н/д"
            try:
                r2 = subprocess.run(
                    ["netsh", "wlan", "show", "interfaces"],
                    capture_output=True, text=True, timeout=5,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                for ln in r2.stdout.splitlines():
                    if "SSID" in ln and "BSSID" not in ln:
                        wifi_name = ln.split(":", 1)[-1].strip()
                        break
            except Exception:
                pass

            text = (
                f"📶 *Интернет*: ✅ Онлайн\n"
                f"📡 *Сеть*: {wifi_name}\n"
                f"⚡ *Пинг (8.8.8.8)*: {avg}"
            )
        else:
            text = "📶 *Интернет*: ❌ Нет подключения"
    except subprocess.TimeoutExpired:
        text = "📶 *Интернет*: ⏱ Тайм-аут"
    except Exception as e:
        text = f"📶 *Ошибка*: {e}"

    await update.message.reply_text(text, parse_mode="Markdown")