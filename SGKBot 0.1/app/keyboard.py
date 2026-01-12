from aiogram.types import ReplyKeyboardMarkup, KeyboardButton,InlineKeyboardMarkup,InlineKeyboardButton
from app.parser import take_course_list
from app.helperFunctions import normalize_tasks

logout_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [
    InlineKeyboardButton(text='Подтвердить выход', callback_data = "logout_callback")
    ]])

start_panel = ReplyKeyboardMarkup(keyboard=[
    [
        KeyboardButton(text= "Личный кабинет"), KeyboardButton(text = "Мои курсы")
    ]
], resize_keyboard = True, one_time_keyboard = True)


def create_InlineCeyboard(titles: list[str], prefix: str = "course_") -> InlineKeyboardMarkup:
    buttons = []
    for i, title in enumerate(titles):
        callback_data = f"{prefix}{i}"
        buttons.append([InlineKeyboardButton(text=title, callback_data=callback_data)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def create_task_keyboard(
    titles: list[str],
    prefix: str = "task_",
    back_callback: str = "go_back",
    page: int = 0,
    per_page: int = 32
) -> InlineKeyboardMarkup:
    """
    Генерирует клавиатуру для списка заданий:
    - обрезает текст кнопок до 64 байт
    - разбивает список на страницы (по per_page элементов)
    - добавляет кнопку 'Назад'
    """
    start = page * per_page
    end = start + per_page
    buttons = []
    titles = normalize_tasks(titles)

    for i, title in enumerate(titles[start:end], start=start):
        task =  title[0]
        callback_data = f"{prefix}{i}"
        button_text = (task)
        buttons.append([InlineKeyboardButton(text=button_text, callback_data=callback_data)])

    # Навигация по страницам
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(
            text="⬅️ Назад", callback_data=f"{prefix}page_{page - 1}"
        ))
    if end < len(titles):
        nav_row.append(InlineKeyboardButton(
            text="➡️ Вперёд", callback_data=f"{prefix}page_{page + 1}"
        ))
    if nav_row:
        buttons.append(nav_row)

    # Кнопка "Назад" к курсам
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data=back_callback)])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def dashboard_keyboard(deadlines):
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=title, callback_data=f"deadline_{i}")
            ]
            for i, (title, _) in enumerate(deadlines)
        ]
    )
    return kb