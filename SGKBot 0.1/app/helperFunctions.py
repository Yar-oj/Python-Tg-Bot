import re
import asyncio
import os
from pathlib import Path
from aiogram.types import FSInputFile

def clean_course_title(raw: str) -> str:
    # 1. Если есть кавычки — берём текст внутри
    quoted = re.findall(r'"(.*?)"', raw)
    if quoted:
        return re.sub(r'\s+', '_', quoted[0].strip())

    # 2. Если есть скобки — удаляем их
    no_brackets = re.sub(r'\(.*?\)', '', raw)

    # 3. Удаляем всё, кроме букв, цифр и пробелов
    cleaned = re.sub(r'[^а-яА-Яa-zA-Z0-9 ]+', '', no_brackets)

    # 4. Заменяем пробелы на подчёркивания
    cleaned = re.sub(r'\s+', '_', cleaned.strip())

    # 5. Обрезаем до 64 байт
    return cleaned[:32]

async def wait_for_file(file_path: str, timeout: int = 30, interval: float = 0.5):
    """
    Ждём появления файла.
    timeout - максимальное время ожидания (сек)
    interval - шаг проверки (сек)
    """
    path = Path(file_path)
    print(file_path)
    for _ in range(int(timeout / interval)):
        if path.exists() and path.stat().st_size > 0:  # файл есть и не пустой
            return True
        await asyncio.sleep(interval)
    return False

def normalize_tasks(raw_tasks):
    """
    Преобразует список строк или кортежей в единый формат [(title, url)]
    """
    normalized = []
    for item in raw_tasks:
        if isinstance(item, str):
            normalized.append((item, None))
        else:
            normalized.append(item)
    return normalized
