---
title: Classes and dataclasses
group: Language
summary: Classes, __init__ and self, properties, class and static methods, inheritance, dunder methods, dataclasses, enums and protocols.
---
## A class

```python
class Account:
    interest = 0.02                      # class attribute: shared by all instances

    def __init__(self, owner: str, balance: float = 0.0):
        self.owner = owner               # instance attributes
        self._balance = balance          # leading _ means "internal, please don't touch"

    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("amount must be positive")
        self._balance += amount

    @property
    def balance(self) -> float:          # read like an attribute: acct.balance
        return self._balance

    def __repr__(self) -> str:           # what you see in the REPL and debugger
        return f"Account({self.owner!r}, {self._balance})"

acct = Account("Ada")
acct.deposit(50)
acct.balance        # 50.0
```

`self` is the instance, passed automatically. There are no real private members; `__name` (two underscores) only mangles the name.

## Class methods and static methods

```python
class Temperature:
    def __init__(self, celsius): self.celsius = celsius

    @classmethod
    def from_fahrenheit(cls, f):          # alternative constructor
        return cls((f - 32) * 5 / 9)

    @staticmethod
    def is_valid(c):                       # plain function living in the class
        return c >= -273.15
```

## Inheritance

```python
class Savings(Account):
    def __init__(self, owner, balance=0.0, limit=3):
        super().__init__(owner, balance)
        self.withdrawals_left = limit

    def __repr__(self):
        return f"Savings({self.owner!r}, {self.balance})"

isinstance(Savings("x"), Account)   # True
```

Prefer composition (an object *has* another) over deep inheritance trees. For an abstract base, use `abc.ABC` and `@abstractmethod`.

## Dunder methods

| Method | Powers |
|---|---|
| `__init__` | construction |
| `__repr__` / `__str__` | `repr(x)` / `str(x)` and `print(x)` |
| `__eq__` / `__lt__` / `__hash__` | `==`, `<` and sorting, use as a dict key |
| `__len__` / `__getitem__` / `__iter__` / `__contains__` | `len(x)`, `x[i]`, `for`, `in` |
| `__add__` / `__mul__` … | operators |
| `__enter__` / `__exit__` | `with x:` |
| `__call__` | `x()` |
| `__bool__` | truthiness |

## Dataclasses: classes for data

```python
from dataclasses import dataclass, field, asdict

@dataclass
class Task:
    title: str
    priority: int = 3
    tags: list[str] = field(default_factory=list)   # never a mutable default directly
    done: bool = False

t = Task("Write tests", tags=["dev"])
t                     # Task(title='Write tests', priority=3, tags=['dev'], done=False)
t == Task("Write tests", tags=["dev"])   # True: __eq__ generated
asdict(t)             # plain dict, ready for json.dumps
```

Options: `@dataclass(frozen=True)` (immutable and hashable), `order=True` (sorting), `slots=True` (less memory, fewer typos), `kw_only=True`. Add validation in `__post_init__(self)`.

> [!TIP]
> Reach for a dataclass whenever you were about to pass a dict with fixed keys around. You get a constructor, a readable `repr`, equality, and type hints your editor understands. For validation of untrusted input (JSON from an API), see [Pydantic](/python-reference/popular-libraries).

## Enums

```python
from enum import Enum, StrEnum, auto

class Level(Enum):
    LOW = 1
    HIGH = 2

class Color(StrEnum):       # members are also strings
    RED = auto()            # 'red'

Level.HIGH.name, Level.HIGH.value, Level(1)   # ('HIGH', 2, <Level.LOW: 1>)
```

## Protocols: duck typing with types

```python
from typing import Protocol

class Notifier(Protocol):
    def send(self, message: str) -> None: ...

class Email:
    def send(self, message: str) -> None: print("email:", message)

def alert(n: Notifier) -> None:   # any object with send(str) fits; no inheritance needed
    n.send("disk full")
```

## Try it

```python
from dataclasses import dataclass, field

@dataclass(order=True)
class Item:
    price: float
    name: str = field(compare=False)

cart = [Item(3.5, "tea"), Item(1.25, "bun"), Item(9.0, "book")]
print(sorted(cart)[0])
print(f"total: {sum(i.price for i in cart):.2f}")
```
