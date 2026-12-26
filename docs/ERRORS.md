# SparkQuill exceptions toolkit

SparkQuill has one set of errors in two languages:

- Python: `src/sparkquill/errors.py` (`from sparkquill.errors import ...`)
- Web: `web/assets/js/core/errors.js` (no DOM dependencies, so it also runs in Node tests)

The class names and `SQ_*` codes are identical in both. `tests/test_errors.py` fails if they drift apart.

## Classes

| Class | Default code | Raised when |
|---|---|---|
| `SparkQuillError` | `SQ_UNKNOWN` | Base class. Use a subclass instead |
| `InvalidArgumentError` | `SQ_INVALID_ARGUMENT` | A function got bad input (bad limit, unknown difficulty) |
| `DeckLoadError` | `SQ_DECK_FETCH_FAILED` | A deck or the catalog could not be found, fetched or parsed |
| `DeckValidationError` | `SQ_DECK_INVALID` | A deck or catalog breaks the schema. Has `issues: {path, message}[]` |
| `QuestionValidationError` | `SQ_QUESTION_INVALID` | One question breaks the schema. Has `issues` |
| `QuizStateError` | `SQ_QUIZ_STATE` | The engine was used out of order, or a saved run can't be resumed |
| `StorageError` | `SQ_STORAGE_UNAVAILABLE` | Browser storage is blocked, full or corrupt |
| `ImportExportError` | `SQ_IMPORT_FAILED` | An imported file is not JSON or is too large |
| `LegacyFormatError` | `SQ_LEGACY_FORMAT` | An imported file is in no format SparkQuill recognises |
| `RenderError` | `SQ_RENDER_FAILED` | A page element is missing or the UI could not draw |
| `BuildError` (Python only) | `SQ_BUILD_FAILED` | `sparkquill build` found problems and wrote nothing |
| `LabValidationError` | `SQ_LAB_INVALID` | A Terminal Lab file breaks the lab schema. Has `issues` |
| `LabStateError` | `SQ_LAB_STATE` | A lab session was used after its time ran out, or a saved lab can't be resumed |
| `LessonValidationError` | `SQ_LESSON_INVALID` | An Academy lesson, track or page breaks the lesson format (Python), or an imported notes file is damaged (web). Has `issues` |
| `SqlConsoleError` | `SQ_SQL_CONSOLE` | The SQL console could not start (SQLite or the sample database didn't load, web), or its exercise file is invalid or a model solution doesn't run (Python). Has `issues`. A learner's own SQL error is not an exception: it is shown as SQLite's message |
| `SpeedrunError` | `SQ_SPEEDRUN` | The speed-run ladders are damaged (web), or their file breaks its format (Python). Has `issues` |
| `ExamTopicsError` | `SQ_EXAM_TOPICS` | The topics of an exam are damaged or not there (web), or a file in `exams/` breaks its format (Python). Has `issues` |
| `AchievementsError` | `SQ_ACHIEVEMENTS` | The list of achievements is damaged (web), or a file in `achievements/` breaks its format (Python). Has `issues` in Python |
| `SearchIndexError` | `SQ_SEARCH_INDEX` | The Academy's full-text index is too large to ship (Python), or did not load or is damaged (web: search falls back to titles and summaries) |
| `DataFileError` | `SQ_DATA_FILE` | The data dashboard can't open a file: it is damaged, too large, or stored in a way the page can't read (web), or the practice files don't match their list (Python). Has `issues` in Python |
| `OfflineError` | `SQ_OFFLINE` | The offline copy could not be saved, updated or removed (web only) |
| `ShareError` | `SQ_SHARE_LINK` | A link with a deck or lab in it is damaged, cut off or too long, or an address is not one they can come from |
| `MathError` | `SQ_MATH` | Base class of every math error: `except MathError` catches the ones below |
| `MathSyntaxError` | `SQ_MATH_SYNTAX` | Text, a formula or a tool's values can't be read as math |
| `MathDomainError` | `SQ_MATH_DOMAIN` | The value doesn't exist: a division by zero, the logarithm of 0, an even root of a negative number where only real numbers fit |
| `MathShapeError` | `SQ_MATH_SHAPE` | Lists, vectors or matrices don't have the sizes the operation needs |
| `MathUnsolvedError` | `SQ_MATH_UNSOLVED` | There may be an answer, but SparkQuill has no exact method for it |
| `MathLimitError` | `SQ_MATH_LIMIT` | The numbers, powers or lists are too large to work out safely |
| `MathConvergenceError` | `SQ_MATH_CONVERGENCE` | A numeric method didn't settle on a value |
| `GraphError` | `SQ_MATH_GRAPH` | A graph breaks its [format](MATH.md#draw-a-graph). Has `issues` |

Every instance has `code`, `message`, `hint` (user-facing advice), `details` (JSON-safe context), the original error as its cause, and a timestamp. JavaScript adds `userMessage` and `toJSON()`; Python has `user_message` and `to_dict()`. In Python, `InvalidArgumentError` is also a `ValueError`.

## Codes

| Code | Meaning |
|---|---|
| `SQ_UNKNOWN` | Unclassified error |
| `SQ_INVALID_ARGUMENT` | Bad input to a function |
| `SQ_DECK_NOT_FOUND` | No deck with that id, or a 404 |
| `SQ_DECK_FETCH_FAILED` | Network failure or a non-OK HTTP status |
| `SQ_DECK_TIMEOUT` | The request took longer than 10 seconds |
| `SQ_DECK_PARSE_FAILED` | The server returned invalid JSON |
| `SQ_DECK_INVALID` | The deck failed schema validation |
| `SQ_CATALOG_INVALID` | `index.json` is invalid or disagrees with a deck file |
| `SQ_QUESTION_INVALID` | One question failed validation |
| `SQ_QUIZ_STATE` | Engine called out of order, or a stale saved run |
| `SQ_QUIZ_EMPTY` | No questions match the chosen filters |
| `SQ_QUIZ_ANSWER_INVALID` | No choice, too many choices, or an unknown choice id |
| `SQ_STORAGE_UNAVAILABLE` | localStorage is blocked; SparkQuill falls back to memory |
| `SQ_STORAGE_QUOTA` | localStorage is full |
| `SQ_STORAGE_CORRUPT` | Saved data could not be parsed and was cleared |
| `SQ_IMPORT_FAILED` | The imported file could not be read |
| `SQ_IMPORT_TOO_LARGE` | The imported file is over 2 MB |
| `SQ_EXPORT_FAILED` | Export failed |
| `SQ_LEGACY_FORMAT` | Not a SparkQuill deck; the hint says what a deck file starts with |
| `SQ_RENDER_FAILED` | UI rendering failed |
| `SQ_BUILD_FAILED` | The site build stopped; `details.problems` lists why |
| `SQ_LAB_NOT_FOUND` | No Terminal Lab with that id (raised as `DeckLoadError`) |
| `SQ_LAB_INVALID` | A lab file, or the lab index, failed validation |
| `SQ_LAB_STATE` | A lab was used after its time ran out, or a saved lab is out of date |
| `SQ_LESSON_INVALID` | An Academy file failed validation, or an Academy notes import was refused |
| `SQ_SQL_CONSOLE` | The SQL console's engine, database or exercise file failed to load or validate |
| `SQ_SPEEDRUN` | The speed-run ladder file failed to validate |
| `SQ_SEARCH_INDEX` | The Academy's full-text index could not be built, or failed to load |
| `SQ_DATA_FILE` | A data file could not be opened, or the data dashboard's practice files are incomplete |
| `SQ_OFFLINE` | The offline copy of the site could not be saved, updated or removed |
| `SQ_SHARE_LINK` | A share link is damaged, cut off, too long or holds no deck or lab |
| `SQ_SHARE_ADDRESS` | An address is not a public file or Gist on GitHub (web only) |
| `SQ_MATH` | Any other math error |
| `SQ_MATH_SYNTAX` | Something can't be read as math |
| `SQ_MATH_DOMAIN` | The value doesn't exist, such as `1/0` |
| `SQ_MATH_SHAPE` | Sizes that don't fit, such as adding a vector of 2 to one of 3 |
| `SQ_MATH_UNSOLVED` | No exact method for this problem |
| `SQ_MATH_LIMIT` | Too large to work out safely |
| `SQ_MATH_CONVERGENCE` | A numeric method didn't settle |
| `SQ_MATH_GRAPH` | A graph's lines have mistakes |

Codes are a public contract. Add new ones at the end of their group; never rename or reuse one.

## Helpers

Python:

```python
from sparkquill.errors import wrap_error, ensure, attempt, DeckLoadError, InvalidArgumentError

try:
    data = path.read_text()
except OSError as err:
    raise wrap_error(err, DeckLoadError, "Could not read the deck.") from err

ensure(limit > 0, InvalidArgumentError, "Limit must be positive.")
error, deck = attempt(lambda: load_deck(path))
```

JavaScript:

```js
import { wrapError, ensure, attempt, isSparkQuillError, DeckLoadError } from './errors.js';

// Keep the original error as `cause`.
throw wrapError(err, DeckLoadError, 'Could not load the deck.');

// Guard clauses.
ensure(limit > 0, InvalidArgumentError, 'Limit must be positive.');

// Go-style results, for sync or async work.
const [error, deck] = await attempt(() => loadDeck(id, { store }));
```

## In the CLI

Every command catches `SparkQuillError`, prints the code, message, each issue and the hint, and exits with status 1. Anything else is a bug and shows a normal traceback.

## In the web app

- `boot(page)` in `ui/shell.js` catches anything a page throws and shows a fault panel with a Retry button.
- `showFault(err, { container, retry })` for unrecoverable problems in one part of a page.
- `toastError(err)` for recoverable problems.
- Global `error` and `unhandledrejection` handlers report anything else as a toast, so nothing fails silently.
- The fault panel's **Technical details** section shows `toJSON()`, which helps with bug reports.
