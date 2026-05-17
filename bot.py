import logging
from telegram import Update
from telegram.ext import ContextTypes
from config import ADMIN_IDS
from create_db import (
    get_or_create_user, get_all_categories, get_faq_by_category, get_faq_by_id,
    search_answer, save_user_request, save_feedback, update_feedback_comment,
    get_statistics, get_popular_requests, add_faq, delete_faq, get_all_faq,
    get_category_id_by_name, faq_exists, update_category, update_faq, get_category_by_id
)
from keyboards import (
    get_main_keyboard, get_admin_keyboard, get_categories_keyboard,
    get_faq_keyboard, get_feedback_keyboard
)

logger = logging.getLogger(__name__)


def _ensure_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Гарантирует наличие user_id в context.user_data.
    Если пользователь не вызывал /start, создаёт запись автоматически.
    Возвращает user_id или None при ошибке БД.
    """
    user_id = context.user_data.get('db_user_id')
    if user_id is None:
        user = update.effective_user
        user_id = get_or_create_user(
            telegram_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name
        )
        if user_id:
            context.user_data['db_user_id'] = user_id
    return user_id


# Команды
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    user_id = get_or_create_user(
        telegram_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    if user_id:
        context.user_data['db_user_id'] = user_id
    else:
        logger.warning(f"Не удалось создать/получить пользователя {user.id}")

    is_admin = user.id in ADMIN_IDS

    welcome_text = (
        f"🎓 *ДОБРО ПОЖАЛОВАТЬ В HSE_Perm_HelperBot!* 🎓\n\n"
        f"*Привет, {user.first_name}!* 👋\n\n"
        "Я — твой виртуальный помощник по учёбе в НИУ ВШЭ — Пермь.\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "📌 *ЧТО Я УМЕЮ:*\n\n"
        "🔍 *Искать ответы по ключевым словам*\n"
        "   Просто напиши свой вопрос — я найду ответ в базе знаний\n"
        "📚 *Отвечать на вопросы по категориям*\n"
        "   Выбери тему: стипендия, расписание, документы и другое\n"
        "⭐ *Показывать популярные вопросы*\n"
        "   Смотри, что чаще всего спрашивают другие студенты\n"
        "💬 *Собирать обратную связь*\n"
        "   Оцени ответы — так я становлюсь лучше!\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "📖 *КАК НАЧАТЬ:*\n\n"
        "1️⃣ Нажми «📚 Категории» — выбери тему и вопрос\n"
        "2️⃣ Нажми «🔍 Задать вопрос» — напиши свой вопрос текстом\n"
        "3️⃣ Нажми «❓ Помощь» — прочитай полную справку\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "*Если не найдёшь ответ — напиши куратору или в учебный офис.*\n"
        "*Выбери действие на кнопках ниже!*"
    )

    if is_admin:
        welcome_text += "\n\n🔐 *ВЫ ВОШЛИ КАК АДМИНИСТРАТОР!*\nИспользуйте админ-панель для управления."
        await update.message.reply_text(
            welcome_text, parse_mode='Markdown', reply_markup=get_admin_keyboard()
        )
    else:
        await update.message.reply_text(
            welcome_text, parse_mode='Markdown', reply_markup=get_main_keyboard()
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    help_text = (
        "❓ *Помощь по использованию бота*\n\n"
        "*Основные команды:*\n"
        "/start — Начать работу\n"
        "/help — Показать эту справку\n\n"
        "*Как задать вопрос:*\n"
        "1️⃣ Нажми кнопку «📚 Категории» и выбери нужный раздел\n"
        "2️⃣ Нажми «🔍 Задать вопрос» и напиши свой вопрос текстом\n"
        "3️⃣ Нажми «⭐ Популярные вопросы» для просмотра частых запросов\n\n"
        "*После получения ответа* ты сможешь оценить его полезность — "
        "это поможет улучшить базу знаний.\n\n"
        "Если не нашёл ответ — обратись к куратору или в учебный офис."
    )
    await update.message.reply_text(help_text, parse_mode='Markdown')


# Обработка текстовых сообщений
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка всех текстовых сообщений"""
    text = update.message.text
    user = update.effective_user
    is_admin = user.id in ADMIN_IDS

    user_id = _ensure_user(update, context)

    # Кнопки главного меню
    if text == "📚 Категории":
        await show_categories(update, context)
        return

    if text == "🔍 Задать вопрос":
        context.user_data['awaiting_question'] = True
        await update.message.reply_text(
            "✏️ Напиши свой вопрос текстом.\n"
            "Я постараюсь найти ответ в базе знаний.\n\n"
            "💡 *Совет:* Чем точнее вопрос, тем лучше результат!",
            parse_mode='Markdown'
        )
        return

    if text == "⭐ Популярные вопросы":
        await show_popular(update, context)
        return

    if text == "❓ Помощь":
        await help_command(update, context)
        return

    # Кнопки административного меню
    if is_admin:
        if text == "📊 Статистика":
            await admin_stats(update, context)
            return
        if text == "➕ Добавить FAQ":
            context.user_data['awaiting_faq_category'] = True
            await update.message.reply_text(
                "📝 *Добавление нового FAQ*\n\n"
                "Введите название КАТЕГОРИИ (должна существовать в базе):\n"
                "Например: Стипендия, Документы и справки",
                parse_mode='Markdown'
            )
            return
        if text == "✏️ Редактировать FAQ":
            await show_faq_list_for_edit(update, context)
            return
        if text == "🗑 Удалить FAQ":
            await show_faq_list_for_delete(update, context)
            return
        if text == "📋 Список FAQ":
            await show_faq_list(update, context)
            return
        if text == "◀️ Назад":
            context.user_data.clear()
            await update.message.reply_text(
                "Возврат в главное меню", reply_markup=get_admin_keyboard()
            )
            return

    # Ожидание комментария к обратной связи
    if context.user_data.get('awaiting_feedback_comment'):
        comment = text.strip()
        request_id = context.user_data.get('feedback_request_id')
        if request_id and comment.lower() != "нет":
            success = update_feedback_comment(request_id, comment)
            if success:
                await update.message.reply_text("Спасибо за комментарий! Он поможет сделать бота лучше.")
            else:
                await update.message.reply_text("Комментарий получен, но не удалось сохранить. Попробуй позже.")
        else:
            await update.message.reply_text("✨ Хорошего дня!")
        context.user_data.pop('awaiting_feedback_comment', None)
        context.user_data.pop('feedback_request_id', None)
        return

    # Пошаговое добавление FAQ
    if context.user_data.get('awaiting_faq_category'):
        await add_faq_category(update, context)
        return
    if context.user_data.get('awaiting_faq_question'):
        await add_faq_question(update, context)
        return
    if context.user_data.get('awaiting_faq_answer'):
        await add_faq_answer(update, context)
        return
    if context.user_data.get('awaiting_faq_keywords'):
        await add_faq_keywords(update, context)
        return
    
    # Пошаговое редактирование FAQ
    if context.user_data.get('awaiting_faq_edit_question'):
        await edit_faq_question(update, context)
        return
    if context.user_data.get('awaiting_faq_edit_answer'):
        await edit_faq_answer(update, context)
        return
    if context.user_data.get('awaiting_faq_edit_keywords'):
        await edit_faq_keywords(update, context)
        return

    # Свободный вопрос
    if context.user_data.get('awaiting_question'):
        context.user_data['awaiting_question'] = False
        await process_free_question(update, context, text, user_id)
        return

    # Сообщение без контекста
    await update.message.reply_text(
        "Используй кнопки на клавиатуре для навигации 🔽",
        reply_markup=get_admin_keyboard() if is_admin else get_main_keyboard()
    )


# Показ категорий и популярных вопросов
async def show_categories(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать список категорий"""
    categories = get_all_categories()
    if not categories:
        await update.message.reply_text(
            "📭 Категории пока не добавлены. Зайдите позже."
        )
        return
    await update.message.reply_text(
        "📚 *Выбери категорию вопроса:*",
        parse_mode='Markdown',
        reply_markup=get_categories_keyboard(categories)
    )


async def show_popular(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать реальный топ популярных вопросов из базы запросов"""
    popular = get_popular_requests(limit=7)

    if not popular:
        # Если запросов ещё нет — показываем категории как отправную точку
        categories = get_all_categories()
        if not categories:
            await update.message.reply_text("⭐ Популярных вопросов пока нет.")
            return
        text = (
            "⭐ *Популярные вопросы*\n\n"
            "Пока запросов немного. Вот основные темы, по которым чаще всего спрашивают:\n\n"
        )
        for _, name, desc in categories[:5]:
            text += f"• *{name}*\n"
        text += "\nНажми «📚 Категории», чтобы выбрать нужный раздел."
        await update.message.reply_text(text, parse_mode='Markdown')
        return

    text = "⭐ *Топ популярных вопросов:*\n\n"
    for i, (req_text, cnt, faq_question) in enumerate(popular, 1):
        display = faq_question if faq_question else req_text
        text += f"{i}. {display[:70]} — *{cnt}* раз(а)\n"

    text += "\nНажми «📚 Категории», чтобы найти ответ."
    await update.message.reply_text(text, parse_mode='Markdown')


# Обработка свободного вопроса
async def process_free_question(
    update: Update, context: ContextTypes.DEFAULT_TYPE, question: str, user_id
):
    """Поиск ответа на свободный текстовый вопрос"""
    await update.message.reply_text("🔍 Ищу ответ...")

    try:
        result = search_answer(question)
    except Exception as e:
        logger.error(f"Неожиданная ошибка при поиске: {e}")
        await update.message.reply_text(
            "⚠️ Произошла ошибка при поиске. Попробуй ещё раз или выбери категорию."
        )
        return

    if result:
        faq_id, faq_question, answer, score = result
        request_id = save_user_request(user_id, question, True, faq_id)
        if request_id:
            context.user_data['last_request_id'] = request_id

        response = f"✅ *Найден ответ:*\n\n❓ *{faq_question}*\n\n📝 {answer}"
        await update.message.reply_text(
            response,
            parse_mode='Markdown',
            reply_markup=get_feedback_keyboard(request_id) if request_id else None
        )
    else:
        save_user_request(user_id, question, False)
        response = (
            "😔 *К сожалению, я не нашёл ответ на твой вопрос.*\n\n"
            "Вот что можно сделать:\n"
            "1️⃣ Попробуй переформулировать вопрос\n"
            "2️⃣ Выбери категорию из меню «📚 Категории»\n"
            "3️⃣ Обратись к куратору или в учебный офис\n\n"
            "Твой вопрос сохранён — мы добавим ответ в следующих обновлениях!"
        )
        await update.message.reply_text(response, parse_mode='Markdown')


# Обработка callback-кнопок
async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка нажатий инлайн-кнопок"""
    query = update.callback_query
    await query.answer()
    data = query.data

    user_id = _ensure_user(update, context)

    try:
        if data.startswith("cat_"):
            category_id = int(data.split("_")[1])
            faqs = get_faq_by_category(category_id)
            if not faqs:
                await query.edit_message_text("📭 В этой категории пока нет вопросов.")
                return
            await query.edit_message_text(
                "❓ *Выбери вопрос:*",
                parse_mode='Markdown',
                reply_markup=get_faq_keyboard(faqs)
            )

        elif data.startswith("faq_"):
            faq_id = int(data.split("_")[1])
            result = get_faq_by_id(faq_id)
            if not result:
                await query.edit_message_text("❌ Запись не найдена или была удалена.")
                return
            question, answer = result
            response = f"❓ *{question}*\n\n📝 {answer}"
            request_id = save_user_request(user_id, question, True, faq_id) if user_id else None
            if request_id:
                context.user_data['last_request_id'] = request_id

            try:
                await query.edit_message_text(
                    response,
                    parse_mode='Markdown',
                    reply_markup=get_feedback_keyboard(request_id) if request_id else None
                )
            except Exception:
                await query.message.reply_text(
                    response,
                    parse_mode='Markdown',
                    reply_markup=get_feedback_keyboard(request_id) if request_id else None
                )

        elif data.startswith("helpful_"):
            request_id = int(data.split("_")[1])
            save_feedback(request_id, True)
            context.user_data['feedback_request_id'] = request_id
            context.user_data['awaiting_feedback_comment'] = True
            await query.edit_message_text(
                "🙏 Спасибо за оценку!\n\n"
                "Если хочешь оставить комментарий — напиши его.\n"
                "Если нет — напиши «Нет»."
            )

        elif data.startswith("unhelpful_"):
            request_id = int(data.split("_")[1])
            save_feedback(request_id, False)
            context.user_data['feedback_request_id'] = request_id
            context.user_data['awaiting_feedback_comment'] = True
            await query.edit_message_text(
                "😔 Жаль, что ответ не помог.\n\n"
                "Пожалуйста, напиши, чего не хватало или какой ответ ты ожидал.\n"
                "Если комментарий не нужен — напиши «Нет»."
            )

        elif data == "back_to_categories":
            await show_categories_callback(update, context)

        elif data == "back_to_main":
            user = update.effective_user
            is_admin = user.id in ADMIN_IDS
            await query.edit_message_text("🏠 *Главное меню*", parse_mode='Markdown')
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="Используй кнопки на клавиатуре:",
                    reply_markup=get_admin_keyboard() if is_admin else get_main_keyboard()
                )

    except (ValueError, IndexError) as e:
        logger.error(f"Ошибка разбора callback_data '{data}': {e}")
        await query.edit_message_text("⚠️ Произошла ошибка. Попробуй ещё раз.")
    except Exception as e:
        logger.error(f"Неожиданная ошибка в handle_callback: {e}")
        try:
            await query.edit_message_text("⚠️ Что-то пошло не так. Попробуй ещё раз.")
        except Exception:
            pass


async def show_categories_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать категории через callback (редактирование сообщения)"""
    categories = get_all_categories()
    if categories:
        await update.callback_query.edit_message_text(
            "📚 *Выбери категорию вопроса:*",
            parse_mode='Markdown',
            reply_markup=get_categories_keyboard(categories)
        )
    else:
        await update.callback_query.edit_message_text("📭 Категории пока не добавлены.")


# Административные функции
async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать статистику администратору"""
    stats = get_statistics()
    if not stats:
        await update.message.reply_text("⚠️ Не удалось получить статистику. Проверь базу данных.")
        return

    found_percent = (
        stats['found_requests'] / stats['total_requests'] * 100
        if stats['total_requests'] > 0 else 0
    )
    total_fb = stats['positive_feedback'] + stats['negative_feedback']
    positive_percent = (
        stats['positive_feedback'] / total_fb * 100
        if total_fb > 0 else 0
    )

    text = (
        "📊 *СТАТИСТИКА БОТА*\n\n"
        f"👥 *Пользователи:* {stats['total_users']}\n"
        f"💬 *Всего запросов:* {stats['total_requests']}\n"
        f"✅ *Найдено ответов:* {stats['found_requests']} ({found_percent:.1f}%)\n"
        f"👍 *Положительных оценок:* {stats['positive_feedback']}\n"
        f"👎 *Отрицательных оценок:* {stats['negative_feedback']}\n"
        f"📈 *Удовлетворённость:* {positive_percent:.1f}%\n\n"
        "*🔝 ТОП-5 популярных запросов:*\n"
    )

    popular = stats.get('popular_requests', [])
    if popular:
        for i, (req, cnt) in enumerate(popular[:5], 1):
            text += f"{i}. \"{req[:40]}\" — {cnt} раз(а)\n"
    else:
        text += "Пока нет ни одного запроса.\n"

    await update.message.reply_text(text, parse_mode='Markdown')


async def show_faq_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать полный список FAQ для администратора"""
    faqs = get_all_faq()
    if not faqs:
        await update.message.reply_text("📭 FAQ список пуст.")
        return

    messages = []
    current_message = "*📋 Список всех FAQ:*\n\n"
    count = 0

    for faq_id, category, question, answer, is_active in faqs:
        status = "✅" if is_active else "❌"
        line = f"{status} *[{category}]* {question[:60]}... (ID: `{faq_id}`)\n"
        if len(current_message + line) > 3900:
            messages.append(current_message)
            current_message = "*📋 Список всех FAQ (продолжение):*\n\n"
        current_message += line
        count += 1

    if current_message:
        messages.append(current_message)

    for msg in messages:
        await update.message.reply_text(msg, parse_mode='Markdown')

    await update.message.reply_text(f"📊 *Всего записей:* {count}", parse_mode='Markdown')


async def show_faq_list_for_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать список FAQ с ID для удаления"""
    faqs = get_all_faq()
    if not faqs:
        await update.message.reply_text("Нет FAQ для удаления.")
        return

    text = "🗑 *Выбери ID для удаления:*\n\n"
    for faq_id, category, question, answer, is_active in faqs[:20]:
        text += f"ID: `{faq_id}` — [{category}] {question[:50]}...\n"

    text += "\nВведи команду в формате:\n`/delete_faq 123`\n(где 123 — ID вопроса)"
    await update.message.reply_text(text, parse_mode='Markdown')


async def delete_faq_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /delete_faq <id>"""
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        await update.message.reply_text("⛔ У вас нет прав администратора.")
        return

    if not context.args:
        await update.message.reply_text(
            "❌ *Не указан ID для удаления.*\n\n"
            "Используй: `/delete_faq <id>`\n"
            "Пример: `/delete_faq 42`",
            parse_mode='Markdown'
        )
        return

    try:
        faq_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text(
            "❌ *Неверный формат ID.* ID должен быть целым числом.\n"
            "Используй: `/delete_faq 42`",
            parse_mode='Markdown'
        )
        return

    result = get_faq_by_id(faq_id)
    if not result:
        await update.message.reply_text(
            f"❌ *FAQ с ID {faq_id} не найден.*\n"
            "Нажми «🗑 Удалить FAQ», чтобы увидеть список существующих ID.",
            parse_mode='Markdown'
        )
        return

    question_preview = result[0][:50] + ("..." if len(result[0]) > 50 else "")
    success = delete_faq(faq_id)
    if success:
        await update.message.reply_text(
            f"✅ *FAQ успешно удалён!*\n\n"
            f"📋 ID: `{faq_id}`\n"
            f"❓ Вопрос: {question_preview}",
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text(
            "⚠️ Не удалось удалить запись. Проверь базу данных.",
            parse_mode='Markdown'
        )

# Пошаговое добавление FAQ
async def add_faq_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Шаг 1: получение названия категории"""
    category_name = update.message.text.strip()
    if not category_name:
        await update.message.reply_text("Название категории не может быть пустым. Введи ещё раз.")
        return

    context.user_data['new_faq_category'] = category_name
    context.user_data['awaiting_faq_question'] = True
    context.user_data['awaiting_faq_category'] = False
    await update.message.reply_text(
        f"Категория: *{category_name}*\n\nТеперь введите текст ВОПРОСА:",
        parse_mode='Markdown'
    )


async def add_faq_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Шаг 2: получение текста вопроса"""
    question_text = update.message.text.strip()
    if not question_text:
        await update.message.reply_text("Текст вопроса не может быть пустым. Введи ещё раз.")
        return

    context.user_data['new_faq_question'] = question_text
    context.user_data['awaiting_faq_answer'] = True
    context.user_data['awaiting_faq_question'] = False
    preview = question_text[:100] + ("..." if len(question_text) > 100 else "")
    await update.message.reply_text(
        f"Вопрос: *{preview}*\n\nТеперь введите текст ОТВЕТА:",
        parse_mode='Markdown'
    )


async def add_faq_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Шаг 3: получение текста ответа"""
    answer_text = update.message.text.strip()
    if not answer_text:
        await update.message.reply_text("Текст ответа не может быть пустым. Введи ещё раз.")
        return

    context.user_data['new_faq_answer'] = answer_text
    context.user_data['awaiting_faq_keywords'] = True
    context.user_data['awaiting_faq_answer'] = False
    await update.message.reply_text(
        "Ответ сохранён.\n\n"
        "Теперь введите КЛЮЧЕВЫЕ СЛОВА через запятую для улучшения поиска.\n"
        "Например: стипендия, деньги, выплата\n\n"
        "Если ключевые слова не нужны — напиши «нет».",
        parse_mode='Markdown'
    )


async def add_faq_keywords(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Шаг 4: получение ключевых слов и сохранение FAQ"""
    keywords_text = update.message.text.strip()
    category_name = context.user_data.get('new_faq_category')
    question_text = context.user_data.get('new_faq_question')
    answer_text = context.user_data.get('new_faq_answer')

    if not category_name or not question_text or not answer_text:
        await update.message.reply_text("❌ Ошибка: данные потеряны. Начни заново через меню.")
        context.user_data.clear()
        return

    category_id = get_category_id_by_name(category_name)
    if not category_id:
        await update.message.reply_text(
            f"❌ Категория «{category_name}» не найдена в базе данных.\n"
            "Проверь название и начни заново."
        )
        context.user_data.clear()
        return

    # Проверка на дубликат
    if faq_exists(question_text):
        await update.message.reply_text(
            f"⚠️ Вопрос «{question_text[:50]}...» уже существует в базе данных.\n"
            "Добавление отменено."
        )
        context.user_data.clear()
        return

    keywords = None
    if keywords_text.lower() != "нет" and keywords_text:
        keywords = [kw.strip() for kw in keywords_text.split(',') if kw.strip()]

    faq_id = add_faq(category_id, question_text, answer_text, keywords)

    if faq_id:
        preview_q = question_text[:80] + ("..." if len(question_text) > 80 else "")
        kw_display = ", ".join(keywords) if keywords else "не указаны"
        await update.message.reply_text(
            f"✅ *FAQ успешно добавлен!*\n\n"
            f"📁 Категория: {category_name}\n"
            f"❓ Вопрос: {preview_q}\n"
            f"🔑 Ключевые слова: {kw_display}\n\n"
            f"ID записи: `{faq_id}`",
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text(
            "⚠️ Не удалось сохранить FAQ. Проверь базу данных и попробуй снова."
        )

    context.user_data.clear()

# Редактирование FAQ
async def show_faq_list_for_edit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать список FAQ с ID для редактирования"""
    faqs = get_all_faq()
    if not faqs:
        await update.message.reply_text("Нет FAQ для редактирования.")
        return

    text = "✏️ *Выбери ID для редактирования:*\n\n"
    for faq_id, category, question, answer, is_active in faqs[:20]:
        text += f"ID: `{faq_id}` — [{category}] {question[:50]}...\n"

    text += "\nВведи команду в формате:\n`/edit_faq 123`\n(где 123 — ID вопроса)"
    await update.message.reply_text(text, parse_mode='Markdown')


async def edit_faq_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /edit_faq <id> — начало редактирования FAQ"""
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        await update.message.reply_text("⛔ У вас нет прав администратора.")
        return

    if not context.args:
        await update.message.reply_text(
            "❌ *Не указан ID для редактирования.*\n\n"
            "Используй: `/edit_faq <id>`\n"
            "Пример: `/edit_faq 42`",
            parse_mode='Markdown'
        )
        return

    try:
        faq_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text(
            "❌ *Неверный формат ID.* ID должен быть целым числом.\n"
            "Используй: `/edit_faq 42`",
            parse_mode='Markdown'
        )
        return

    result = get_faq_by_id(faq_id)
    if not result:
        await update.message.reply_text(
            f"❌ *FAQ с ID {faq_id} не найден.*\n"
            "Нажми «✏️ Редактировать FAQ», чтобы увидеть список существующих ID.",
            parse_mode='Markdown'
        )
        return

    context.user_data['editing_faq_id'] = faq_id
    context.user_data['awaiting_faq_edit_question'] = True
    
    old_question, old_answer = result
    preview_q = old_question[:80] + ("..." if len(old_question) > 80 else "")
    
    await update.message.reply_text(
        f"✏️ *Редактирование FAQ ID: {faq_id}*\n\n"
        f"Текущий вопрос: *{preview_q}*\n\n"
        "Введите НОВЫЙ текст вопроса (или напиши «нет», чтобы оставить без изменений):",
        parse_mode='Markdown'
    )


async def edit_faq_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Шаг 2: получение нового вопроса"""
    question_text = update.message.text.strip()
    faq_id = context.user_data.get('editing_faq_id')
    
    if not faq_id:
        await update.message.reply_text("❌ Ошибка: данные потеряны. Начни заново через меню.")
        context.user_data.clear()
        return

    if question_text.lower() != "нет":
        context.user_data['edit_new_question'] = question_text
    else:
        context.user_data['edit_new_question'] = None
    
    context.user_data['awaiting_faq_edit_answer'] = True
    context.user_data['awaiting_faq_edit_question'] = False
    
    old_result = get_faq_by_id(faq_id)
    old_answer = old_result[1] if old_result else ""
    preview_a = old_answer[:80] + ("..." if len(old_answer) > 80 else "")
    
    await update.message.reply_text(
        f"Текущий ответ: *{preview_a}*\n\n"
        "Введите НОВЫЙ текст ответа (или напиши «нет», чтобы оставить без изменений):",
        parse_mode='Markdown'
    )


async def edit_faq_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Шаг 3: получение нового ответа"""
    answer_text = update.message.text.strip()
    faq_id = context.user_data.get('editing_faq_id')
    
    if not faq_id:
        await update.message.reply_text("❌ Ошибка: данные потеряны. Начни заново через меню.")
        context.user_data.clear()
        return
    
    if answer_text.lower() != "нет":
        context.user_data['edit_new_answer'] = answer_text
    else:
        context.user_data['edit_new_answer'] = None
    
    context.user_data['awaiting_faq_edit_keywords'] = True
    context.user_data['awaiting_faq_edit_answer'] = False
    
    await update.message.reply_text(
        "Теперь введите НОВЫЕ КЛЮЧЕВЫЕ СЛОВА через запятую.\n"
        "Например: стипендия, деньги, выплата\n\n"
        "Если ключевые слова не нужны — напиши «нет».\n"
        "Если хочешь оставить старые — напиши «оставить».",
        parse_mode='Markdown'
    )


async def edit_faq_keywords(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Шаг 4: получение новых ключевых слов и сохранение изменений"""
    keywords_text = update.message.text.strip()
    faq_id = context.user_data.get('editing_faq_id')
    new_question = context.user_data.get('edit_new_question')
    new_answer = context.user_data.get('edit_new_answer')
    
    if not faq_id:
        await update.message.reply_text("❌ Ошибка: данные потеряны. Начни заново через меню.")
        context.user_data.clear()
        return

    old_result = get_faq_by_id(faq_id)
    if not old_result:
        await update.message.reply_text("❌ FAQ не найден. Возможно, он был удалён.")
        context.user_data.clear()
        return
    
    old_question, old_answer_db = old_result

    final_question = new_question if new_question is not None else old_question
    final_answer = new_answer if new_answer is not None else old_answer_db

    if keywords_text.lower() == "оставить":
        final_keywords = None
    elif keywords_text.lower() == "нет":
        final_keywords = []
    else:
        final_keywords = [kw.strip() for kw in keywords_text.split(',') if kw.strip()]

    if final_keywords is None:
        success = update_faq(faq_id, final_question, final_answer)
    else:
        success = update_faq(faq_id, final_question, final_answer, final_keywords)
    
    if success:
        preview_q = final_question[:80] + ("..." if len(final_question) > 80 else "")
        await update.message.reply_text(
            f"✅ *FAQ успешно обновлён!*\n\n"
            f"📋 ID: `{faq_id}`\n"
            f"❓ Вопрос: {preview_q}",
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text(
            "⚠️ Не удалось обновить FAQ. Проверь базу данных и попробуй снова.",
            parse_mode='Markdown'
        )
    
    context.user_data.clear()