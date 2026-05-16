from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton

def get_main_keyboard():
    """Главная клавиатура с кнопками (видны в любой теме)"""
    buttons = [
        [KeyboardButton("📚 Категории")],
        [KeyboardButton("🔍 Задать вопрос")],
        [KeyboardButton("⭐ Популярные вопросы")],
        [KeyboardButton("❓ Помощь")]
    ]
    return ReplyKeyboardMarkup(buttons, resize_keyboard=True)

def get_admin_keyboard():
    """Админ-клавиатура"""
    buttons = [
        [KeyboardButton("📊 Статистика")],
        [KeyboardButton("➕ Добавить FAQ")],
        [KeyboardButton("🗑 Удалить FAQ")],
        [KeyboardButton("📋 Список FAQ")],
        [KeyboardButton("◀️ Назад")]
    ]
    return ReplyKeyboardMarkup(buttons, resize_keyboard=True)

def get_categories_keyboard(categories):
    """Клавиатура с категориями"""
    category_emojis = {
        "Стипендия": "💰",
        "Документы и справки": "📄",
        "Учебные платформы и цифровые ресурсы": "💻",
        "Курсовые и практика": "📚",
        "Система оценивания": "📊",
        "Сессия и пересдачи": "🎓",
        "Учебное расписание": "📅",
        "Корпуса и аудитории": "🏛️",
        "Внеучебная деятельность": "🎉",
        "Общежитие": "🏠",
        "Контакты и помощь": "📞"
    }
    
    keyboard = []
    for cat_id, name, desc in categories:
        emoji = category_emojis.get(name, "📌")
        keyboard.append([InlineKeyboardButton(f"{emoji} {name}", callback_data=f"cat_{cat_id}")])
    
    keyboard.append([InlineKeyboardButton("◀️ НАЗАД ◀️", callback_data="back_to_main")])
    return InlineKeyboardMarkup(keyboard)

def get_faq_keyboard(faqs):
    """Клавиатура с вопросами FAQ"""
    keyboard = []
    for faq_id, question, answer in faqs:
        short_question = question[:45] + "..." if len(question) > 45 else question
        keyboard.append([InlineKeyboardButton(f"❓ {short_question}", callback_data=f"faq_{faq_id}")])
    
    keyboard.append([InlineKeyboardButton("◀️  НАЗАД  ◀️", callback_data="back_to_categories")])
    return InlineKeyboardMarkup(keyboard)

def get_feedback_keyboard(request_id):
    """Клавиатура для обратной связи"""
    keyboard = [
        [
            InlineKeyboardButton("✅ ПОЛЕЗНО", callback_data=f"helpful_{request_id}"),
            InlineKeyboardButton("❌ НЕ ПОЛЕЗНО", callback_data=f"unhelpful_{request_id}")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)