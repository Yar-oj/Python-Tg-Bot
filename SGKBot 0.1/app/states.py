from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

class Registration(StatesGroup):
    login = State() # Логин польззователя для его сохранения и передачи в бд
    password = State() # Пароль польззователя для его сохранения и передачи в бд

    checking = State() # Проверка правильности логина и пароля
    confirm = State() # Подтверждено что логин и пароль правильный

class Using(StatesGroup):
    is_logged_in = State() # Залогинился ли пользователь

class Courses(StatesGroup):
    AllCources = State() # Все курсы предложенные пользователю
    Selected_Cource = State() # Выбраный пользователем курс

    Selecting_course = State()  # пользователь видит список курсов
    Course_selected = State()  # пользователь выбрал курс
    AllTasks = State()
    Selecting_task = State()

class Deadlines(StatesGroup):
    all_deadlines = State()
    selecting_deadlines = State()
    selected_deadlines = State()

