# 🚀 Быстрый старт

## Для локального тестирования

1. **Установите зависимости:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Получите токен бота:**
   - Откройте @BotFather в Telegram
   - Отправьте `/newbot` и следуйте инструкциям
   - Скопируйте токен

3. **Настройте окружение:**
   ```bash
   export BOT_TOKEN="ваш_токен_бота"
   export WEBAPP_URL="http://localhost:5000"
   ```

4. **Запустите ngrok (в отдельном терминале):**
   ```bash
   ngrok http 5000
   ```

5. **Обновите WEBAPP_URL:**
   ```bash
   export WEBAPP_URL="https://xxxx.ngrok.io"
   ```

6. **Запустите бота:**
   ```bash
   python bot.py
   ```

7. **Откройте бота в Telegram и отправьте `/start`**

## Для Pydroid3 (Android)

1. **Установите Pydroid3** из Google Play Store

2. **Установите библиотеки:**
   - Откройте меню → Pip
   - Установите: `pyTelegramBotAPI`, `Flask`, `flask-cors`, `requests`

3. **Создайте структуру:**
   ```
   /storage/emulated/0/Pydroid3/
   ├── bot.py
   ├── game_logic.py
   └── web/
       ├── index.html
       ├── style.css
       └── script.js
   ```

4. **Настройте бота:**
   - В начале `bot.py` замените:
     ```python
     BOT_TOKEN = "ваш_токен_бота"
     WEBAPP_URL = "ваш_публичный_url"
     ```

5. **Для публичного доступа используйте один из:**
   - serveo.net: `ssh -R 80:localhost:5000 serveo.net`
   - localhost.run: `ssh -R 80:localhost:5000 localhost.run`
   - Или любой другой туннелинг-сервис

6. **Запустите `bot.py` в Pydroid3**

## Важные замечания

- **WEBAPP_URL** должен быть HTTPS (используйте ngrok, serveo.net или другой туннель)
- Для продакшна разверните на Heroku, Railway, или другом хостинге с HTTPS
- Убедитесь, что веб-приложение доступно по WEBAPP_URL/web/index.html

## Настройка Menu Button (опционально)

Для удобства можно настроить кнопку меню:

1. Откройте @BotFather
2. Отправьте `/setmenubutton`
3. Выберите вашего бота
4. Установите:
   - Text: "Играть"
   - URL: `https://your-webapp-url.com/web/index.html`

Теперь пользователи смогут запускать игру через кнопку меню!
