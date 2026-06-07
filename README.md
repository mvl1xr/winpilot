# WinPilot

WinPilot — Telegram-бот для удаленного управления Windows-ПК.

## Быстрый старт

1. Установите Python 3.10+ и включите `Add Python to PATH`.
2. Запустите `setup.bat`.
3. Откройте `.env` и заполните токен, Telegram ID и пароли.
4. Запустите `start.bat` двойным кликом.

`setup.bat` сначала создает `.env` из `.env.example`, если файла еще нет. Потом создает виртуальное окружение `.venv`, обновляет `pip` и устанавливает зависимости из `requirements.txt`.

`start.bat` сам запускает `winpilot.py`, поэтому вводить `python winpilot.py` вручную не нужно. Если файл открыт без прав администратора, он запросит UAC и перезапустит себя от имени администратора. Права администратора нужны для части Windows-команд, особенно для `/unlock` через RDP `tscon`.

## Пример `.env`

```env
BOT_TOKEN=сюда_токен_бота_из_BotFather
ADMIN_ID=123456789
WINPILOT_PASSWORD=пароль_для_auth_в_telegram

SESSION_TIMEOUT=1800

WOL_MAC=
WOL_BROADCAST=255.255.255.255

PILOT_LOCK_ON_EXIT=true

SCREEN_VIDEO_SECONDS=30
SCREEN_VIDEO_MAX_SECONDS=300
SCREEN_VIDEO_FPS=20
TELEGRAM_MAX_FILE_MB=50

CAMERA_VIDEO_SECONDS=5
CAMERA_VIDEO_MAX_SECONDS=30

WINDOWS_UNLOCK_PASSWORD=пароль_от_windows_если_нужно
ENABLE_KEYBOARD_UNLOCK=true

APP_CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe
APP_EDGE=C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe
APP_FIREFOX=C:\Program Files\Mozilla Firefox\firefox.exe
APP_OPERA=C:\Users\{USERNAME}\AppData\Local\Programs\Opera\launcher.exe
APP_TELEGRAM=C:\Users\{USERNAME}\AppData\Roaming\Telegram Desktop\Telegram.exe
APP_DISCORD=C:\Users\{USERNAME}\AppData\Local\Discord\Update.exe
APP_SPOTIFY=C:\Users\{USERNAME}\AppData\Roaming\Spotify\Spotify.exe
APP_STEAM=C:\Program Files (x86)\Steam\Steam.exe
APP_NOTEPAD=notepad.exe
APP_EXPLORER=explorer.exe
APP_TASKMGR=taskmgr.exe
APP_CALC=calc.exe
APP_MSPAINT=mspaint.exe
APP_CODE=C:\Users\{USERNAME}\AppData\Local\Programs\Microsoft VS Code\Code.exe
```

## Команды

- `/auth <пароль>` — авторизация в WinPilot.
- `/help` — список команд.
- `/status` — CPU, RAM, диск, аптайм, сеть.
- `/wifi` — проверка интернета и пинга.
- `/screenshot` — скриншот экрана.
- `/screenshot all` — скриншоты всех мониторов.
- `/video [сек]` — запись видео экрана.
- `/apps` — список запущенных приложений.
- `/run <имя>` — запуск приложения.
- `/close <имя>` — закрытие процесса.
- `/process <имя>` — информация о процессе.
- `/browsers` — запущенные браузеры.
- `/tabs` — вкладки по заголовкам окон.
- `/tab <N>` — переключение на вкладку.
- `/closetab <N>` — закрытие вкладки.
- `/browserwindows` — список окон браузеров.
- `/open <url>` — открыть сайт.
- `/lock` — перейти на экран входа Windows.
- `/unlock` — попытаться разблокировать Windows через RDP `tscon` или клавиатурный ввод.
- `/pilot on|off` — автоблокировка ПК при выходе из WinPilot.
- `/sleep on` — режим сна.
- `/sleep off` — Wake-on-LAN.
- `/unsleep [mac]` — Wake-on-LAN.
- `/hibernate` — гибернация.
- `/restart` — перезагрузка.
- `/shutdown` — выключение.
- `/wake [mac]` — Wake-on-LAN.
- `/cam` — фото с камеры.
- `/camvideo [сек]` — видео с камеры.
- `/micro on|off|status` — управление микрофоном.

## Важные детали

Скриншоты и видео сначала используют `dxcam` через Desktop Duplication API, затем fallback на `mss` и `ImageGrab`. Это повышает шанс захвата полноэкранных игр, но некоторые игры с эксклюзивным fullscreen, античитом или защищенным рабочим столом могут блокировать захват.

Если закрыть окно Python или остановить WinPilot, ПК перейдет на экран входа Windows при `PILOT_LOCK_ON_EXIT=true`. Команда `/pilot off` выключает это только до следующего запуска, а начальное значение берется из `.env`.

`/unlock` не может гарантированно ввести пароль на обычном Windows lock screen, потому что экран входа работает на защищенном рабочем столе. Для RDP используется `tscon`, для него запускайте WinPilot от имени администратора через `start.bat`. Клавиатурный ввод пароля включается, если заданы `WINDOWS_UNLOCK_PASSWORD` и `ENABLE_KEYBOARD_UNLOCK=true`.

`/unsleep` и `/sleep off` отправляют Wake-on-LAN. Если WinPilot запущен на этом же спящем ПК, команда не придет до пробуждения устройства, потому что Python-процесс тоже спит.

Если меняете `.env`, полностью перезапустите WinPilot.
