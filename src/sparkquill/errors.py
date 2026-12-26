"""The SparkQuill exceptions toolkit (Python side).

Every error SparkQuill raises on purpose is a :class:`SparkQuillError` or a
subclass. Each carries a stable ``code`` from :class:`ErrorCode`, an optional
user-facing ``hint``, JSON-safe ``details``, and the original ``__cause__``.

The codes are identical to the web app's ``web/assets/js/core/errors.js``;
``tests/test_parity.py`` fails if the two lists drift apart. Codes are a
public contract: add new ones, never rename or reuse old ones.
"""
from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Any, Callable, TypeVar


class ErrorCode(str, enum.Enum):
    """Stable error codes shared with the web app."""

    UNKNOWN = "SQ_UNKNOWN"
    INVALID_ARGUMENT = "SQ_INVALID_ARGUMENT"

    DECK_NOT_FOUND = "SQ_DECK_NOT_FOUND"
    DECK_FETCH_FAILED = "SQ_DECK_FETCH_FAILED"
    DECK_TIMEOUT = "SQ_DECK_TIMEOUT"
    DECK_PARSE_FAILED = "SQ_DECK_PARSE_FAILED"
    DECK_INVALID = "SQ_DECK_INVALID"
    CATALOG_INVALID = "SQ_CATALOG_INVALID"

    QUESTION_INVALID = "SQ_QUESTION_INVALID"

    QUIZ_STATE = "SQ_QUIZ_STATE"
    QUIZ_EMPTY = "SQ_QUIZ_EMPTY"
    QUIZ_ANSWER_INVALID = "SQ_QUIZ_ANSWER_INVALID"

    STORAGE_UNAVAILABLE = "SQ_STORAGE_UNAVAILABLE"
    STORAGE_QUOTA = "SQ_STORAGE_QUOTA"
    STORAGE_CORRUPT = "SQ_STORAGE_CORRUPT"

    IMPORT_FAILED = "SQ_IMPORT_FAILED"
    IMPORT_TOO_LARGE = "SQ_IMPORT_TOO_LARGE"
    EXPORT_FAILED = "SQ_EXPORT_FAILED"

    LEGACY_FORMAT = "SQ_LEGACY_FORMAT"

    RENDER_FAILED = "SQ_RENDER_FAILED"

    # Python-only additions go at the end. They are mirrored in errors.js too,
    # so the lists stay identical.
    BUILD_FAILED = "SQ_BUILD_FAILED"

    LAB_NOT_FOUND = "SQ_LAB_NOT_FOUND"
    LAB_INVALID = "SQ_LAB_INVALID"
    LAB_STATE = "SQ_LAB_STATE"

    LESSON_INVALID = "SQ_LESSON_INVALID"
    SQL_CONSOLE = "SQ_SQL_CONSOLE"
    SPEEDRUN = "SQ_SPEEDRUN"
    SEARCH_INDEX = "SQ_SEARCH_INDEX"
    DATA_FILE = "SQ_DATA_FILE"
    EXAM_TOPICS = "SQ_EXAM_TOPICS"
    ACHIEVEMENTS = "SQ_ACHIEVEMENTS"
    OFFLINE = "SQ_OFFLINE"
    SHARE_LINK = "SQ_SHARE_LINK"
    SHARE_ADDRESS = "SQ_SHARE_ADDRESS"
    MATH = "SQ_MATH"
    MATH_SYNTAX = "SQ_MATH_SYNTAX"
    MATH_DOMAIN = "SQ_MATH_DOMAIN"
    MATH_SHAPE = "SQ_MATH_SHAPE"
    MATH_UNSOLVED = "SQ_MATH_UNSOLVED"
    MATH_LIMIT = "SQ_MATH_LIMIT"
    MATH_CONVERGENCE = "SQ_MATH_CONVERGENCE"
    MATH_GRAPH = "SQ_MATH_GRAPH"

    def __str__(self) -> str:  # "SQ_DECK_INVALID", not "ErrorCode.DECK_INVALID"
        return self.value


class SparkQuillError(Exception):
    """Base class for every SparkQuill error."""

    default_code: ErrorCode = ErrorCode.UNKNOWN
    default_hint: str = ""

    def __init__(
        self,
        message: str,
        *,
        code: ErrorCode | None = None,
        hint: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = ErrorCode(code) if code is not None else self.default_code
        self.hint = self.default_hint if hint is None else hint
        self.details = dict(details or {})
        self.timestamp = datetime.now(timezone.utc).isoformat()

    @property
    def user_message(self) -> str:
        """Text that is safe and useful to show a person."""
        return f"{self.message} {self.hint}".strip()

    def to_dict(self) -> dict[str, Any]:
        cause = self.__cause__
        return {
            "name": type(self).__name__,
            "code": self.code.value,
            "message": self.message,
            "hint": self.hint,
            "details": self.details,
            "timestamp": self.timestamp,
            "cause": cause.to_dict() if isinstance(cause, SparkQuillError)
            else (f"{type(cause).__name__}: {cause}" if cause else None),
        }

    def __str__(self) -> str:
        return f"[{self.code.value}] {self.user_message}"


class InvalidArgumentError(SparkQuillError, ValueError):
    """Bad input to a SparkQuill function."""

    default_code = ErrorCode.INVALID_ARGUMENT


class DeckLoadError(SparkQuillError):
    """A deck could not be found, read or parsed."""

    default_code = ErrorCode.DECK_FETCH_FAILED
    default_hint = "Check the path and try again."


class DeckValidationError(SparkQuillError):
    """A deck or catalog breaks the schema. ``issues`` lists every problem."""

    default_code = ErrorCode.DECK_INVALID
    default_hint = "Fix the listed problems and load the deck again."

    def __init__(self, message: str, issues: list[dict[str, str]] | None = None, **kwargs: Any) -> None:
        self.issues = list(issues or [])
        details = {"issues": self.issues, **(kwargs.pop("details", None) or {})}
        super().__init__(message, details=details, **kwargs)

    @property
    def user_message(self) -> str:
        shown = "; ".join(f"{i['path']}: {i['message']}" for i in self.issues[:5])
        more = f" (+{len(self.issues) - 5} more)" if len(self.issues) > 5 else ""
        return f"{self.message} {shown}{more}".strip()


class QuestionValidationError(SparkQuillError):
    """A single question breaks the schema."""

    default_code = ErrorCode.QUESTION_INVALID

    def __init__(self, message: str, issues: list[dict[str, str]] | None = None, **kwargs: Any) -> None:
        self.issues = list(issues or [])
        details = {"issues": self.issues, **(kwargs.pop("details", None) or {})}
        super().__init__(message, details=details, **kwargs)


class QuizStateError(SparkQuillError):
    """The quiz engine was used out of order."""

    default_code = ErrorCode.QUIZ_STATE


class StorageError(SparkQuillError):
    """Reading or writing a file on disk failed."""

    default_code = ErrorCode.STORAGE_UNAVAILABLE


class ImportExportError(SparkQuillError):
    """Importing or exporting a file (JSON, CSV) failed."""

    default_code = ErrorCode.IMPORT_FAILED


class LegacyFormatError(SparkQuillError):
    """A file is not in the SparkQuill deck format."""

    default_code = ErrorCode.LEGACY_FORMAT


class RenderError(SparkQuillError):
    """Output (terminal or HTML) could not be produced."""

    default_code = ErrorCode.RENDER_FAILED


class BuildError(SparkQuillError):
    """The website build refused to produce output."""

    default_code = ErrorCode.BUILD_FAILED


class LabValidationError(SparkQuillError):
    """A Terminal Lab file breaks the lab schema. ``issues`` lists every problem."""

    default_code = ErrorCode.LAB_INVALID
    default_hint = "Fix the listed problems and load the lab again."

    def __init__(self, message: str, issues: list[dict[str, str]] | None = None, **kwargs: Any) -> None:
        self.issues = list(issues or [])
        details = {"issues": self.issues, **(kwargs.pop("details", None) or {})}
        super().__init__(message, details=details, **kwargs)

    @property
    def user_message(self) -> str:
        shown = "; ".join(f"{i['path']}: {i['message']}" for i in self.issues[:5])
        more = f" (+{len(self.issues) - 5} more)" if len(self.issues) > 5 else ""
        return f"{self.message} {shown}{more}".strip()


class LabStateError(SparkQuillError):
    """A Terminal Lab session was used out of order (e.g. typing after the clock ran out)."""

    default_code = ErrorCode.LAB_STATE


class LessonValidationError(SparkQuillError):
    """An Academy lesson, track or page breaks the lesson format. ``issues`` lists every problem."""

    default_code = ErrorCode.LESSON_INVALID
    default_hint = "Fix the listed problems and build again."

    def __init__(self, message: str, issues: list[dict[str, str]] | None = None, **kwargs: Any) -> None:
        self.issues = list(issues or [])
        details = {"issues": self.issues, **(kwargs.pop("details", None) or {})}
        super().__init__(message, details=details, **kwargs)

    @property
    def user_message(self) -> str:
        shown = "; ".join(f"{i['path']}: {i['message']}" for i in self.issues[:5])
        more = f" (+{len(self.issues) - 5} more)" if len(self.issues) > 5 else ""
        return f"{self.message} {shown}{more}".strip()


class AchievementsError(SparkQuillError):
    """An achievement file (``achievements/``) breaks its format. ``issues`` lists every problem."""

    default_code = ErrorCode.ACHIEVEMENTS
    default_hint = "Fix the listed problems and build again."

    def __init__(self, message: str, issues: list[dict[str, str]] | None = None, **kwargs: Any) -> None:
        self.issues = list(issues or [])
        details = {"issues": self.issues, **(kwargs.pop("details", None) or {})}
        super().__init__(message, details=details, **kwargs)


class ExamTopicsError(SparkQuillError):
    """An exam file (``exams/``) breaks its format. ``issues`` lists every problem."""

    default_code = ErrorCode.EXAM_TOPICS
    default_hint = "Fix the listed problems and build again."

    def __init__(self, message: str, issues: list[dict[str, str]] | None = None, **kwargs: Any) -> None:
        self.issues = list(issues or [])
        details = {"issues": self.issues, **(kwargs.pop("details", None) or {})}
        super().__init__(message, details=details, **kwargs)

    @property
    def user_message(self) -> str:
        shown = "; ".join(f"{i['path']}: {i['message']}" for i in self.issues[:5])
        more = f" (+{len(self.issues) - 5} more)" if len(self.issues) > 5 else ""
        return f"{self.message} {shown}{more}".strip()


class SpeedrunError(SparkQuillError):
    """The speed-run ladder file breaks its format. ``issues`` lists every problem."""

    default_code = ErrorCode.SPEEDRUN
    default_hint = "Fix the listed problems and build again."

    def __init__(self, message: str, issues: list[dict[str, str]] | None = None, **kwargs: Any) -> None:
        self.issues = list(issues or [])
        details = {"issues": self.issues, **(kwargs.pop("details", None) or {})}
        super().__init__(message, details=details, **kwargs)

    @property
    def user_message(self) -> str:
        shown = "; ".join(f"{i['path']}: {i['message']}" for i in self.issues[:5])
        more = f" (+{len(self.issues) - 5} more)" if len(self.issues) > 5 else ""
        return f"{self.message} {shown}{more}".strip()


class SqlConsoleError(SparkQuillError):
    """The SQL console's exercise file breaks its format, or an exercise's solution does not run. ``issues`` lists every problem."""

    default_code = ErrorCode.SQL_CONSOLE
    default_hint = "Fix the listed problems and build again."

    def __init__(self, message: str, issues: list[dict[str, str]] | None = None, **kwargs: Any) -> None:
        self.issues = list(issues or [])
        details = {"issues": self.issues, **(kwargs.pop("details", None) or {})}
        super().__init__(message, details=details, **kwargs)

    @property
    def user_message(self) -> str:
        shown = "; ".join(f"{i['path']}: {i['message']}" for i in self.issues[:5])
        more = f" (+{len(self.issues) - 5} more)" if len(self.issues) > 5 else ""
        return f"{self.message} {shown}{more}".strip()


class SearchIndexError(SparkQuillError):
    """The Academy's full-text index (``academy/search.json``) could not be built, or is too large to ship."""

    default_code = ErrorCode.SEARCH_INDEX
    default_hint = "Split the largest pages, or index less of them, and build again."


class DataFileError(SparkQuillError):
    """The data dashboard's practice files or their questions (``web/assets/data/``) break their format. ``issues`` lists every problem."""

    default_code = ErrorCode.DATA_FILE
    default_hint = "Fix the listed problems and build again."

    def __init__(self, message: str, issues: list[dict[str, str]] | None = None, **kwargs: Any) -> None:
        self.issues = list(issues or [])
        details = {"issues": self.issues, **(kwargs.pop("details", None) or {})}
        super().__init__(message, details=details, **kwargs)

    @property
    def user_message(self) -> str:
        shown = "; ".join(f"{i['path']}: {i['message']}" for i in self.issues[:5])
        more = f" (+{len(self.issues) - 5} more)" if len(self.issues) > 5 else ""
        return f"{self.message} {shown}{more}".strip()


class OfflineError(SparkQuillError):
    """The website's offline copy could not be saved or removed. Raised by the web app; here so both sides know the same errors."""

    default_code = ErrorCode.OFFLINE
    default_hint = "Reload the page and try again."


class ShareError(SparkQuillError):
    """A link with a deck in it is damaged, cut off or too long, or an address is not one a deck can come from."""

    default_code = ErrorCode.SHARE_LINK


class MathError(SparkQuillError):
    """Base class of every math error. ``except MathError`` catches them all."""

    default_code = ErrorCode.MATH


class MathSyntaxError(MathError):
    """Text can't be read as math. ``details["position"]`` says where, when that is known."""

    default_code = ErrorCode.MATH_SYNTAX


class MathDomainError(MathError):
    """The value does not exist: a division by zero, the logarithm of 0, a real square root of a negative number."""

    default_code = ErrorCode.MATH_DOMAIN


class MathShapeError(MathError):
    """Lists, vectors or matrices don't have the sizes an operation needs."""

    default_code = ErrorCode.MATH_SHAPE


class MathUnsolvedError(MathError):
    """There may be an answer, but SparkQuill has no exact method for it."""

    default_code = ErrorCode.MATH_UNSOLVED


class MathLimitError(MathError):
    """The numbers, powers or lists are too large to work out safely."""

    default_code = ErrorCode.MATH_LIMIT
    default_hint = "Try smaller numbers."


class MathConvergenceError(MathError):
    """A numeric method did not settle on a value."""

    default_code = ErrorCode.MATH_CONVERGENCE


class GraphError(MathError):
    """A graph breaks its format. ``issues`` lists every problem."""

    default_code = ErrorCode.MATH_GRAPH
    default_hint = "Fix the listed lines."

    def __init__(self, message: str, issues: list[dict[str, str]] | None = None, **kwargs: Any) -> None:
        self.issues = list(issues or [])
        details = {"issues": self.issues, **(kwargs.pop("details", None) or {})}
        super().__init__(message, details=details, **kwargs)

    @property
    def user_message(self) -> str:
        shown = "; ".join(f"{i['path']}: {i['message']}" for i in self.issues[:5])
        more = f" (+{len(self.issues) - 5} more)" if len(self.issues) > 5 else ""
        return f"{self.message} {shown}{more}".strip()


E = TypeVar("E", bound=SparkQuillError)
T = TypeVar("T")


def wrap_error(err: BaseException, cls: type[E] = SparkQuillError, message: str | None = None, **kwargs: Any) -> SparkQuillError:
    """Turn anything raised into a SparkQuillError, keeping it as ``__cause__``.

    SparkQuillErrors pass through unchanged.
    """
    if isinstance(err, SparkQuillError):
        return err
    wrapped = cls(message or str(err) or type(err).__name__, **kwargs)
    wrapped.__cause__ = err
    return wrapped


def ensure(condition: object, cls: type[E], message: str, **kwargs: Any) -> None:
    """Raise ``cls(message)`` unless ``condition`` is truthy."""
    if not condition:
        raise cls(message, **kwargs)


def attempt(fn: Callable[[], T], cls: type[E] = SparkQuillError) -> tuple[SparkQuillError | None, T | None]:
    """Run ``fn`` and return ``(error, value)`` instead of raising."""
    try:
        return None, fn()
    except Exception as err:  # noqa: BLE001 - normalised, never swallowed silently
        return wrap_error(err, cls), None


__all__ = [
    "ErrorCode", "SparkQuillError", "InvalidArgumentError", "DeckLoadError", "DeckValidationError",
    "QuestionValidationError", "QuizStateError", "StorageError", "ImportExportError",
    "LegacyFormatError", "RenderError", "BuildError", "LabValidationError", "LabStateError",
    "LessonValidationError", "SqlConsoleError", "SearchIndexError", "DataFileError", "ExamTopicsError", "AchievementsError", "OfflineError",
    "ShareError", "MathError", "MathSyntaxError", "MathDomainError", "MathShapeError", "MathUnsolvedError", "MathLimitError",
    "MathConvergenceError", "GraphError",
    "wrap_error", "ensure", "attempt",
]
