---
title: "JV8: When things go wrong"
group: "Part 2: Real tools"
summary: Throw, catch and pass on exceptions, write your own, and see how two empty braces switch off a security check.
decks: [java]
---
## What you'll build

`paydesk`, which takes payments line by line. It survives every bad line, and it never tells a stranger more than they need:

```text
$ java Paydesk.java 2>log.txt
> pay ada 1200
Paid. Left: 3800
> pay ada lots
The amount must be a whole number of cents.
> pay eve 5
This payment isn't possible.
> pay ada 666
Something went wrong on our side. Nothing was paid. Please quote E-ec34ea0e.
> pay ada 100
Paid. Left: 3700
> quit
```

The amount 666 makes the program fail on purpose. This is what went into the log instead of onto the screen:

```text
$ cat log.txt
[log] E-ec34ea0e java.lang.IllegalStateException: card service at 10.0.0.7 refused user 'paydesk'
```

## What you'll learn

- `throw`, `try`, `catch` and `finally`
- Checked and unchecked exceptions
- Exceptions of your own, with a cause
- What to tell people, and what to log
- **Secure habit 9:** never swallow an exception

## What an exception does

`throw` ends the method at once. It also ends the method that called it, and the one before that, until somebody **catches** the exception. If nobody does, the program stops and prints the way it came:

```java
int parsePort(String text) {
    int port = Integer.parseInt(text);
    if (port < 1 || port > 65_535) {
        throw new IllegalArgumentException("a port is 1 to 65535, not " + port);
    }
    return port;
}

void main() {
    IO.println(parsePort("443"));
    IO.println(parsePort("70000"));
}
```

```text
443
Exception in thread "main" java.lang.IllegalArgumentException: a port is 1 to 65535, not 70000
	at Main.parsePort(Main.java:4)
	at Main.main(Main.java:11)
```

The list at the end is the **stack trace**. Read it from the top: it happened in `parsePort`, which was called from `main`.

## Catch it

```java
for (String text : List.of("443", "https")) {
    try {
        int port = Integer.parseInt(text);
        IO.println("port " + port);
    } catch (NumberFormatException e) {
        IO.println("not a number: " + text);
    }
}
```

```text
port 443
not a number: https
```

When a line in `try` throws, the rest of the `try` is skipped, and `catch` runs if the type fits. Afterwards the program goes on below.

`finally` runs in every case, with or without an exception. It's for cleaning up. For files there's something better, which you'll use in JV9.

## Two kinds

| Kind | Examples | The compiler |
|---|---|---|
| **Checked**: the world didn't play along | `IOException`: a file is missing, the network is down | makes you catch it or declare it with `throws` |
| **Unchecked** (`RuntimeException`): usually a mistake in a program | `NullPointerException`, `IllegalArgumentException` | says nothing |

A method that says `throws IOException` warns its callers: this can fail even when your program is perfect, so have a plan.

There's also `Error`, for trouble such as no memory left. Don't catch that. The program can't be trusted any more, and should end.

## Break it: two empty braces

A warehouse only ships an order that carries the right seal. Somebody was annoyed by an exception, and made it go away:

```java
final Map<String, String> SEALS = Map.of("order-1", "a7f3", "order-2", "09bc");

void requireSeal(String order, String seal) {
    if (!SEALS.get(order).equals(seal)) {
        throw new SecurityException("wrong seal");
    }
}

void ship(String order, String seal) {
    try {
        requireSeal(order, seal);
    } catch (Exception e) {
        // TODO
    }
    IO.println("shipped " + order);
}

void main() {
    ship("order-1", "a7f3");
    ship("order-2", "xxxx");
    ship("order-9", "xxxx");
}
```

```text
$ java Naive.java
shipped order-1
shipped order-2
shipped order-9
```

Three orders shipped, and only one seal was right. The check works. It finds the wrong seal and it throws. But `catch (Exception e) { }` throws the answer away, and the next line runs as if everything had been fine.

The third order shows something else. `order-9` isn't in the map, so `get` handed out `null`, and the check itself crashed. That exception vanished in the same hole. A check that couldn't be **done** counts as passed. You know this from JV3: it fails open.

## Secure habit 9: never swallow an exception

> [!TIP]
> Catch an exception only where you can do something sensible about it. Catch the narrowest type that fits. If all you can do is hide it, let it go on.

There are only four sensible things to do:

1. **Answer** it: ask again, use a default that is safe, or say no.
2. **Translate** it: throw a better one, and pass the old one along as the cause.
3. **Log** it at the outermost edge, once, and go on with the next job.
4. **Leave** it: don't catch it at all.

Repairing the warehouse is easy: delete the `try`. The wrong seal then stops `ship` before the last line. Safety that comes from *less* code is the best kind.

## Two audiences

An exception has information for two very different readers.

| | The person at the screen | You, in the log |
|---|---|---|
| Wants | what to do now | what exactly happened |
| Gets | one sentence, and a number to quote | type, message, stack trace, the same number |
| Must not see | names of servers, files, classes, SQL | passwords, whole card numbers |

"card service at 10.0.0.7 refused user 'paydesk'" is worth a lot to an attacker: an address, a service and a user name, for one odd amount. So the screen gets an ID, and the log gets the rest.

## Build paydesk

First an exception of your own, in `PaymentException.java`:

```java
/** A payment that can't be done, for a reason the customer may know. */
public class PaymentException extends Exception {
    public PaymentException(String message) {
        super(message);
    }

    public PaymentException(String message, Throwable cause) {
        super(message, cause);
    }
}
```

`extends Exception` makes it a checked one: every caller has to think about it. Its message is **written for customers**. That's a promise you make to yourself, and it's what makes the rest simple.

Then `Paydesk.java`:

```java
final Map<String, Long> BALANCES = new HashMap<>(Map.of("ada", 5_000L, "bob", 100L));
static final int MAX_LINE = 60;

/** One order: "pay NAME CENTS". */
record Order(String name, long cents) {
    static Order parse(String line) throws PaymentException {
        if (line.length() > MAX_LINE) {
            throw new PaymentException("That line is too long.");
        }
        String[] parts = line.strip().split(" +");
        if (parts.length != 3 || !parts[0].equals("pay")) {
            throw new PaymentException("Please write: pay NAME CENTS");
        }
        try {
            return new Order(parts[1], Long.parseLong(parts[2]));
        } catch (NumberFormatException e) {
            throw new PaymentException("The amount must be a whole number of cents.", e);
        }
    }
}

long pay(Order order) throws PaymentException {
    if (order.cents() < 1 || order.cents() > 100_000) {
        throw new PaymentException("The amount must be 1 to 100000 cents.");
    }
    Long balance = BALANCES.get(order.name());
    if (balance == null || balance < order.cents()) {
        throw new PaymentException("This payment isn't possible.");
    }
    if (order.cents() == 666) {
        throw new IllegalStateException("card service at 10.0.0.7 refused user 'paydesk'");
    }
    BALANCES.put(order.name(), balance - order.cents());
    return balance - order.cents();
}

String answer(String line) {
    try {
        return "Paid. Left: " + pay(Order.parse(line));
    } catch (PaymentException e) {
        return e.getMessage();
    } catch (RuntimeException e) {
        String id = "E-" + UUID.randomUUID().toString().substring(0, 8);
        System.err.println("[log] " + id + " " + e);
        return "Something went wrong on our side. Nothing was paid. Please quote " + id + ".";
    }
}

void main() {
    String line;
    while ((line = IO.readln("> ")) != null && !line.equals("quit")) {
        IO.println(answer(line));
    }
}
```

- **`parse`** translates. A customer has no use for `NumberFormatException: For input string: "lots"`. The old exception goes along as the **cause**, so nothing is lost for you.
- **`pay`** changes the balance on its last lines. Whatever fails, fails before that, so nobody pays half.
- **"This payment isn't possible."** is the answer for an unknown name *and* for too little money. If the two differed, a stranger could find out who has an account, name by name.
- **`answer`** is the outer edge, and the only place that catches everything. An expected problem shows its message. An unexpected one gets an ID. One bad line never ends the program for the next customer.
- **`System.err`** is a second way out of a program, meant for messages. `2>log.txt` sends it to a file. JV11 has real logging.
- The order of the `catch` blocks counts: the first one that fits wins.

> [!PITFALL]
> Don't write `catch (Exception e)` in the middle of a program "to be safe". It also catches your own mistakes, such as a `NullPointerException`, and then you'll look for them for days.

## Practice

**1.** Write `parsePercent(String text)` that returns 0 to 100, or throws an `IllegalArgumentException` with a good message for `"abc"` and for `"101"`. Keep the cause.

:::solution
```java
int parsePercent(String text) {
    int value;
    try {
        value = Integer.parseInt(text);
    } catch (NumberFormatException e) {
        throw new IllegalArgumentException("a percentage is a whole number", e);
    }
    if (value < 0 || value > 100) {
        throw new IllegalArgumentException("a percentage is 0 to 100");
    }
    return value;
}

void main() {
    IO.println(parsePercent("40"));
    for (String bad : List.of("abc", "101")) {
        try {
            parsePercent(bad);
        } catch (IllegalArgumentException e) {
            IO.println(e.getMessage() + " (cause: " + e.getCause() + ")");
        }
    }
}
```

```text
40
a percentage is a whole number (cause: java.lang.NumberFormatException: For input string: "abc")
a percentage is 0 to 100 (cause: null)
```
:::

**2.** What's wrong here, besides the empty braces?

```java
boolean isAdmin(String user) {
    boolean admin = true;
    try {
        admin = directory.lookup(user).isAdmin();
    } catch (Exception e) {
    }
    return admin;
}
```

:::answer
The default is `true`. When the directory is down, everybody is an administrator, so an attacker only has to disturb the directory. Start with `false`, or better, don't catch at all: the caller should know that the question couldn't be answered.
:::

**3.** In `paydesk`, move the line `BALANCES.put(...)` up, above the 666 check. Pay 666 and then 1. What do you see?

:::answer
The customer reads "Nothing was paid", but the money is gone. The message is a promise, and the order of the lines has to keep it. Do everything that can fail first, and change things last.
:::

## Quick reference

| Task | How |
|---|---|
| Stop with a reason | `throw new IllegalArgumentException("why")` |
| Deal with it | `try { ... } catch (NumberFormatException e) { ... }` |
| Two types, one answer | `catch (IOException \| TimeoutException e)` |
| Warn the caller | `void load() throws IOException` |
| Translate | `throw new PaymentException("for people", e)` |
| The old one | `e.getCause()` |
| Always clean up | `finally { ... }` |

## Self-check

**Q1.** What happens to the rest of a `try` block after a line in it throws?

:::answer
It's skipped. The matching `catch` runs, and the program goes on after the whole `try` statement.
:::

**Q2.** Why does `paydesk` give the same answer for an unknown name and for too little money?

:::answer
Different answers would tell a stranger which names have an account. The honest customer can still find out more after signing in.
:::

**Q3.** When is it right not to catch an exception?

:::answer
Whenever you can't do anything sensible about it at that place. It then goes on to somebody who can, or it stops the program, which is better than going on with something wrong.
:::

## Checkpoint

Your programs fail loudly in the log, politely on the screen, and never open. Next: [files, paths and secrets](/tracks/java-foundations/jv09-files-and-secrets), where a file name climbs out of its folder.
