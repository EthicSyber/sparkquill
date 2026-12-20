"""A tour of the SparkQuill Python API. Run from the repository root:

    python examples/quickstart.py
"""
from __future__ import annotations

from pathlib import Path

from sparkquill import QuizSession, load_deck, load_decks_dir
from sparkquill.errors import SparkQuillError

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    report = load_decks_dir(ROOT / "decks")
    for path, deck in report.decks:
        print(f"{deck.id:<20} {len(deck):>4} questions  {deck.title}")
    for path, err in report.errors:
        print(f"problem in {path.name}: {err}")

    deck = load_deck(ROOT / "decks" / "ccna-subnetting.json")
    session = QuizSession.create(deck, limit=3, seed=7)
    while not session.is_complete:  # answer every question with the first choice shown
        number, question, choices = session.current()
        outcome = session.answer(choices[0].id)
        print(f"Q{number}: {'right' if outcome.correct else 'wrong'}")
        session.next()
    print(f"score {session.results().percent}%")

    try:
        load_deck(ROOT / "README.md")
    except SparkQuillError as err:
        print(f"refused as expected: {err.code}")


if __name__ == "__main__":
    main()
