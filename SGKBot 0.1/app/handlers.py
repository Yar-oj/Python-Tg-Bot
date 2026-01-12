import asyncio
import os, sys
from asyncio import timeout
from pathlib import Path
from aiogram import F, Router,types
from aiogram.filters import Command,CommandStart,StateFilter
from aiogram.types import Message, ReplyKeyboardRemove, callback_query, CallbackQuery, InlineKeyboardMarkup, FSInputFile
from aiogram.fsm.context import FSMContext


from app.states import Registration, Using, Courses,Deadlines
from app.parser import check_logging, take_course_list, take_tasks_list, get_files,get_deadlines
from app.Database import registration, loguotion, check_id, is_user_registered, add_deadline, init_deadline_db

from pathlib import Path
import app.keyboard as kb
from app.keyboard import create_InlineCeyboard,create_task_keyboard,dashboard_keyboard
from app.helperFunctions import clean_course_title, wait_for_file
from pyparsing import empty

router = Router() # Роутер для работы с диспетчером отсюда

@router.message(CommandStart()) # Команда /Start
async def Cmd_start(message: Message):
    await message.answer('Привет, это бот для более быстрого получения заданий и курсов с сайта sgkmoodle.by 🤖')

@router.message(Command("info"))
async def info(message: Message):
    await message.answer("Сгк бот это бот для получения заданий и курсов с сайта sgkmoodle.by \n бот обеспечивает быстродействие,"
                         " но не обеспечивает возможности загрузить файлы в moodle\n"
                         " если вам не показываются все курсы вы должны зайти на сайт sgkmoodle во вкладку курсы и включить показ курсов 12 -> все")

@router.message(Command("login")) # Команда /login
async def login(message: Message, state: FSMContext):
    await message.answer("Введите логин с сайта https://Sgkmoodle.by 💬")
    await state.set_state(Registration.login) # Записываем пароль в Состояние Registration.login

@router.message(F.text,Registration.login) # Handler ловит любой текст, но работает только если State(Состояние) Registration.login выставлено действующее
async def read_login(message: Message, state: FSMContext): # Для работы с State нам нужен FSM context он хранит и работает с состояниями
    await state.update_data(login=message.text)
    await state.set_state(Registration.password) # Записываем пароль в Состояние Registration.password
    await message.answer("Введите пароль с сайта https://Sgkmoodle.by 💬")

@router.message(F.text,Registration.password) # Handler ловит любой текст, но работает только если State(Состояние) Registration.password выставлено действующее
async def read_login(message: Message, state: FSMContext):
    await state.update_data(password=message.text)
    login = (await state.get_data())['login']
    password = (await state.get_data())['password']
    await message.answer("Проверка данных, подождите немного... ⏳")

    if check_id(message.from_user.id) == 0:
        checking_logging = check_logging(login,password)
        is_logged = checking_logging["confirm"]

        if is_logged == True:
            await state.update_data(confirm = True)
            registration(message.from_user.id,login,password,checking_logging["CookieValue"])
            await message.answer("Данные подтверждены и сохранены в базу данных 💾")
            await message.answer("Поздравляю!\n Вы вошли в Moodle 🎉", reply_markup=kb.start_panel)
            await state.clear()
            await state.set_state(Using.is_logged_in)
            await state.update_data(is_logged = True)
        else:
            await state.update_data(confirm=False)
            await message.answer("Введены не верные данные ❌")
            await state.clear()
    else:
        await message.answer("Вы уже есть в базе данных ⚠️")
        await state.clear()

@router.message(Command("logout"))
async def logout(message: Message):
    user_id = message.from_user.id
    if not is_user_registered(user_id):
        await message.answer("❌ Вы не зарегистрированы. Сначала пройдите регистрацию.")
        return
    await message.answer("Подтвердите выход 📌", reply_markup=kb.logout_keyboard)

@router.callback_query(F.data == "logout_callback")
async def logout_callback(callback: CallbackQuery, state: FSMContext):
    if check_id(callback.from_user.id) == 1:
        loguotion(callback.from_user.id)
        await state.clear()
        await callback.message.answer("Вы разлогинились 🧑‍💻", reply_markup=ReplyKeyboardRemove())
        await callback.answer()
    else:
        await callback.message.answer("Вы ещё даже не залогинились, куда ты жмакаешь? ⚠️", reply_markup=ReplyKeyboardRemove())


@router.message(F.text == "Мои курсы")
async def My_courses(message: Message, state: FSMContext):
    user_id = message.from_user.id
    if not is_user_registered(user_id):
        await message.answer("❌ Вы не зарегистрированы. Сначала пройдите регистрацию.")
        return

    await message.answer("Загружаю курсы")
    titles = take_course_list(user_id)
    clearTitles = []
    for title in titles:
        clearTitles.append(clean_course_title(title))

    keyboard = kb.create_InlineCeyboard(clearTitles, prefix="course_")

    await message.answer("Пожалуйста,выберите курс: 🧑‍💻",reply_markup = keyboard)
    await state.set_state(Courses.AllCources)
    await state.update_data(AllCources=titles)
    await state.set_state(Courses.Selecting_course)

@router.callback_query(StateFilter(Courses.Selecting_course), F.data.startswith("course_"))
async def handle_course(callback: CallbackQuery, state: FSMContext):
    index_str = callback.data.replace("course_", "")
    data = await state.get_data()
    titles = data.get("AllCources", [])

    try:
        index = int(index_str)
        selected = titles[index]

    except (ValueError, IndexError):
        await callback.message.answer("❌ Курс не найден.")
        return

    await state.update_data(Selected_course = selected)
    await state.set_state(Courses.Course_selected)
    tasks = take_tasks_list(callback.from_user.id, selected)
    await state.set_state(Courses.AllTasks)
    await state.update_data(AllTasks=tasks)
    await state.set_state(Courses.Selecting_task)

    task_titles = [title for title, _ in tasks]
    task_keyboard = kb.create_task_keyboard(task_titles, prefix="task_")

    await callback.message.edit_text(f"✅ Вы выбрали курс:\n<b>{selected}</b>\nВыберите задание:",
                                                                    parse_mode="HTML",
                                                                    reply_markup=task_keyboard)


def resource_path(relative_path: str) -> str:
    """
    Возвращает корректный путь к файлу/папке:
    - В проекте: относительный путь от текущего файла
    - В exe: путь из временной папки _MEIPASS (_internal)
    """
    if hasattr(sys, "_MEIPASS"):
        # exe-шник: PyInstaller распаковал всё в _internal
        base_path = sys._MEIPASS
    else:
        # обычный проект: корень рядом с .py
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

@router.callback_query(StateFilter(Courses.Selecting_task), F.data.startswith("task_"))
async def handle_task_selection(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    tasks = data.get("AllTasks", [])
    selected_course = data.get("Selected_course")

    parts = callback.data.split("_")

    # --- навигация ---
    if len(parts) > 2 and parts[1] == "page":
        page = int(parts[2])
        task_keyboard = create_task_keyboard(tasks, prefix="task_", page=page)
        await callback.message.edit_reply_markup(reply_markup=task_keyboard)
        await callback.answer("📑 Переключил страницу")
        return

    # --- выбор задания ---
    index = int(parts[1])
    selected_task_title = tasks[index][0]

    await callback.answer("📥 Загружаю файлы...")

    # Скачиваем файлы
    is_downloaded = get_files(callback.from_user.id, selected_course, selected_task_title)

    folder_path = resource_path(os.path.join("app", "downloads", str(callback.from_user.id)))
    if is_downloaded:
        try:
            for filename in os.listdir(folder_path):
                file_path = Path(folder_path, filename)
                if file_path.exists():
                    await callback.message.answer_document(document=FSInputFile(file_path))
                    try:
                        os.remove(file_path)
                    except Exception as e:
                        print("Не удалось удалить:", e)
        except Exception:
            await callback.message.answer("Не удалось отправить документ, попробуйте ещё раз")
    else:
        await callback.message.answer("Файл не был скачан или найден, попробуйте ещё раз\n(ну или не лезте сюда тут скорее всего ничерта нет)")

    await state.set_state(Courses.Selecting_task)


@router.callback_query(StateFilter(Courses.Selecting_task), F.data == "go_back")
async def back_to_cources(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Courses.AllCources)
    data = await state.get_data()
    titles = data.get("AllCources", [])
    keyboard = kb.create_InlineCeyboard(titles, prefix="course_")

    await callback.message.edit_text("Пожалуйста, выберите курс: 🧑‍💻", reply_markup=keyboard)
    await state.set_state(Courses.Selecting_course)


@router.message(F.text == "Личный кабинет")
async def My_cab(message: Message, state: FSMContext):
    user_id = message.from_user.id
    await message.answer(
        "📂 Во вкладке «Личный кабинет» вы можете:\n"
        "• Получить список приближающихся дедлайнов\n"
        "• Назначить напоминания о них\n\n"
        "🔔 Напоминания будут приходить за 7, 5, 3, 2 и 1 день до сдачи задания.\n\n"
        "⏳ Подгружаю ваши задания..."
    )
    if not is_user_registered(user_id):
        await message.answer("❌ Вы не зарегистрированы. Сначала пройдите регистрацию.")
        return
    deadlines = get_deadlines(user_id)
    for dt in deadlines:
        print(dt[1])
    if not deadlines:
        await message.answer("📭 У вас нет заданий с приближающимся сроком сдачи.")
        return

    # Формируем текст со списком
    text = "\n".join([f"{i+1}. {title} — {date}" for i, (title, date) in enumerate(deadlines)])
    await message.answer(f"📋 Ваши ближайшие задания:\n\n{text}")

    # Сохраняем список в state
    await state.set_state(Deadlines.all_deadlines)
    await state.update_data(ParsedTasks=deadlines)

    # Вызываем клавиатуру
    await message.answer("Выберите задание:", reply_markup=dashboard_keyboard(deadlines))


@router.callback_query(StateFilter(Deadlines.all_deadlines), F.data.startswith("deadline_"))
async def selecting_deadline(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    index = int(callback.data.split("_")[1])

    data = await state.get_data()
    tasks = data["ParsedTasks"]

    chosen = tasks[index]
    is_task_add = add_deadline(user_id, chosen[0], chosen[1])
    try:
        if is_task_add == "past":
            await callback.answer("Эта напоминалка просрочена")
    except:
        pass
    if not is_task_add:
        await callback.answer("Эта напоминалка уже добавлена")
    else:
        await callback.answer("Напоминалка успешно добавлена")
