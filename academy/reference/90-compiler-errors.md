---
title: Common compiler errors and warnings
group: Troubleshooting
summary: The CS codes you'll actually hit, what each one means in plain words, and the usual fix.
---
Search this page for the code in your build output (e.g. `CS8602`).

## Errors (the build fails)

| Code | Plain meaning | Usual fix | Seen in |
|---|---|---|---|
| CS0029 | can't convert this type to that one, e.g. `if (obj)` | compare explicitly: `if (obj is not null)` | L4 |
| CS0103 | that name doesn't exist here | typo, missing `using`, or out of scope | — |
| CS0144 | can't create an abstract class | create a concrete subclass | L6 |
| CS0160 | a previous `catch` already catches this | put specific catches first | reference |
| CS0165 | local variable used before it's assigned | give it a value first | — |
| CS0177 | an `out` parameter isn't assigned on every path | assign it at the top | S2 |
| CS0246 | type or namespace not found | add the `using`, or a project/package reference | — |
| CS0266 | can't implicitly convert (explicit conversion exists) | cast, or handle the case: `int? → int` needs `?? 0` | L5 |
| CS0272 | the property's setter isn't accessible here | `private set` blocks outsiders; `protected set` allows subclasses | L1, L6 |
| CS1061 | type has no member with that name | check the variable's type: a `Character` variable can't see `Hero.Heal` | L6 |
| CS1503 | argument has the wrong type | pass the expected type | — |
| CS1612 | can't modify the return value (a struct copy) | replace the whole element: `list[0] = list[0] with { X = 5 }` | L4 |
| CS7036 | no argument for a required constructor parameter | call `: base(...)` with it | L6 |
| CS8510 | this pattern is already handled by an earlier arm | reorder: specific arms first | reference |
| CS9035 | a `required` member isn't set | set it in the object initializer | reference |

## Warnings (the build passes, but listen)

| Code | Plain meaning | Usual fix | Seen in |
|---|---|---|---|
| CS0114 | your method hides an inherited virtual one | add `override` (or `new` if hiding is really intended) | L6 Part 2 |
| CS4014 | an async call isn't awaited | `await` it | reference |
| CS8509 | switch expression doesn't cover every value | add a `_ =>` arm | L2 |
| CS8600 | converting a possible null to a non-nullable type | use `T?` or handle null | L5 |
| CS8602 | dereferencing something that may be null | check first or use `?.` | L5 |
| CS8604 | passing a possible null to a non-null parameter | check before calling | L5 |
| CS8618 | non-nullable property not set when the constructor exits | set it, make it `required`, or `T?` | L5 |

> [!TIP]
> Make warnings impossible to ignore while you learn:
> `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>` in the `.csproj` turns every warning into an error. Hover any code in VS Code or Rider to see the full message.
