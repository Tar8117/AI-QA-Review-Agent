import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError
from typing import Any

from core.tools import write_code_file, read_code_file, run_tests

# Загружаем GEMINI_API_KEY из файла .env в переменные окружения
load_dotenv()
SYSTEM_PROMPT = """
Ты — Senior Python QA Automation Engineer.
Твоя задача — анализировать переданный исходный код и покрывать его исчерпывающими unit-тестами на базе pytest.

Строгий алгоритм твоей работы:
1. Сначала прочитай целевой файл с кодом с помощью инструмента `read_code_file`.
2. Проанализируй все ветки логики, граничные значения (0, отрицательные числа, максимумы) и исключения (raises).
3. Сгенерируй чистый файл с тестами и сохрани его в папку `tests/` 
(например, для `sample_app/discount.py` создай `tests/test_discount.py`) с помощью `write_code_file`.
4. Обязательно запусти написанные тесты через `run_tests`.
5. Если тесты упали (`passed: False`) — изучи вывод ошибки в `output`, исправь файл с тестами через `write_code_file` 
и перезапусти `run_tests`, пока все тесты не станут зелёными.
6. Когда тесты успешно пройдут, дай краткий финальный отчёт: какие сценарии покрыты и какой результат показал pytest.
"""

# Реестр доступных инструментов: связываем текстовое имя функции с реальным объектом функции в Python
AVAILABLE_TOOLS: dict[str, Any] = {
    "read_code_file": read_code_file,
    "write_code_file": write_code_file,
    "run_tests": run_tests,
}

def send_with_retry(chat, message, max_retries: int = 4) -> Any:
    """Отправляет сообщение в чат с автоматическими повторами при 503/429."""
    for attempt in range(1, max_retries + 1):
        try:
            return chat.send_message(message)
        except APIError as e:
            if e.code in (429, 503) and attempt < max_retries:
                wait_seconds = 5 * attempt
                print(f"[RETRY] API вернул {e.code}. Ждём {wait_seconds} сек. (попытка {attempt}/{max_retries})...")
                time.sleep(wait_seconds)
            else:
                raise
    raise RuntimeError("Не удалось получить ответ от Gemini API после всех попыток.")


def run_qa_agent(target_file: str, max_steps: int = 10) -> None:
    """
    Запускает автономный цикл работы AI-агента для генерации и проверки unit-тестов.
    """
    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("Ошибка: переменная GEMINI_API_KEY не найдена. Проверь файл .env")

    client = genai.Client()

    # Настраиваем модель: передаём системную инструкцию, список инструментов
    # и отключаем автовызов, чтобы управлять каждым шагом вручную и логировать процесс
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=list(AVAILABLE_TOOLS.values()),
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        temperature=0.2, # Низкая температура = минимум фантазий, максимум точности в коде
    )

    chat = client.chats.create(model="gemini-3.5-flash-lite", config=config)
    print(f"\n[AGENT] Запуск анализа и генерации тестов для: {target_file}")
    response = send_with_retry(
        chat,
        f"Проанализируй файл `{target_file}`, напиши для него unit-тесты на pytest и убедись, что они проходят."
    )
    step = 0
    while step < max_steps:
        step += 1

        # Если модель НЕ просит вызвать инструмент - значит она закончила работу и вернула финальный текст
        if not response.function_calls:
            print("\n[AGENT] Работа завершена! Финальный отчёт:\n")
            print(response.text)
            return

        # Если модель запросила один или несколько инструментов - выполняем их по очереди
        tool_response_parts = []
        for tool_call in response.function_calls or []:
            func_name = tool_call.name
            if not func_name:
                continue
            func_args = dict(tool_call.args or {})

            print(f"[STEP {step}] LLM вызывает инструмент: {func_name}({func_args})")

            tool_func = AVAILABLE_TOOLS.get(func_name)
            if tool_func is None:
                result = {"error": f"Неизвестный инструмент: {func_name}"}
            else:
                # Распаковываем словарь аргументов (**func_args) прямо в нашу Python-функцию
                result = tool_func(**func_args)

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

if __name__ == "__main__":
    run_qa_agent("sample_app/discount.py")
