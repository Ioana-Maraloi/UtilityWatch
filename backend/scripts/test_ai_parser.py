"""Ruleaza parserul AI pe comunicatele de test si afiseaza rezultatul (Task 14).

Cheia se citeste din variabila de mediu GEMINI_API_KEY sau din backend/.env.

Rulare, din radacina proiectului:
    python backend/scripts/test_ai_parser.py                       # toate comunicatele
    python backend/scripts/test_ai_parser.py cale/catre/fisier.txt # un singur comunicat
    python backend/scripts/test_ai_parser.py --model gemini-3.6-flash
"""

import argparse
import asyncio
import os
import re
import sys
from datetime import date
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.services.ai_parser import DEFAULT_MODEL, AIParserError, parse_announcement  # noqa: E402

ANNOUNCEMENTS_DIR = BACKEND_DIR / "tests" / "data" / "announcements"


def read_api_key() -> str:
    """Citeste doar GEMINI_API_KEY, fara sa incarce configurarea aplicatiei."""
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    env_file = BACKEND_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "GEMINI_API_KEY":
                return value.strip().strip("'\"")
    return ""


def reference_date_from_name(path: Path) -> date | None:
    match = re.match(r"(\d{4}-\d{2}-\d{2})_", path.name)
    return date.fromisoformat(match.group(1)) if match else None


async def main() -> int:
    parser = argparse.ArgumentParser(description="Testeaza parserul AI pe comunicate reale")
    parser.add_argument("files", nargs="*", type=Path, help="fisiere .txt (implicit: toate comunicatele de test)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"modelul Gemini (implicit {DEFAULT_MODEL})")
    args = parser.parse_args()

    api_key = read_api_key()
    if not api_key:
        print("Lipseste GEMINI_API_KEY: pune-l in backend/.env sau ca variabila de mediu.", file=sys.stderr)
        return 1

    files = args.files or sorted(ANNOUNCEMENTS_DIR.glob("*.txt"))
    failures = 0
    for path in files:
        print(f"\n===== {path.name} =====")
        try:
            result = await parse_announcement(
                path.read_text(encoding="utf-8"),
                api_key=api_key,
                reference_date=reference_date_from_name(path),
                model=args.model,
            )
        except AIParserError as exc:
            failures += 1
            print(f"EROARE ({exc.status_code}): {exc}")
            continue
        print(result.model_dump_json(indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
