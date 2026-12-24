"""SparkQuill: build, check and play quiz decks.

The Python side of SparkQuill handles data: strict validation of the one deck
format, conversion of legacy files, CSV import/export, the deck catalog, the
website build (including the Academy's lesson pages), a terminal quiz, and the
Terminal Lab (simulated shells).
Standard library only.
"""
from __future__ import annotations

__version__ = "1.25.32"

from .errors import (BuildError, DataFileError, DeckLoadError, DeckValidationError, ErrorCode, ImportExportError,  # noqa: E402
                     InvalidArgumentError, LabStateError, LabValidationError, LegacyFormatError, LessonValidationError,
                     QuestionValidationError, QuizStateError, RenderError, SearchIndexError, SparkQuillError, SqlConsoleError,
                     StorageError,
                     attempt, ensure, wrap_error)
from .models import Choice, Deck, Question  # noqa: E402
from .schema import DECK_SCHEMA, DIFFICULTIES, LIMITS, QUESTION_TYPES, check_deck, validate_deck  # noqa: E402
from .files import load_deck, load_decks_dir, save_deck  # noqa: E402
from .engine import QuizSession  # noqa: E402
from .generate import build_question, generate_deck, generate_questions  # noqa: E402
from .labs import LAB_SCHEMA, LabSession, check_lab, load_lab, load_labs_dir, validate_lab  # noqa: E402
from .academy import load_academy  # noqa: E402

__all__ = [
    "__version__", "DECK_SCHEMA", "DIFFICULTIES", "LIMITS", "QUESTION_TYPES",
    "Choice", "Deck", "Question", "QuizSession",
    "build_question", "generate_deck", "generate_questions",
    "check_deck", "validate_deck", "load_deck", "load_decks_dir", "save_deck",
    "ErrorCode", "SparkQuillError", "InvalidArgumentError", "DeckLoadError", "DeckValidationError",
    "QuestionValidationError", "QuizStateError", "StorageError", "ImportExportError", "LegacyFormatError",
    "RenderError", "BuildError", "LabValidationError", "LabStateError", "wrap_error", "ensure", "attempt",
    "LAB_SCHEMA", "LabSession", "check_lab", "validate_lab", "load_lab", "load_labs_dir",
    "LessonValidationError", "load_academy", "SqlConsoleError", "SearchIndexError", "DataFileError",
]
