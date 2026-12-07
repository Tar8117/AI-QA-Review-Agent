import argparse
from core.agent import run_agent

def pars_args() -> argparse.Namespace:
    """Разбирает аргументы командной строки."""
    parser = argparse.ArgumentParser(
        description="AI QA & Review Agent - автономный агент для генерации тестов и ревью кода."
    )
    parser.add_argument(
        "-t",
        "--target",
        required=True,
        help="Относительный путь к целевому файлу (например: sample_app/discount.py)",
    )
    parser.add_argument(
        "-m",
        "--mode",
        choices=["test", "review"],
        default="test",
        help="Режим работы: test (генерация тестов) или review (аудит кода). По умолчанию: test",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=10,
        help="Максимум шагов цикла ReAct (по умолчанию: 10)",
    )
    return parser.parse_args()

def main() -> None:
     args = pars_args()
     run_agent(target_file=args.target, mode=args.mode, max_steps=args.max_steps)

if __name__ == "__main__":
    main()
