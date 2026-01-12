import sqlite3 as sq
from datetime import datetime

DB_PATH = "BotUsers.db"

def init_db():
    with sq.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS BotUsers (
                UserID       INTEGER PRIMARY KEY,
                UserLogin    TEXT NOT NULL,
                UserPassword TEXT NOT NULL,
                UserCookieValue TEXT NOT NULL
            )
        """)
def init_deadline_db():
    with sq.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS Deadlines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                deadline DATETIME NOT NULL
            )
        """)


def is_user_registered(user_id: int) -> bool:
    with sq.connect(DB_PATH) as con:
        cur = con.cursor()
        cur.execute("SELECT UserLogin FROM BotUsers WHERE UserID = ?", (user_id,))
        row = cur.fetchone()
        return bool(row and row[0])

def registration(user_id: int, login: str, password: str, cookie_value: str):
    with sq.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO BotUsers (UserID, UserLogin, UserPassword, UserCookieValue) VALUES (?, ?, ?, ?)",
            (user_id, login, password, cookie_value)
        )

def loguotion(user_id: int):
    with sq.connect(DB_PATH) as con:
        con.execute("DELETE FROM BotUsers WHERE UserID = ?", (user_id,))



def check_id(user_id):
    with sq.connect(DB_PATH) as con:
        cur = con.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM BotUsers WHERE UserID = ?)", (user_id,))
        row = cur.fetchone()
        return row[0]

def get_cookie_value(user_id):
    with sq.connect("C:/Users/Yaroj/PycharmProjects/SGKBot/.venv/BotUsers.db") as con:
        cur = con.cursor()
        cur.execute("SELECT * FROM BotUsers WHERE UserID = ?", (user_id,))
        row = cur.fetchone()
        return row[3]

def get_login_password(user_id):
    with sq.connect(DB_PATH) as con:
        cur = con.cursor()
        cur.execute("SELECT * FROM BotUsers WHERE UserID = ?", (user_id,))
        row = cur.fetchone()
        print(row)
        return {"UserLogin": row[1], "UserPassword": row[2]}

def rCookie_value(user_id,NewcookieValue):
    with sq.connect(DB_PATH) as con:
        cur = con.cursor()
        cur.execute("UPDATE BotUsers SET UserCookieValue = ? WHERE UserID = ?", (NewcookieValue, user_id ))

def add_deadline(user_id, name, deadline):

    def convert_russian_date(date_str: str):
        MONTHS = {
            "января": "January",
            "февраля": "February",
            "марта": "March",
            "апреля": "April",
            "мая": "May",
            "июня": "June",
            "июля": "July",
            "августа": "August",
            "сентября": "September",
            "октября": "October",
            "ноября": "November",
            "декабря": "December"
        }
        for ru, en in MONTHS.items():
            if ru in date_str:
                date_str = date_str.replace(ru, en)
                break
        return datetime.strptime(date_str, "%d %B %Y, %H:%M")

    # Конвертация русской даты → ISO
    dt = convert_russian_date(deadline)
    if dt < datetime.now():
        return "past"

    iso_deadline = dt.strftime("%Y-%m-%d %H:%M:%S")


    with sq.connect(DB_PATH) as con:
        cur = con.cursor()

        # 1. Получаем все дедлайны пользователя
        cur.execute("""
            SELECT name, deadline FROM Deadlines
            WHERE user_id = ?
        """, (user_id,))
        rows = cur.fetchall()

        # 2. Проверяем дубли
        for existing_name, existing_deadline in rows:
            if existing_name == name and existing_deadline == iso_deadline:
                return False  # такой таск уже есть

        # 3. Добавляем, если дубля нет
        cur.execute("""
            INSERT INTO Deadlines (user_id, name, deadline)
            VALUES (?, ?, ?)
        """, (user_id, name, iso_deadline))

    return True


if __name__ == "__main__":
    init_deadline_db()