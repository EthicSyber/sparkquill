---
title: Control flow
group: Control flow and patterns
summary: if/else, for, foreach, while, do/while, switch statements, and break, continue and return.
---
## if / else

```csharp
if (hp <= 0)
    Console.WriteLine("dead");
else if (hp < 10)
    Console.WriteLine("low");
else
    Console.WriteLine("ok");
```

The condition must be a `bool`. There's no truthiness: `if (list)`, `if (count)` and `if (name)` don't compile.

## Loops

```csharp
for (int i = 0; i < 3; i++) { }          // counted
foreach (var item in items) { }           // any IEnumerable
while (hero.IsAlive) { }                  // check first
do { input = Console.ReadLine(); }        // run at least once
while (string.IsNullOrEmpty(input));

for (int i = items.Count - 1; i >= 0; i--) { }   // backwards: safe for removing items by index
```

## Switch statement

```csharp
switch (choice)
{
    case 1:
        Attack();
        break;
    case 2 or 3:                  // patterns work in case labels too
        UseItem();
        break;
    case > 9:
        Console.WriteLine("too big");
        break;
    default:
        Console.WriteLine("?");
        break;
}
```

Every case must end with `break`, `continue`, `return`, `throw` or `goto`. There's no fall-through between non-empty cases.

## Jumping

| Keyword | Inside a loop | Inside a switch inside a loop |
|---|---|---|
| `break` | leaves the loop | leaves **only the switch** |
| `continue` | next iteration | next iteration of the **loop** |
| `return` | leaves the method | leaves the method |

To leave a loop from inside a switch, set a flag and `continue`, or move the loop into a method and `return`.

> [!PYTHON]
> `foreach (var x in items)` is `for x in items:`. `for (int i = 0; i < n; i++)` is `for i in range(n):`. Python has no `do/while`. There's no `for/else`; use a flag or LINQ's `Any`.

> [!PITFALL]
> Modifying a `List<T>` inside `foreach` over it throws `InvalidOperationException`. Loop over a copy (`foreach (var x in list.ToList())`), loop backwards by index, or use `list.RemoveAll(predicate)`.
