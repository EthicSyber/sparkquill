# SparkQuill exceptions toolkit

`site/assets/js/core/errors.js` defines every error SparkQuill raises on purpose. It has no DOM dependencies, so it works in the browser and in Node tests.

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

Every instance has `name`, `code`, `message`, `hint` (user-facing advice), `details` (JSON-safe context), `cause` (the original error), `timestamp`, `userMessage` and `toJSON()`.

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
| `SQ_LEGACY_FORMAT` | Unknown file format |
| `SQ_RENDER_FAILED` | UI rendering failed |

Codes are a public contract. Add new ones at the end of their group; never rename or reuse one.

## Helpers

```js
import { wrapError, ensure, attempt, isSparkQuillError, DeckLoadError } from './errors.js';

// Keep the original error as `cause`.
throw wrapError(err, DeckLoadError, 'Could not load the deck.');

// Guard clauses.
ensure(limit > 0, InvalidArgumentError, 'Limit must be positive.');

// Go-style results, for sync or async work.
const [error, deck] = await attempt(() => loadDeck(id, { store }));
```

## In the UI

- `boot(page)` in `ui/shell.js` catches anything a page throws and shows a fault panel with a Retry button.
- `showFault(err, { container, retry })` for unrecoverable problems in one part of a page.
- `toastError(err)` for recoverable problems.
- Global `error` and `unhandledrejection` handlers report anything else as a toast, so nothing fails silently.
- The fault panel's **Technical details** section shows `toJSON()`, which helps with bug reports.
