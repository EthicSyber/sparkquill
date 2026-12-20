---
title: "How to: debug a C# program"
group: How to
summary: Breakpoints, stepping and watches in VS Code and Rider, reading a stack trace, Debug.WriteLine and Debug.Assert, debugging tests, and a checklist for when you're stuck.
---
## Read the stack trace first

```text
Unhandled exception. System.NullReferenceException: Object reference not set to an instance of an object.
   at PocketQuest.Inventory.Total() in /src/PocketQuest/Inventory.cs:line 42
   at PocketQuest.Program.<Main>$(String[] args) in /src/PocketQuest/Program.cs:line 9
```

- The **first line** is the exception type and message.
- The **top frame** (`Inventory.cs:line 42`) is where it was thrown. Start there.
- Frames below show who called it. Your code is usually more interesting than framework frames.
- `---> ` introduces an **inner exception**: the original cause. Read the innermost one.

## Breakpoints in VS Code or Rider

1. Install the **C# Dev Kit** extension (VS Code) or open the folder in Rider.
2. Click in the gutter next to a line number: a red dot is a breakpoint.
3. Press **F5** (Run and Debug). The program stops at the breakpoint.

| Key (VS Code) | Action |
|---|---|
| F5 | continue to the next breakpoint |
| F10 | step over: run this line |
| F11 | step into the method on this line |
| Shift+F11 | step out of the current method |
| Shift+F5 | stop |

While paused: hover a variable to see it, add expressions to **Watch**, and look at the **Call Stack** panel. Right-click a breakpoint to make it **conditional** (`hero.Hp < 0`) or a **logpoint** that prints without stopping.

## Print debugging, done right

```csharp
using System.Diagnostics;

Debug.WriteLine($"Total so far: {total}");      // only in Debug builds; shows in the debug console
Debug.Assert(hp >= 0, "hp went negative");      // stops in Debug builds if false; removed in Release
Console.Error.WriteLine($"DEBUG items={items.Count}");   // quick and dirty, stderr keeps stdout clean
```

Use `[DebuggerDisplay("{Name} ({Hp} hp)")]` on a class to make it readable in the debugger.

## Debugging tests

- VS Code: the Testing panel has **Debug Test** on each test.
- CLI: `dotnet test --filter "FullyQualifiedName~Hit_never" --logger "console;verbosity=detailed"`.

## Exceptions you'll meet first

| Exception | Usual cause |
|---|---|
| `NullReferenceException` | something was `null`; turn on nullable warnings and read them |
| `IndexOutOfRangeException` / `ArgumentOutOfRangeException` | off-by-one, an empty list, `list[list.Count]` |
| `InvalidOperationException: Sequence contains no elements` | `First()` or `Single()` on an empty sequence; use `FirstOrDefault()` |
| `KeyNotFoundException` | `dict[key]` for a missing key; use `TryGetValue` |
| `FormatException` | `int.Parse` on bad text; use `TryParse` |
| `InvalidOperationException: Collection was modified` | changing a list inside its own `foreach`; loop over a copy or use `RemoveAll` |
| `FileNotFoundException` / `DirectoryNotFoundException` | a relative path from the wrong working folder; print `Path.GetFullPath(path)` |

## When you're stuck

1. Reproduce it with the smallest input you can.
2. Read the whole error, including inner exceptions.
3. Check your assumptions: print or watch the values going in, not just the result.
4. Change one thing at a time and re-run.
5. Explain the code line by line out loud (rubber-duck debugging). It works embarrassingly often.
6. Search the exact error code (`CS8602`, `NETSDK1045`); see [compiler errors](/reference/compiler-errors).
