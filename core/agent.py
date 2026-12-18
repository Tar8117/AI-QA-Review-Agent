import os
import time
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

from core.prompts import QA_SYSTEM_PROMPT, REVIEW_SYSTEM_PROMPT
from core.tools import (
    DEFAULT_BASE_DIR,
    list_project_files,
    read_code_file,
    run_tests,
    set_target_repo,
    write_code_file,
)

# Загружаем GEMINI_API_KEY из файла .env в переменные окружения
load_dotenv()

class AgentAPIError(Exception):
    """Выбрасывается, когда Gemini API недоступен после всех попыток повтора."""

# Реестр доступных инструментов: связываем текстовое имя функции с реальным объектом функции в Python
AVAILABLE_TOOLS: dict[str, Any] = {
    "list_project_files": list_project_files,
    "read_code_file": read_code_file,
    "write_code_file": write_code_file,
    "run_tests": run_tests,
}

def send_with_retry(chat: Any, message: Any, max_retries: int = 5) -> Any:
    """Отправляет сообщение в чат с автоматическими повторами при 503/429."""
    for attempt in range(1, max_retries + 1):
        try:
            return chat.send_message(message)
        except APIError as e:
            if e.code in (429, 503):
                if attempt < max_retries:
                    wait_seconds = 5 * attempt
                    print(f"[RETRY] API вернул {e.code}. Ждём {wait_seconds} сек. (попытка {attempt}/{max_retries})...")
                    time.sleep(wait_seconds)
                    continue
                raise AgentAPIError(
                    f"Серверы Gemini API не ответили после {max_retries} попыток (код {e.code})."
                ) from e # from e сохранит полную инфу о том, какая из двух ошибок (429, 503)
            raise # покажет точную ошибку, отличную от 429, 503
    raise AgentAPIError("Не удалось получить ответ от Gemini API.") # этот raise для max_retries=0, когда цикл
    # не выполнится, чтобы не было непонятного возврата none


def run_agent(target_file: str, mode: str = "test", max_steps: int = 10, repo_path: str | None = None) -> str | None:
    """
    Запускает автономный цикл AI-агента в выбранном режиме:
    - 'test': генерация и самоисправление unit-тестов на pytest
    - 'review': аудит кода без внесения изменений (read-only)
    """
    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("Ошибка: переменная GEMINI_API_KEY не найдена. Проверь файл .env")

    active_repo = set_target_repo(repo_path) if repo_path else set_target_repo(DEFAULT_BASE_DIR)

    # Настраиваем промпт, набор инструментов и задачу в зависимости от режима
    if mode == "test":
        system_prompt = QA_SYSTEM_PROMPT
        active_tools: list[Any] = [list_project_files, read_code_file, write_code_file, run_tests]
        initial_task = (
            f"Проанализируй файл `{target_file}`, напиши для него unit-тесты на pytest "
            "и убедись, что они проходят."
        )

    elif mode == "review":
        system_prompt = REVIEW_SYSTEM_PROMPT
        active_tools = [list_project_files, read_code_file]
        initial_task = f"Прочитай файл `{target_file}` и проведи его детальный Code Review."
    else:
        raise ValueError(f"Неизвестный режим '{mode}'. Допустимые значения: 'test', 'review'.")

    client = genai.Client()

    # Настраиваем модель: передаём системную инструкцию, список инструментов
    # и отключаем автовызов, чтобы управлять каждым шагом вручную и логировать процесс
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        tools=list[Any](active_tools),
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        temperature=0.2, # Низкая температура = минимум фантазий, максимум точности в коде
    )

    chat = client.chats.create(model="gemini-3.5-flash-lite", config=config)
    print(f"\n[AGENT] Режим: {mode.upper()} | Проект: {active_repo} | Цель: {target_file}")
    response = send_with_retry(chat, initial_task)

    step = 0
    while step < max_steps:
        step += 1

        # Если модель НЕ просит вызвать инструмент - значит она закончила работу и вернула финальный текст
        if not response.function_calls:
            report_text = response.text or ""
            print(f"\n[AGENT] Работа завершена ({mode.upper()})! Финальный отчёт:\n")
            print(report_text)
            return report_text

        # Если модель запросила один или несколько инструментов - выполняем их по очереди
        tool_response_parts = []
        for tool_call in response.function_calls or []:
            func_name = tool_call.name
            if not func_name:
                continue
            func_args = dict(tool_call.args or {})

            print(f"[STEP {step}] LLM вызывает инструмент: {func_name}({func_args})")

            tool_func = AVAILABLE_TOOLS.get(func_name) # метод словаря .get(key, default=None) не падает с KeyError,
            # просто возвращает None
            if tool_func is None:
                result = {"error": f"Неизвестный инструмент: {func_name}"}
            else:
                try:
                    # Распаковываем словарь аргументов (**func_args) прямо в нашу Python-функцию
                    result = tool_func(**func_args)
                except Exception as exc:
                    result = {"error": f"Ошибка выполнения инструмента {func_name}: {str(exc)}"}

            print(f"[STEP {step}] Результат {func_name}: {str(result)[:160]}...")

            # Упаковываем ответ инструмента в формат, который понимает Gemini API
            tool_response_parts.append(
                types.Part.from_function_response(
                    name=func_name,
                    response=result,
                )
            )
        # Возвращаем результаты выполнения инструментов обратно в чат модели для следующего шага размышлений
        response = send_with_retry(chat, tool_response_parts)
    print(f"\n[AGENT] Достигнут лимит шагов ({max_steps}). Остановка для защиты от зацикливания.")
    return None
