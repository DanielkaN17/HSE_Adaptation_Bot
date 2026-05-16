# HSE Adaptation Bot

Telegram-бот для адаптации первокурсников НИУ ВШЭ — Пермь.

## Функционал

- 📚 Просмотр категорий вопросов (стипендия, документы, LMS, расписание и др.)
- 🔍 Поиск ответов по ключевым словам
- ⭐ Популярные вопросы
- 💬 Сбор обратной связи (оценка полезности)
- 📊 Статистика для администратора
- ➕ Добавление FAQ через интерфейс бота
- 🗑 Удаление FAQ через команду `/delete_faq`

## Технологии

- Python 3.10+
- python-telegram-bot 20.7
- SQLite

## Установка и запуск

```bash
# 1. Клонировать репозиторий
git clone https://github.com/твой-username/HSE_Adaptation_Bot.git

# 2. Перейти в папку
cd HSE_Adaptation_Bot

# 3. Создать виртуальное окружение
python -m venv venv

# 4. Активировать окружение
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# 5. Установить зависимости
pip install -r requirements.txt

# 6. Создать файл .env (обязательно!)
echo BOT_TOKEN=твой_токен > .env
echo ADMIN_IDS=твой_telegram_id >> .env

# 7. Наполнить базу данных
python seed_data.py

# 8. Запустить бота
python main.py