import json
import re

import pytest

from sparkquill import errors as E
from tests.conftest import ROOT


def test_codes_match_the_web_app_exactly():
    js = (ROOT / "web/assets/js/core/errors.js").read_text(encoding="utf-8")
    block = js[js.index("export const ErrorCode"):js.index("});", js.index("export const ErrorCode"))]
    js_codes = dict(re.findall(r"(\w+): '(SQ_\w+)'", block))
    py_codes = {c.name: c.value for c in E.ErrorCode}
    assert js_codes == py_codes


@pytest.mark.parametrize("cls, code", [
    (E.InvalidArgumentError, "SQ_INVALID_ARGUMENT"), (E.DeckLoadError, "SQ_DECK_FETCH_FAILED"),
    (E.DeckValidationError, "SQ_DECK_INVALID"), (E.QuestionValidationError, "SQ_QUESTION_INVALID"),
    (E.QuizStateError, "SQ_QUIZ_STATE"), (E.StorageError, "SQ_STORAGE_UNAVAILABLE"),
    (E.ImportExportError, "SQ_IMPORT_FAILED"), (E.LegacyFormatError, "SQ_LEGACY_FORMAT"),
    (E.RenderError, "SQ_RENDER_FAILED"), (E.BuildError, "SQ_BUILD_FAILED"),
    (E.LabValidationError, "SQ_LAB_INVALID"), (E.LabStateError, "SQ_LAB_STATE"),
    (E.LessonValidationError, "SQ_LESSON_INVALID"), (E.SqlConsoleError, "SQ_SQL_CONSOLE"),
    (E.SearchIndexError, "SQ_SEARCH_INDEX"), (E.DataFileError, "SQ_DATA_FILE"),
    (E.SpeedrunError, "SQ_SPEEDRUN"), (E.ExamTopicsError, "SQ_EXAM_TOPICS"),
    (E.AchievementsError, "SQ_ACHIEVEMENTS"), (E.OfflineError, "SQ_OFFLINE"),
    (E.ShareError, "SQ_SHARE_LINK"),
])
def test_subclasses_have_their_own_code(cls, code):
    err = cls("boom")
    assert isinstance(err, E.SparkQuillError)
    assert err.code.value == code
    assert code in str(err)


def test_class_names_match_the_web_app():
    js = (ROOT / "web/assets/js/core/errors.js").read_text(encoding="utf-8")
    js_classes = set(re.findall(r"export class (\w+Error) extends", js))
    py_classes = {n for n, c in vars(E).items() if isinstance(c, type) and issubclass(c, E.SparkQuillError)}
    assert js_classes <= py_classes  # Python adds BuildError
    assert py_classes - js_classes == {"BuildError"}


def test_invalid_argument_is_also_a_value_error():
    with pytest.raises(ValueError):
        raise E.InvalidArgumentError("x")


def test_wrap_keeps_cause_and_passes_through():
    original = OSError("disk")
    wrapped = E.wrap_error(original, E.StorageError, "Could not save")
    assert isinstance(wrapped, E.StorageError) and wrapped.__cause__ is original
    same = E.QuizStateError("x")
    assert E.wrap_error(same, E.StorageError) is same


def test_validation_error_lists_issues_and_serialises():
    issues = [{"path": f"q[{i}]", "message": "bad"} for i in range(7)]
    err = E.DeckValidationError("Deck invalid.", issues)
    assert "q[0]: bad" in err.user_message and "+2 more" in err.user_message
    data = json.loads(json.dumps(err.to_dict()))
    assert data["code"] == "SQ_DECK_INVALID" and len(data["details"]["issues"]) == 7


def test_ensure_and_attempt():
    E.ensure(True, E.InvalidArgumentError, "no")
    with pytest.raises(E.InvalidArgumentError):
        E.ensure(0, E.InvalidArgumentError, "no")
    assert E.attempt(lambda: 42) == (None, 42)
    err, value = E.attempt(lambda: 1 / 0, E.ImportExportError)
    assert isinstance(err, E.ImportExportError) and value is None
