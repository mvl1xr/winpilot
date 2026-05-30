# WinPilot

Полное руководство по установке, настройке и обновлению.

## Совместимость

- Windows 11 — полностью поддерживается.
- Windows 10 — большинство функций также должны работать.
- Python 3.10+ рекомендуется.

## Установка

### 1. Установите Python

Скачайте Python и обязательно включите опцию:
Add Python to PATH

Проверьте:

```bat
python --version
pip --version
```

### 2. Скачайте проект

Распакуйте архив в любую папку.

### 3. Установите зависимости

```bat
pip install -r requirements.txt
```

или

```bat
pip install python-telegram-bot==21.6 psutil==5.9.8 Pillow==10.3.0 mss==9.0.1 pygetwindow==0.0.9 keyboard==0.13.5 pywinauto==0.6.8 wmi==1.5.1 requests==2.31.0
```

### 4. Создайте Telegram-бота

1. Откройте @BotFather
2. Выполните /newbot
3. Получите токен

### 5. Узнайте Telegram ID

Напишите @userinfobot и получите свой ID.

### 6. Настройте config.py

Укажите:
- BOT_TOKEN
- ADMIN_ID
- PASSWORD

### 7. Запуск

```bat
python winpilot.py