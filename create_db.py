import sqlite3
import logging
from config import DATABASE_NAME, SEARCH_MIN_SCORE

logger = logging.getLogger(__name__)


def init_db():
    """Создание всех таблиц базы данных"""
    conn = None
    try:
        conn = sqlite3.connect(DATABASE_NAME)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_interaction TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                category_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                description TEXT,
                emoji TEXT DEFAULT '📌'
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS faq (
                faq_id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE CASCADE
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS keywords (
                keyword_id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT UNIQUE NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS faq_keywords (
                faq_id INTEGER NOT NULL,
                keyword_id INTEGER NOT NULL,
                PRIMARY KEY (faq_id, keyword_id),
                FOREIGN KEY (faq_id) REFERENCES faq(faq_id) ON DELETE CASCADE,
                FOREIGN KEY (keyword_id) REFERENCES keywords(keyword_id) ON DELETE CASCADE
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_requests (
                request_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                request_text TEXT NOT NULL,
                matched_faq_id INTEGER,
                found BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (matched_faq_id) REFERENCES faq(faq_id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS feedback (
                feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id INTEGER NOT NULL,
                is_helpful BOOLEAN NOT NULL,
                comment TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (request_id) REFERENCES user_requests(request_id) ON DELETE CASCADE
            )
        ''')

        conn.commit()
        logger.info("База данных инициализирована успешно")
        print("✅ База данных инициализирована")
    except sqlite3.Error as e:
        logger.error(f"Ошибка при инициализации БД: {e}")
        raise
    finally:
        if conn:
            conn.close()


def get_or_create_user(telegram_id, username, first_name, last_name):
    """
    Получение или создание пользователя. 
    Возвращает user_id или None при ошибке.
    """

    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT user_id FROM users WHERE telegram_id = ?", (telegram_id,))
            user = cursor.fetchone()
            if user:
                user_id = user[0]
                cursor.execute(
                    "UPDATE users SET last_interaction = CURRENT_TIMESTAMP WHERE user_id = ?",
                    (user_id,)
                )
                conn.commit()
            else:
                cursor.execute(
                    "INSERT INTO users (telegram_id, username, first_name, last_name) VALUES (?, ?, ?, ?)",
                    (telegram_id, username, first_name, last_name)
                )
                conn.commit()
                user_id = cursor.lastrowid
            return user_id
    except sqlite3.Error as e:
        logger.error(f"Ошибка при получении/создании пользователя {telegram_id}: {e}")
        return None


def get_all_categories():
    """
    Получение списка всех категорий. 
    Возвращает список или [].
    """

    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT category_id, name, emoji, description FROM categories ORDER BY name")
            return cursor.fetchall()
    except sqlite3.Error as e:
        logger.error(f"Ошибка при получении категорий: {e}")
        return []


def get_faq_by_category(category_id):
    """
    Получение FAQ по категории. 
    Возвращает список или [].
    """

    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT faq_id, question, answer FROM faq WHERE category_id = ? AND is_active = 1",
                (category_id,)
            )
            return cursor.fetchall()
    except sqlite3.Error as e:
        logger.error(f"Ошибка при получении FAQ для категории {category_id}: {e}")
        return []


def get_faq_by_id(faq_id):
    """
    Получение одной записи FAQ по ID. 
    Возвращает кортеж или None.
    """

    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT question, answer FROM faq WHERE faq_id = ? AND is_active = 1",
                (faq_id,)
            )
            return cursor.fetchone()
    except sqlite3.Error as e:
        logger.error(f"Ошибка при получении FAQ {faq_id}: {e}")
        return None


def search_answer(query_text):
    """
    Поиск ответа по тексту запроса.
    Возвращает (faq_id, question, answer, score) или None.
    """
    query_lower = query_text.lower().strip()
    if not query_lower:
        return None

    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT DISTINCT
                    f.faq_id,
                    f.question,
                    f.answer,
                    GROUP_CONCAT(k.word) as keywords
                FROM faq f
                LEFT JOIN faq_keywords fk ON f.faq_id = fk.faq_id
                LEFT JOIN keywords k ON fk.keyword_id = k.keyword_id
                WHERE f.is_active = 1
                GROUP BY f.faq_id
            ''')
            all_faqs = cursor.fetchall()

        best_match = None
        best_score = 0

        for faq_id, question, answer, keywords_str in all_faqs:
            score = 0
            question_lower = question.lower()

            if query_lower == question_lower:
                score += 100
            elif question_lower in query_lower:
                score += 50
            elif query_lower in question_lower:
                score += 30

            if keywords_str:
                for keyword in keywords_str.split(','):
                    keyword_lower = keyword.lower().strip()
                    if keyword_lower and keyword_lower in query_lower:
                        score += 20
                    for word in query_lower.split():
                        if len(word) > 3 and word in keyword_lower:
                            score += 10

            if score > best_score:
                best_score = score
                best_match = (faq_id, question, answer, score)

        if best_match and best_score >= SEARCH_MIN_SCORE:
            return best_match
        return None

    except sqlite3.Error as e:
        logger.error(f"Ошибка при поиске ответа: {e}")
        return None


def save_user_request(user_id, request_text, found, matched_faq_id=None):
    """
    Сохранение запроса пользователя. 
    Возвращает request_id или None.
    """

    if user_id is None:
        logger.warning("Попытка сохранить запрос без user_id")
        return None
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO user_requests (user_id, request_text, found, matched_faq_id) VALUES (?, ?, ?, ?)",
                (user_id, request_text, found, matched_faq_id)
            )
            conn.commit()
            return cursor.lastrowid
    except sqlite3.Error as e:
        logger.error(f"Ошибка при сохранении запроса пользователя {user_id}: {e}")
        return None


def save_feedback(request_id, is_helpful, comment=None):
    """
    Сохранение обратной связи. 
    Возвращает True при успехе.
    """

    if request_id is None:
        return False
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO feedback (request_id, is_helpful, comment) VALUES (?, ?, ?)",
                (request_id, is_helpful, comment)
            )
            conn.commit()
            return True
    except sqlite3.Error as e:
        logger.error(f"Ошибка при сохранении обратной связи для запроса {request_id}: {e}")
        return False


def update_feedback_comment(request_id, comment):
    """Обновление комментария в обратной связи. Возвращает True при успехе."""
    if request_id is None:
        return False
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE feedback SET comment = ? WHERE request_id = ?",
                (comment, request_id)
            )
            conn.commit()
            return True
    except sqlite3.Error as e:
        logger.error(f"Ошибка при обновлении комментария для запроса {request_id}: {e}")
        return False


def add_category(name, description=None, emoji=None):
    """
    Добавление категории. 
    Возвращает True при успехе, False если уже существует.
    """

    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO categories (name, description, emoji) VALUES (?, ?, ?)",
                (name, description, emoji)
            )
            conn.commit()
            return True
    except sqlite3.IntegrityError:
        return False
    except sqlite3.Error as e:
        logger.error(f"Ошибка при добавлении категории '{name}': {e}")
        return False


def add_faq(category_id, question, answer, keywords=None):
    """
    Добавление FAQ. 
    Возвращает faq_id или None при ошибке.
    """

    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO faq (category_id, question, answer) VALUES (?, ?, ?)",
                (category_id, question, answer)
            )
            faq_id = cursor.lastrowid

            if keywords:
                for kw in keywords:
                    kw_lower = kw.lower().strip()
                    if not kw_lower:
                        continue
                    cursor.execute("INSERT OR IGNORE INTO keywords (word) VALUES (?)", (kw_lower,))
                    cursor.execute("SELECT keyword_id FROM keywords WHERE word = ?", (kw_lower,))
                    row = cursor.fetchone()
                    if row:
                        cursor.execute(
                            "INSERT OR IGNORE INTO faq_keywords (faq_id, keyword_id) VALUES (?, ?)",
                            (faq_id, row[0])
                        )

            conn.commit()
            return faq_id
    except sqlite3.Error as e:
        logger.error(f"Ошибка при добавлении FAQ: {e}")
        return None

def update_category(category_id, new_name, new_description=None, new_emoji=None):
    """
    Обновление категории по ID.
    Возвращает True при успехе, False при ошибке.
    """
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()

            if new_description is not None and new_emoji is not None:
                cursor.execute(
                    "UPDATE categories SET name = ?, description = ?, emoji = ? WHERE category_id = ?",
                    (new_name, new_description, new_emoji, category_id)
                )
            elif new_description is not None:
                cursor.execute(
                    "UPDATE categories SET name = ?, description = ? WHERE category_id = ?",
                    (new_name, new_description, category_id)
                )
            elif new_emoji is not None:
                cursor.execute(
                    "UPDATE categories SET name = ?, emoji = ? WHERE category_id = ?",
                    (new_name, new_emoji, category_id)
                )
            else:
                cursor.execute(
                    "UPDATE categories SET name = ? WHERE category_id = ?",
                    (new_name, category_id)
                )
            
            conn.commit()
            return True
    except sqlite3.Error as e:
        logger.error(f"Ошибка при обновлении категории {category_id}: {e}")
        return False


def update_faq(faq_id, new_question, new_answer, new_keywords=None):
    """
    Обновление FAQ по ID.
    Возвращает True при успехе, False при ошибке.
    """
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()

            cursor.execute(
                "UPDATE faq SET question = ?, answer = ?, updated_at = CURRENT_TIMESTAMP WHERE faq_id = ?",
                (new_question, new_answer, faq_id)
            )

            if new_keywords is not None:
                cursor.execute("DELETE FROM faq_keywords WHERE faq_id = ?", (faq_id,))

                for kw in new_keywords:
                    kw_lower = kw.lower().strip()
                    if not kw_lower:
                        continue
                    cursor.execute("INSERT OR IGNORE INTO keywords (word) VALUES (?)", (kw_lower,))
                    cursor.execute("SELECT keyword_id FROM keywords WHERE word = ?", (kw_lower,))
                    row = cursor.fetchone()
                    if row:
                        cursor.execute(
                            "INSERT OR IGNORE INTO faq_keywords (faq_id, keyword_id) VALUES (?, ?)",
                            (faq_id, row[0])
                        )
            
            conn.commit()
            return True
    except sqlite3.Error as e:
        logger.error(f"Ошибка при обновлении FAQ {faq_id}: {e}")
        return False


def get_category_by_id(category_id):
    """
    Получение категории по ID.
    Возвращает (category_id, name, description, emoji) или None.
    """
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT category_id, name, description, emoji FROM categories WHERE category_id = ?",
                (category_id,)
            )
            return cursor.fetchone()
    except sqlite3.Error as e:
        logger.error(f"Ошибка при получении категории {category_id}: {e}")
        return None

def delete_faq(faq_id):
    """
    Удаление FAQ. 
    Возвращает True при успехе.
    """

    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM faq WHERE faq_id = ?", (faq_id,))
            conn.commit()
            return True
    except sqlite3.Error as e:
        logger.error(f"Ошибка при удалении FAQ {faq_id}: {e}")
        return False


def get_statistics():
    """
    Получение статистики. 
    Возвращает словарь или None при ошибке.
    """
    
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM users")
            total_users = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM user_requests")
            total_requests = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM user_requests WHERE found = 1")
            found_requests = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM feedback WHERE is_helpful = 1")
            positive_feedback = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM feedback WHERE is_helpful = 0")
            negative_feedback = cursor.fetchone()[0]

            cursor.execute('''
                SELECT request_text, COUNT(*) as cnt
                FROM user_requests
                GROUP BY request_text
                ORDER BY cnt DESC
                LIMIT 10
            ''')
            popular_requests = cursor.fetchall()

        return {
            "total_users": total_users,
            "total_requests": total_requests,
            "found_requests": found_requests,
            "positive_feedback": positive_feedback,
            "negative_feedback": negative_feedback,
            "popular_requests": popular_requests
        }
    except sqlite3.Error as e:
        logger.error(f"Ошибка при получении статистики: {e}")
        return None


def get_popular_requests(limit=7):
    """Получение топа популярных запросов с найденными ответами."""

    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT ur.request_text, COUNT(*) as cnt, f.question
                FROM user_requests ur
                LEFT JOIN faq f ON ur.matched_faq_id = f.faq_id
                WHERE ur.found = 1
                GROUP BY ur.matched_faq_id
                ORDER BY cnt DESC
                LIMIT ?
            ''', (limit,))
            return cursor.fetchall()
    except sqlite3.Error as e:
        logger.error(f"Ошибка при получении популярных запросов: {e}")
        return []


def get_all_faq():
    """
    Получение всех FAQ для администрирования. 
    Возвращает список или [].
    """

    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT f.faq_id, c.name, f.question, f.answer, f.is_active
                FROM faq f
                JOIN categories c ON f.category_id = c.category_id
                ORDER BY c.name, f.faq_id
            ''')
            return cursor.fetchall()
    except sqlite3.Error as e:
        logger.error(f"Ошибка при получении всех FAQ: {e}")
        return []


def get_category_id_by_name(name):
    """
    Получение ID категории по имени. 
    Возвращает ID или None.
    """

    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT category_id FROM categories WHERE name = ?", (name,))
            result = cursor.fetchone()
            return result[0] if result else None
    except sqlite3.Error as e:
        logger.error(f"Ошибка при поиске категории '{name}': {e}")
        return None


def faq_exists(question):
    """Проверка наличия FAQ с таким вопросом."""
    
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT faq_id FROM faq WHERE question = ?", (question,))
            return cursor.fetchone() is not None
    except sqlite3.Error as e:
        logger.error(f"Ошибка при проверке дубликата FAQ: {e}")
        return False