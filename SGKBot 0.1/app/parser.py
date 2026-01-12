import asyncio
from app.states import Registration
from bs4 import BeautifulSoup as bs
import requests
import json
import time
import os

from pathlib import Path

from seleniumwire import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.firefox.options import Options

from app.Database import get_cookie_value
from app.Database import get_login_password
from app.Database import rCookie_value
from soupsieve.css_types import pickle_register

timeSleep = 3

def safe_get(driver, url, sleep_time=1):
    """
    Блокирующий переход по ссылке.
    Не возвращает ничего.
    Гарантирует, что после выхода страница открыта (200 или 303).
    Повторяет попытки при 507 и любых ошибках.
    """
    import time

    while True:
        driver.requests.clear()
        driver.get(url)
        time.sleep(sleep_time)

        for req in driver.requests:
            if req.response and url.split("?")[0] in req.url:
                code = req.response.status_code

                # ✅ Успех
                if code in (200, 303):
                    return  # страница открыта, выходим

                # ❌ 507 → повторяем
                if code == 507:
                    time.sleep(1)
                    break

                # ❌ Любая другая ошибка → повторяем
                break

        # если нужный запрос не найден — повторяем
        time.sleep(0.2)


def check_logging(UserLogin, UserPassword):
    options = Options()
    options.page_load_strategy = "eager"
    options.add_argument("--headless")

    driver = webdriver.Firefox(options = options)
    safe_get(driver, "https://sgkmoodle.by/login/index.php")

    driver.find_element(By.ID, "username").send_keys(UserLogin)
    driver.find_element(By.ID, "password").send_keys(UserPassword)
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

    cookies = driver.get_cookies()

    cookie_Value = cookies[0]["value"]

    if driver.current_url == "https://sgkmoodle.by/my/":
        driver.quit()
        return {"confirm": True,"CookieValue": cookie_Value}
    else:
        driver.quit()
        return {"confirm": False}


def take_course_list(user_id):
    options = Options()
    options.page_load_strategy = "eager"
    options.add_argument("--headless")

    cookie_value = get_cookie_value(user_id)

    driver = webdriver.Firefox(options=options)

    safe_get(driver, "https://sgkmoodle.by")

    driver.add_cookie({
        "name": "MoodleSession",
        "value": cookie_value
    })
    safe_get(driver, "https://sgkmoodle.by/my/courses.php")

    if driver.current_url == "https://sgkmoodle.by/login/index.php":
        Update_Cookie_Session(user_id)

        cookie_value = get_cookie_value(user_id)

        driver.add_cookie({
            "name": "MoodleSession",
            "value": cookie_value
        })

        safe_get(driver, "https://sgkmoodle.by/my/courses.php")

    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CLASS_NAME, "dashboard-card"))
    )
    cards = driver.find_elements(By.CLASS_NAME, "dashboard-card")
    titles = []

    for card in cards:
        try:
            span = card.find_element(By.CLASS_NAME, "multiline")
            title = span.text.strip().split("\n")[0]
            titles.append(title)
        except:
            continue
    driver.quit()
    return titles


def take_tasks_list(user_id, name_of_course):

    options = Options()
    options.page_load_strategy = "eager"
    options.add_argument("--headless")
    driver = webdriver.Firefox(options=options)

    safe_get(driver, "https://sgkmoodle.by")

    # ✅ Добавляем cookie
    cookie_value = get_cookie_value(user_id)
    driver.add_cookie({
        "name": "MoodleSession",
        "value": cookie_value
    })

    safe_get(driver, "https://sgkmoodle.by/my/courses.php")

    if driver.current_url == "https://sgkmoodle.by/login/index.php":
        Update_Cookie_Session(user_id)

    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CLASS_NAME, "dashboard-card"))
    )
    cards = driver.find_elements(By.CLASS_NAME, "dashboard-card")

    href = ""

    for card in cards:
        try:
            span = card.find_element(By.CLASS_NAME, "multiline")
            title = span.text.strip().split("\n")[0]

            if title == name_of_course:
                link = span.find_element(By.XPATH, "./ancestor::a")
                href = link.get_attribute("href")

                driver.get(href)
        except:
            continue

    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CLASS_NAME, "topics"))
    )

    topics_container = driver.find_element(By.CLASS_NAME, "topics")
    sections = topics_container.find_elements(By.CSS_SELECTOR, "li.section")

    tasks = []

    for section in sections:
        try:
            activities = section.find_elements(By.CSS_SELECTOR, "li.activity")
            for activity in activities:
                try:
                    name_block = activity.find_element(By.CLASS_NAME, "activityname")
                    link = name_block.find_element(By.TAG_NAME, "a")
                    href = link.get_attribute("href")

                    # Фильтруем по типу ресурса
                    if "/folder" in href or "/resource" or "/assign" in href:
                        instancename = link.find_element(By.CLASS_NAME, "instancename").text.strip()
                        tasks.append((instancename, href))

                except Exception as inner_e:
                    print("Ошибка внутри activity:", inner_e)
                    continue
        except Exception as outer_e:
            print("Ошибка при парсинге секции:", outer_e)
            continue

    driver.quit()
    return tasks


def get_files(user_id, name_of_course, name_of_task):
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    download_dir = os.path.join(BASE_DIR, "downloads", str(user_id))
    os.makedirs(download_dir, exist_ok=True)

    options = Options()
    options.add_argument("--headless")
    options.page_load_strategy = "eager"
    options.set_preference("browser.download.folderList", 2)
    options.set_preference("browser.download.dir", download_dir)
    options.set_preference("browser.helperApps.neverAsk.saveToDisk",
                           "application/pdf,application/octet-stream,application/zip,application/msword,application/vnd.ms-excel")
    options.set_preference("pdfjs.disabled", True)

    driver = webdriver.Firefox(options=options)

    try:
        # Авторизация через cookie
        cookie_value = get_cookie_value(user_id)
        safe_get(driver, "https://sgkmoodle.by/my/courses.php")
        driver.add_cookie({"name": "MoodleSession", "value": cookie_value})
        safe_get(driver, "https://sgkmoodle.by/my/courses.php")

        if driver.current_url == "https://sgkmoodle.by/login/index.php":
            Update_Cookie_Session(user_id)
            safe_get(driver, "https://sgkmoodle.by/my/courses.php")

        # Ждём список курсов
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, "dashboard-card"))
        )
        cards = driver.find_elements(By.CLASS_NAME, "dashboard-card")

        found_course = False
        for card in cards:
            try:
                span = card.find_element(By.CLASS_NAME, "multiline")
                title = span.text.strip().split("\n")[0]
                if title.strip().lower() == name_of_course.strip().lower():
                    link = card.find_element(By.TAG_NAME, "a")
                    safe_get(driver, link.get_attribute("href"))
                    found_course = True
                    break
            except:
                continue

        if not found_course:
            return False

        # Ждём список заданий
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, "topics"))
        )
        task_names = driver.find_elements(By.CLASS_NAME, "instancename")

        task_is_founded = False
        download_dir = Path(download_dir)

        for names in task_names:
            text_parts = names.text.split("\n")
            if len(text_parts) == 2 and text_parts[0] == name_of_task.split("\n")[0]:
                task_type = text_parts[1]
                link = names.find_element(By.XPATH, "./parent::a")
                link.click()
                task_is_founded = True

                # === Если это файл ===
                if task_type == "Файл":
                    start = time.time()
                    while time.time() - start < 15:
                        files = list(download_dir.iterdir())
                        if files and files[0].stat().st_size > 0:
                            return True
                        time.sleep(0.5)
                    return False

                # === Если это папка ===
                elif task_type == "Папка":
                    folder_of_files_on_site = WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CLASS_NAME, "ygtvchildren"))
                    )
                    files = folder_of_files_on_site.find_elements(By.CLASS_NAME, "ygtvitem")

                    col_of_files = 0
                    clicked = set()

                    for file in files:
                        links = file.find_elements(By.TAG_NAME, "a")
                        for link in links:
                            href = link.get_attribute("href")
                            if not href or href == "#" or "ygtv" in href:
                                continue
                            if "pluginfile.php" in href and "forcedownload=1" in href:
                                if href in clicked:
                                    continue
                                clicked.add(href)

                                driver.execute_script("arguments[0].scrollIntoView(true);", link)
                                driver.execute_script("arguments[0].click();", link)
                                col_of_files += 1

                                # Ждём появления нового файла
                                start = time.time()
                                while time.time() - start < 15:
                                    ready_files = [
                                        f for f in download_dir.iterdir()
                                        if f.is_file() and f.stat().st_size > 0 and not f.name.endswith(".part")
                                    ]
                                    if len(ready_files) >= col_of_files:
                                        break
                                    time.sleep(0.5)

                    # Если все докачались → True
                    return True

                elif task_type == "Задание":
                    folder_of_files_on_site = WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CLASS_NAME, "ygtvchildren"))
                    )
                    files = folder_of_files_on_site.find_elements(By.CLASS_NAME, "ygtvitem")

                    col_of_files = 0
                    clicked = set()
                    try:
                        for file in files:
                            links = file.find_elements(By.TAG_NAME, "a")
                            for link in links:
                                href = link.get_attribute("href")
                                if not href or href == "#" or "ygtv" in href:
                                    continue
                                if "pluginfile.php" in href and "forcedownload=1" in href:
                                    if href in clicked:
                                        continue
                                    clicked.add(href)

                                    driver.execute_script("arguments[0].scrollIntoView(true);", link)
                                    driver.execute_script("arguments[0].click();", link)
                                    col_of_files += 1

                                    # Ждём появления нового файла
                                    start = time.time()
                                    while time.time() - start < 15:
                                        ready_files = [
                                            f for f in download_dir.iterdir()
                                            if f.is_file() and f.stat().st_size > 0 and not f.name.endswith(".part")
                                        ]
                                        if len(ready_files) >= col_of_files:
                                            break
                                        time.sleep(0.5)

                        # Если все докачались → True
                        return True
                    except:
                        return False

                if not task_is_founded:
                    return False

    finally:
        driver.quit()

def get_deadlines(user_id):
    options = Options()
    options.page_load_strategy = "eager"
    options.add_argument("--headless")
    driver = webdriver.Firefox(options=options)

    tasks = []
    try:
        # Авторизация
        cookie_value = get_cookie_value(user_id)
        safe_get(driver, "https://sgkmoodle.by/my/courses.php")
        driver.add_cookie({"name": "MoodleSession", "value": cookie_value})
        safe_get(driver, "https://sgkmoodle.by/my/")

        if driver.current_url == "https://sgkmoodle.by/login/index.php":
            Update_Cookie_Session(user_id)
            cookie_value = get_cookie_value(user_id)
            driver.add_cookie({"name": "MoodleSession", "value": cookie_value})
            safe_get(driver, "https://sgkmoodle.by/my/")

        # Ждём появления хотя бы одного задания
        try:
            WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".event-name"))
            )
        except:
            print("❌ Блок event-list-content не появился")
            return []

        container = driver.find_element(By.CSS_SELECTOR, "[data-region='event-list-content']")
        if "hidden" in container.get_attribute("class"):
            print("❌ Нет заданий с приближающимся сроком сдачи")
            return []

        links = container.find_elements(By.CSS_SELECTOR, "a[aria-label]")
        for a in links:
            if a.text.strip() != "Добавить ответ на задание":
                title = a.text.strip() or "Без названия"
                aria = a.get_attribute("aria-label")
            else:
                continue

            if "срок сдачи" in aria:
                deadline = aria.split("срок сдачи", 1)[1].strip()
            else:
                deadline = "Без даты"

            tasks.append((title, deadline))

        if not tasks:
            print("⚠️ Контейнер есть, но заданий не найдено")


    finally:
        print("Парсинг завершён")
        driver.quit()

    return tasks


def Update_Cookie_Session(user_id):
    user_data = get_login_password(user_id)
    data = check_logging(user_data["UserLogin"], user_data["UserPassword"])
    rCookie_value(user_id, data["CookieValue"])

if __name__ == "__main__":
    whatigot = take_course_list(1301896404)
