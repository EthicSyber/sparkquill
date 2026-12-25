---
title: "JV5: Classes that protect themselves"
group: "Part 1: First programs"
summary: Bundle data with the rules that guard it. Fields, constructors, private and copies, and a gift card nobody can overdraw or rewrite.
decks: [java]
---
## What you'll build

A `Purse` class for a gift card. It pays, it remembers, and it can't be cheated:

```text
$ java Main.java
Coffee: true
Laptop: false
Balance: 4650
History: [5000, -350]
Purse[card ending in 1234]
```

## What you'll learn

- Classes, objects, fields and constructors
- `private`, `public`, `final` and `static`
- Split a program into several files
- Hand out copies, not the original
- **Secure habit 6:** make wrong states impossible

## Classes and objects

So far your data lay around in variables, and any line could change it. A **class** keeps data together with the methods that work on it. It's a plan. An **object** is a thing made from that plan with `new`:

```java
class Counter {
    int value = 0;

    void add() {
        value++;
    }
}

void main() {
    Counter doors = new Counter();
    Counter windows = new Counter();
    doors.add();
    doors.add();
    windows.add();
    IO.println(doors.value + " " + windows.value);
}
```

```text
2 1
```

`value` is a **field**: a variable that belongs to an object. Each object has its own.

## Break it: a purse with two holes

Here is a purse that trusts everybody:

```java
class LeakyPurse {
    long balance;
    long[] history = {500, -200};

    long[] history() {
        return history;
    }
}

void main() {
    LeakyPurse purse = new LeakyPurse();
    purse.balance = 300;
    purse.balance = purse.balance - 1_000;
    IO.println("Balance: " + purse.balance);

    long[] list = purse.history();
    list[1] = 0;
    IO.println("The purse now says: " + Arrays.toString(purse.history()));
}
```

```text
$ java Leaky.java
Balance: -700
The purse now says: [500, 0]
```

**Hole one** is the balance. Any line in the program can set it to anything, even below zero. If it's wrong one day, you have to search the whole program for the culprit.

**Hole two** is harder to see. `history()` only *returns* something, so it looks harmless. But you know from JV4 that it hands out the array itself, not a copy. The caller wiped the payment of 200 out of the purse's memory without touching the purse.

## Secure habit 6: make wrong states impossible

> [!TIP]
> Decide what must **always** be true about an object, such as "the balance is never negative". Then write the class so that no other code is able to break it.

Such a sentence is called an **invariant**. You protect it with four tools.

**1. `private` fields.** Only code inside the class can touch them. The compiler does the guarding, and it checks every line of the program.

**2. A constructor that checks.** The **constructor** has the name of the class and runs at `new`. If it refuses, there is no object. So every object that exists is a good one.

**3. Methods that keep the rule.** Outsiders can't set the balance. They can ask to `load` or `pay`, and each of these checks first and changes afterwards.

**4. Copies at the border.** An array that comes in or goes out is copied.

## Build Purse

A bigger program gets one file per class. Make a folder `purse` with a file `Purse.java`:

```java
import java.util.Arrays;

/** A gift card with money on it. The balance is never negative. */
public class Purse {
    public static final long MAX_AMOUNT = 100_000;

    private final String cardNumber;
    private long balance = 0;
    private long[] history = new long[0];

    public Purse(String cardNumber) {
        if (cardNumber == null || !cardNumber.matches("[0-9]{16}")) {
            throw new IllegalArgumentException("a card number has 16 digits");
        }
        this.cardNumber = cardNumber;
    }

    public void load(long cents) {
        requireAmount(cents);
        balance = Math.addExact(balance, cents);
        remember(cents);
    }

    /** Pays if there is enough money. Returns false, and changes nothing, if there isn't. */
    public boolean pay(long cents) {
        requireAmount(cents);
        if (cents > balance) {
            return false;
        }
        balance = balance - cents;
        remember(-cents);
        return true;
    }

    public long balance() {
        return balance;
    }

    public long[] history() {
        return history.clone();
    }

    @Override
    public String toString() {
        return "Purse[card ending in " + cardNumber.substring(12) + "]";
    }

    private void remember(long change) {
        history = Arrays.copyOf(history, history.length + 1);
        history[history.length - 1] = change;
    }

    private static void requireAmount(long cents) {
        if (cents < 1 || cents > MAX_AMOUNT) {
            throw new IllegalArgumentException("an amount is 1 to " + MAX_AMOUNT + " cents");
        }
    }
}
```

Step by step:

- **`public`** can be used from everywhere, **`private`** only in here. Start with `private`, and open up only what others need.
- **`this.cardNumber = cardNumber`**: `this` is the object itself. The left side is its field, the right side is the parameter with the same name.
- **`private final`**: the card number is set once and never changes.
- **`static`** belongs to the class, not to one object. There is one `MAX_AMOUNT` for all purses, and `requireAmount` doesn't need to know any purse.
- **`pay` returns `false`** when there's too little money. That's a normal thing in a shop. A negative amount isn't normal, it's a mistake in the program or an attack, so it throws.
- **Check, then change.** `load` works out the new balance before it writes anything down. If `addExact` throws, the purse is as it was.
- **`toString`** is what you see when you print an object. `@Override` says that you replace a method every object already has, and the compiler checks the name. Print only the end of the card number: objects end up in logs, and logs are read by many people.

> [!PITFALL]
> `toString` is the most common way for secrets to get into a log. Nobody writes `log(password)`. Somebody writes `log(user)`, and the user's `toString` contains everything.

Then `Main.java`, next to it:

```java
void main() {
    Purse purse = new Purse("4000123412341234");
    purse.load(5_000);
    IO.println("Coffee: " + purse.pay(350));
    IO.println("Laptop: " + purse.pay(99_900));
    IO.println("Balance: " + purse.balance());
    IO.println("History: " + Arrays.toString(purse.history()));
    IO.println(purse);
}
```

`java Main.java` finds `Purse.java` in the same folder and compiles it too. A file with its own class doesn't get the common packages by itself, so `Purse.java` needs `import java.util.Arrays;`.

Now try to rob it. This is `Thief.java`, in the same folder:

```java
void main() {
    Purse purse = new Purse("4000123412341234");
    purse.balance = 1_000_000;
}
```

```text
$ java Thief.java
Thief.java:3: error: balance has private access in Purse
    purse.balance = 1_000_000;
         ^
1 error
error: compilation failed
```

> [!PITFALL]
> `private` guards a class against **other files**. Classes that you write into the same small program file, next to `main`, can still see each other's private fields. That's one more reason to give an important class a file of its own.

## Check it

```java
void check(boolean ok, String what) {
    IO.println((ok ? "ok    " : "WRONG ") + what);
}

boolean refusesToLoad(Purse purse, long cents) {
    try {
        purse.load(cents);
        return false;
    } catch (IllegalArgumentException e) {
        return true;
    }
}

void main() {
    Purse purse = new Purse("4000123412341234");
    purse.load(1_000);

    check(purse.pay(1_000), "pays the whole balance");
    check(purse.balance() == 0, "and is empty then");
    check(!purse.pay(1), "refuses one cent too many");
    check(purse.balance() == 0, "a refused payment changes nothing");

    check(refusesToLoad(purse, 0), "refuses to load 0");
    check(refusesToLoad(purse, -500), "refuses a negative amount");
    check(refusesToLoad(purse, Purse.MAX_AMOUNT + 1), "refuses too much");

    purse.history()[0] = 999_999;
    check(purse.history()[0] == 1_000, "nobody rewrites the history");
    check(!purse.toString().contains("4000"), "the card number stays private");
}
```

```text
$ java PurseCheck.java
ok    pays the whole balance
ok    and is empty then
ok    refuses one cent too many
ok    a refused payment changes nothing
ok    refuses to load 0
ok    refuses a negative amount
ok    refuses too much
ok    nobody rewrites the history
ok    the card number stays private
```

`try` runs something that may throw, and `catch` says what to do then. Here an exception is the **right** answer, so catching it means "ok". JV8 is all about this.

Look at what is checked: not only that paying works, but above all that cheating doesn't. Do that for everything you build. An attacker tests those cases too.

## Practice

**1.** Write a class `Thermostat` that holds a temperature from 5 to 30 degrees, starts at 20, and has `warmer()` and `colder()`. At the ends, it stays where it is.

:::solution
```java
class Thermostat {
    private int degrees = 20;

    void warmer() {
        degrees = Math.min(30, degrees + 1);
    }

    void colder() {
        degrees = Math.max(5, degrees - 1);
    }

    int degrees() {
        return degrees;
    }
}

void main() {
    Thermostat t = new Thermostat();
    for (int i = 0; i < 50; i++) {
        t.warmer();
    }
    IO.println(t.degrees());
}
```

```text
30
```

There's no `setDegrees`, so there's nothing to misuse.
:::

**2.** This class takes an array in its constructor. Find the hole and close it.

```java
class Team {
    private final String[] members;

    Team(String[] members) {
        this.members = members;
    }

    boolean has(String name) {
        return Arrays.asList(members).contains(name);
    }
}
```

:::hint
Who else still has the array after the constructor is done?
:::

:::solution
The caller kept the array and can put a new name in it later:

```java
class Team {
    private final String[] members;

    Team(String[] members) {
        this.members = members.clone();
    }

    boolean has(String name) {
        return Arrays.asList(members).contains(name);
    }
}

void main() {
    String[] names = {"ada", "grace"};
    Team team = new Team(names);
    names[0] = "mallory";
    IO.println(team.has("mallory"));
}
```

```text
false
```

`final` didn't help: it only means that `members` always points to the same array. What is **in** the array can still change. If you also want to check the names, copy first and check the copy.
:::

**3.** Add `moveTo(Purse other, long cents)` to `Purse`. No money may appear or vanish, whatever goes wrong.

:::hint
What if `other` is `null`? What if it's the same purse?
:::

:::solution
```java
public boolean moveTo(Purse other, long cents) {
    if (other == null || other == this) {
        throw new IllegalArgumentException("needs another purse");
    }
    requireAmount(cents);
    Math.addExact(other.balance, cents);   // throws before anything has changed
    if (!pay(cents)) {
        return false;
    }
    other.load(cents);
    return true;
}
```

Everything that can fail comes first. After `pay` has taken the money, `load` can't refuse it any more. Between two computers this gets much harder, and databases have a tool for it (JV13).
:::

## Quick reference

| Task | How |
|---|---|
| Make an object | `Purse p = new Purse("...");` |
| Only for this class | `private` |
| Set once | `private final` |
| One for all objects | `static` |
| The object itself | `this` |
| Refuse bad values | `throw new IllegalArgumentException("why")` |
| Give an array out | `return array.clone();` |
| Text for printing | `@Override public String toString()` |

## Self-check

**Q1.** What does it mean that a constructor throws an exception?

:::answer
No object comes out of `new`. So nobody ever holds one that breaks the rules.
:::

**Q2.** A field is `private`, but the class returns it, and it's an array. What is the danger?

:::answer
The caller gets the same array and can change its contents. `private` protects the variable, not what it points to. Return a copy.
:::

**Q3.** Why does `pay` return `false` for too little money, but throw for a negative amount?

:::answer
Too little money happens to honest customers, and the caller has to deal with it. A negative amount never happens in normal use. It's a mistake or an attack, so stopping is right.
:::

## Checkpoint

You can write classes that defend themselves. Next: [records, enums and access decisions](/tracks/java-foundations/jv06-records-and-enums), where the compiler tells you about the case you forgot.
