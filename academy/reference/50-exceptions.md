---
title: Exceptions and error handling
group: Robustness
summary: try/catch/finally, catch order, throw vs throw ex, guard clauses, custom exceptions, filters, and when to use Try or Result instead.
---
## try / catch / finally

```csharp
try
{
    string text = File.ReadAllText(path);
    int n = int.Parse(text);
}
catch (FileNotFoundException ex)            // most specific first
{
    Console.Error.WriteLine($"Missing: {ex.FileName}");
}
catch (FormatException)                     // no variable needed
{
    Console.Error.WriteLine("Not a number.");
}
catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)   // exception filter
{
    Console.Error.WriteLine($"Can't read: {ex.Message}");
}
finally
{
    Console.WriteLine("always runs");        // even after return or an uncaught exception
}
```

A general `catch (Exception)` placed **first** makes the specific ones unreachable (error CS0160).

## Rethrowing

```csharp
catch (Exception ex)
{
    logger.LogError(ex, "Save failed");
    throw;          // ✅ rethrows and KEEPS the original stack trace
    // throw ex;    // ❌ resets the stack trace to this line; you lose where it really failed
}
```

## Guard clauses

```csharp
ArgumentNullException.ThrowIfNull(hero);
ArgumentException.ThrowIfNullOrWhiteSpace(name);
ArgumentOutOfRangeException.ThrowIfNegative(amount);
ArgumentOutOfRangeException.ThrowIfGreaterThan(level, 50);
ObjectDisposedException.ThrowIf(_disposed, this);
```

## Which built-in exception?

| Exception | When |
|---|---|
| `ArgumentException` / `ArgumentNullException` / `ArgumentOutOfRangeException` | the caller passed a bad argument |
| `InvalidOperationException` | the object's current state doesn't allow this call |
| `NotSupportedException` | this type never supports the operation |
| `KeyNotFoundException` | lookup of a missing key |
| `FormatException` | text in the wrong format |
| `TimeoutException`, `OperationCanceledException` | async and timing |

## Custom exceptions

```csharp
public class InsufficientGoldException(int needed, int available)
    : InvalidOperationException($"Need {needed}g, have {available}g.")
{
    public int Needed { get; } = needed;
    public int Available { get; } = available;
}
```

Create one only when callers need to catch *that specific case* or need its extra data. The name ends in `Exception`.

## Exceptions vs Try vs Result

- **Exception:** something unexpected; the caller usually can't fix it right there (disk full, a bug).
- **Try pattern (`bool TryX(out T)`):** failure is normal and expected (parsing user input).
- **Result value (a record or union holding success or error):** expected failures with several reasons the caller should handle (validation errors).

> [!TIP]
> `throw;` on its own rethrows the current exception and keeps its stack trace. For failures you expect, such as bad user input, check first or use a `TryX` method; save exceptions for the truly unexpected, because they're comparatively expensive.

> [!PITFALL]
> An empty `catch { }` hides bugs and attacks. Catch only what you can handle, and log the rest.
