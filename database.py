import sqlite3
import os


DB_FILE = "goals_tracker.db"


# Подключение и инициализация
def init_database():
    first_run = not os.path.exists(DB_FILE)
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    create_tables(conn)
    if first_run:
        add_test_data(conn)
    return conn


def create_tables(conn):
    cursor = conn.cursor()
    # Категории целей
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
    """)
    # Основная таблица целей
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT NOT NULL,
            description TEXT,
            category_id INTEGER REFERENCES categories(id),
            rating      INTEGER CHECK(rating >= 1 AND rating <= 5),
            status      TEXT DEFAULT 'Активно',
            date        TEXT DEFAULT (DATE('now')),
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()


def add_test_data(conn):
    cursor = conn.cursor()
    categories = ["Работа", "Учёба", "Личное", "Финансы", "Хобби"]
    for cat in categories:
        cursor.execute("INSERT OR IGNORE INTO categories (name) VALUES (?)", (cat,))
    test_records = [
        ("Прочитать книгу", "Прочитать 50 страниц по плану", "Личное", 4, "Активно", "2026-02-26"),
        ("Завершить проект", "Закончить модуль для клиента", "Работа", 5, "Активно", "2026-02-26"),
        ("Сделать домашку", "Математика: задания 5–10", "Учёба", 3, "Выполнено", "2026-02-25"),
        ("Утренняя пробежка", "5 км по парку", "Финансы", 4, "Активно", "2026-02-26"),
    ]
    for title, desc, cat_name, rating, status, date in test_records:
        cursor.execute("SELECT id FROM categories WHERE name = ?", (cat_name,))
        row = cursor.fetchone()
        cat_id = row["id"] if row else None
        cursor.execute("""
            INSERT OR IGNORE INTO records (title, description, category_id, rating, status, date)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title, desc, cat_id, rating, status, date))
    conn.commit()


# CRUD для целей
def get_all_records(conn, search="", status_filter="Все", category_filter="Все"):
    cursor = conn.cursor()
    query = """
        SELECT r.id, r.title, r.date, r.rating, r.status, c.name AS category
        FROM records r
        LEFT JOIN categories c ON r.category_id = c.id
        WHERE 1=1
    """
    params = []
    if search:
        query += " AND (LOWER(r.title) LIKE ? OR LOWER(r.description) LIKE ?)"
        like = f"%{search.lower()}%"
        params += [like, like]
    if status_filter != "Все":
        query += " AND r.status = ?"
        params.append(status_filter)
    if category_filter != "Все":
        query += " AND c.name = ?"
        params.append(category_filter)
    query += " ORDER BY r.date DESC, r.id DESC"
    cursor.execute(query, params)
    return cursor.fetchall()


def get_record_by_id(conn, record_id):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT r.*, c.name AS category_name
        FROM records r
        LEFT JOIN categories c ON r.category_id = c.id
        WHERE r.id = ?
    """, (record_id,))
    return cursor.fetchone()


def add_record(conn, title, description, category_id, rating, status, date):
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO records (title, description, category_id, rating, status, date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (title, description, category_id, rating, status, date))
    conn.commit()
    return cursor.lastrowid


def update_record(conn, record_id, title, description, category_id, rating, status, date):
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE records
        SET title = ?, description = ?, category_id = ?, rating = ?, status = ?, date = ?
        WHERE id = ?
    """, (title, description, category_id, rating, status, date, record_id))
    conn.commit()


def delete_record(conn, record_id):
    cursor = conn.cursor()
    cursor.execute("DELETE FROM records WHERE id = ?", (record_id,))
    conn.commit()


# Категории
def get_all_categories(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories ORDER BY name")
    return cursor.fetchall()


def add_category(conn, name):
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None


def delete_category(conn, category_id):
    cursor = conn.cursor()
    cursor.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    conn.commit()


# Статистика
def get_statistics(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) AS cnt FROM records")
    total = cursor.fetchone()["cnt"]
    cursor.execute("SELECT status, COUNT(*) AS cnt FROM records GROUP BY status")
    by_status = {row["status"]: row["cnt"] for row in cursor.fetchall()}
    cursor.execute("""
        SELECT c.name, COUNT(r.id) AS cnt
        FROM categories c
        LEFT JOIN records r ON r.category_id = c.id
        GROUP BY c.id
        ORDER BY cnt DESC
    """)
    by_category = {row["name"]: row["cnt"] for row in cursor.fetchall()}
    cursor.execute("SELECT ROUND(AVG(rating),1) AS avg_r FROM records WHERE rating IS NOT NULL")
    avg_rating = cursor.fetchone()["avg_r"] or 0.0
    return {"total": total, "by_status": by_status, "by_category": by_category, "avg_rating": avg_rating}

