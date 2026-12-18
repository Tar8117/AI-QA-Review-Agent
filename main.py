import argparse
import sys
from pathlib import Path

from core.agent import AgentAPIError, run_agent


def parse_args() -> argparse.Namespace:
    """Разбирает аргументы командной строки."""
    parser = argparse.ArgumentParser(
        description="AI QA & Review Agent - автономный агент для генерации тестов и ревью кода."
    )
    parser.add_argument(
        "-r",
        "--repo",
        default=None,
        help="Путь к папке внешнего проекта (по умолчанию - папка самого агента)",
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
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Путь к файлу для сохранения отчёта (например: reviews/tools_review.md)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        report = run_agent(
            target_file=args.target,
            mode=args.mode,
            max_steps=args.max_steps,
            repo_path=args.repo,
        )
    except (AgentAPIError, ValueError, RuntimeError) as exc:
        print(f"\n[ERROR] {exc}")
        sys.exit(1)

    if args.output and report:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report, encoding="utf-8")
        print(f"\n[SAVED] Отчёт сохранён в файл: {output_path}")


if __name__ == "__main__":
    main()
