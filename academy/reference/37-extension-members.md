---
title: Extension members
group: Types and objects
summary: Adding methods, properties, static members, operators and (C# 15) indexers to types you don't own, with both the classic and the extension-block syntax.
---
Extension members let you call `text.IsBlank` or `list.Shuffle()` as if they were part of `string` or `List<T>`, without editing those types or subclassing them.

## Classic extension methods (every C# version)

```csharp
public static class StringExtensions             // must be static, non-generic, top-level
{
    public static string Truncate(this string s, int max) =>   // "this" marks the receiver
        s.Length <= max ? s : s[..(max - 1)] + "…";
}

"A very long title".Truncate(8);                 // "A very …"
```

The class's namespace must be imported (`using`) where you call it.

## Extension blocks (C# 14+)

An `extension(...)` block names the receiver once and can hold **properties**, **static members** and **operators** as well as methods.

```csharp
public static class TextExtensions
{
    extension(string s)
    {
        public bool IsBlank => string.IsNullOrWhiteSpace(s);   // extension property
        public string Truncate(int max) => s.Length <= max ? s : s[..(max - 1)] + "…";
    }

    extension(string)                                            // no receiver name: static members
    {
        public static string Repeat(string part, int times) => string.Concat(Enumerable.Repeat(part, times));
    }
}

"  ".IsBlank;                    // true
string.Repeat("ab", 3);          // "ababab"  (looks like a static method on string)
```

## Generic receivers

```csharp
public static class SequenceExtensions
{
    extension<T>(IEnumerable<T> source)
    {
        public bool IsEmpty => !source.Any();
        public IEnumerable<T> WhereNotNull() => source.Where(x => x is not null);
    }

    extension<T>(IList<T> list)
    {
        public void Shuffle()
        {
            for (int i = list.Count - 1; i > 0; i--)
            {
                int j = Random.Shared.Next(i + 1);
                (list[i], list[j]) = (list[j], list[i]);
            }
        }
    }
}
```

## Extension indexers (C# 15)

```csharp
public static class GridExtensions
{
    extension(IEnumerable<int> sequence)
    {
        public int this[int index] => sequence.ElementAt(index);
    }
}

IEnumerable<int> numbers = Enumerable.Range(10, 5);
int third = numbers[2];          // 12
```

## Rules of thumb

- A real member always wins over an extension with the same signature.
- Extensions can't add fields or state, and they only see `public` (or `internal`, same assembly) members of the receiver.
- Name the class after what it extends (`StringExtensions`) and keep one theme per class.
- Don't extend `object` or very common types with niche helpers: they show up in everyone's autocomplete.

> [!PYTHON]
> Python lets you monkey-patch a class at run time. Extensions are the compile-time, opt-in version: nothing changes unless the namespace is imported, and the original type is untouched.
