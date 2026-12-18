import sys
import subprocess
from pathlib import Path


# Корень проекта: папка, в которой лежит сама папка core/
# __file__ - это путь к текущему файлу tools.py
# resolve() превращает его в абсолютный путь
# parent - это папка core
# parent.parent - это корень проекта AI QA & Review Agent

# Папка самого агента по умолчанию
DEFAULT_BASE_DIR = Path(__file__).resolve().parent.parent

# Текущий целевой проект (может меняться через --repo)
TARGET_REPO: Path = DEFAULT_BASE_DIR

# Служебные папки, которые не нужно сканировать агенту
IGNORED_DIRS = {"venv", ".venv", ".git", "__pycache__", ".pytest_cache", "node_modules", "build", "dist"}

def set_target_repo(repo_path: str | Path) -> Path:
    """Устанавливает корневую папку целевого проекта, с которым работает агент."""
    global TARGET_REPO
    resolved = Path(repo_path).resolve()
    if not resolved.exists() or not resolved.is_dir():
        raise ValueError(f"Целевая папка проекта не найдена: {repo_path}")
    TARGET_REPO = resolved
    return TARGET_REPO

def _is_within_project(target_path: Path) -> bool:
    """Проверяет, что путь строго внутри проекта (без уязвимости prefix bypass)."""
    return target_path.is_relative_to(TARGET_REPO)

def _find_python_executable() -> str:
    """Ищет Python внутри venv/.venv целевого проекта, иначе берёт текущий."""
    candidates = [
        TARGET_REPO / "venv" / "Scripts" / "python.exe",
        TARGET_REPO / ".venv" / "Scripts" / "python.exe",
        TARGET_REPO / "venv" / "bin" / "python",
        TARGET_REPO / ".venv" / "bin" / "python",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return sys.executable

def list_project_files() -> dict:
    """Возвращает список всех Python-файлов внутри целевого проекта."""
    try:
        files: list[str] = []
        for path in TARGET_REPO.rglob("*.py"):
            rel_path = path.relative_to(TARGET_REPO)
            # Пропускаем файлы, если в их пути внутри проекта есть служебные папки
            if any(part in IGNORED_DIRS for part in rel_path.parts):
                continue
            files.append(rel_path.as_posix())
        files.sort()
        return {"repo_root": str(TARGET_REPO), "files": files, "error": None}
    except Exception as exc:
        return {"repo_root": str(TARGET_REPO), "files": [], "error": f"Ошибка сканирования: {str(exc)}"}

def run_tests(test_target: str, timeout: int = 30) -> dict:
    """
    Запускает pytest для указанного файла или папки.
    Возвращает статус прохождения теста и текст вывода терминала.
    """
    # запуск команды pytest через системный процесс
    target_path = (TARGET_REPO / test_target).resolve()
    if not _is_within_project(target_path):
        return {
            "passed": False,
            "exit_code": -1,
            "output": f"Доступ запрещен: путь выходит за пределы проекта -> {test_target}",
        }

    python_exe = _find_python_executable()
    try:
        process = subprocess.run(
            [python_exe, "-m", "pytest", test_target, "-v", "--tb=short"],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(TARGET_REPO),
        )
        # код возврата 0 - тесты прошли, любое другое число - не прошли
        is_passed = process.returncode == 0
        output_text = process.stdout + process.stderr

        return {
            "passed": is_passed,
            "exit_code": process.returncode,
            "output": output_text,
        }
    except subprocess.TimeoutExpired:
        return {
            "passed": False,
            "exit_code": -2,
            "output": f"Таймаут: выполнение тестов превысило {timeout} сек.",
        }
    except Exception as exc:
        return {
            "passed": False,
            "exit_code": -1,
            "output": f"Системная ошибка запуска тестов: {str(exc)}",
        }

def read_code_file(relative_path: str) -> dict:
    """
    Читает содержимое файла.
    Возвращает словарь с содержимым или описанием ошибки.
    """
    # Соединяем корень проекта с переданным путем через слэш
    target_path = (TARGET_REPO / relative_path).resolve()

    # Защита: проверяем, что файл не пытается вылезти наружу проекта
    if not _is_within_project(target_path):
        return {"error": f"Доступ запрещен: путь выходит за пределы проекта -> {relative_path}"}

    # Проверяем, существует ли файл физически на диске
    if not target_path.exists():
        return {"error": f"Файл не найден: {relative_path}"}

    # Проверяем, что это именно файл, а не папка
    if not target_path.is_file():
        return {"error": f"Указанный путь является папкой, а не файлом: {relative_path}"}

    try:
        # Читаем весь текст файла в кодировке UTF-8
        code = target_path.read_text(encoding="utf-8")
        return {"content": code, "error": None}
    except Exception as exc:
        return {"content": None, "error": f"Ошибка при чтении файла: {str(exc)}"}

def write_code_file(relative_path: str, content: str) -> dict:
    """
    Безопасно записывает сгенерированный код или тесты в файл внутри проекта.
    Автоматически создает недостающие папки, если их еще нет.
    """
    target_path = (TARGET_REPO / relative_path).resolve()

    if not _is_within_project(target_path):
        return {
            "success": False,
            "error": f"Доступ запрещен: путь находится за пределами проекта -> {relative_path}",
        }
    try:
        # Создаем всю цепочку папок до файла, если их еще нет на диске
        target_path.parent.mkdir(parents=True, exist_ok=True)
        # Записываем текст в кодировке UTF-8 (создаст файл или перезапишет существующий)
        target_path.write_text(content, encoding="utf-8")

        return {
            "success": True,
            "error": None,
        }
    except Exception as exc:
        return {
            "success": False,
            "error": f"Ошибка при записи файла: {str(exc)}",
        }
