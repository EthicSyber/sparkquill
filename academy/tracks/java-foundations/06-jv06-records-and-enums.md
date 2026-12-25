---
title: "JV6: Let the compiler find the gap"
group: "Part 1: First programs"
summary: Enums, records, sealed types and null, and a badge reader where the compiler reports the case you forgot.
decks: [java]
---
## What you'll build

`badgegate`, the program behind the card readers in an office building:

```text
$ java Badgegate.java
open   ada -> OFFICE
closed STAFF may not enter SERVER_ROOM
open   grace -> SERVER_ROOM
closed badge has expired
closed no badge
```

## What you'll learn

- `enum`: a fixed list of values
- `record`: a small class for data, in one line
- `sealed` types, and a `switch` that covers every case
- `null`, and how to keep it out
- **Secure habit 7:** let the compiler check that nothing is missing

## enum: one of these, and nothing else

In JV3 a role was text, so `"Guest"`, `"gest"` and `""` were all possible. An **enum** lists the only values there are:

```java
enum Role { STAFF, GUARD, VISITOR }

void main() {
    Role role = Role.GUARD;
    IO.println(role);
    IO.println(role == Role.GUARD);
    IO.println(Role.valueOf("STAFF"));
}
```

```text
GUARD
true
STAFF
```

A mistyped `Role.GAURD` doesn't compile. There is exactly one object for each value, so `==` is right here.

`valueOf` turns text into the enum and refuses everything that isn't in the list:

```java
enum Role { STAFF, GUARD, VISITOR }

void main() {
    IO.println(Role.valueOf("admin"));
}
```

```text
Exception in thread "main" java.lang.IllegalArgumentException: No enum constant Main.Role.admin
	at java.base/java.lang.Enum.valueOf(Enum.java:293)
	at Main$Role.valueOf(Main.java:1)
	at Main.main(Main.java:4)
```

So text from outside becomes a `Role` in one place, at the border. After that, no other part of the program has to wonder whether it's valid.

## record: data in one line

```java
record Point(int x, int y) {}

void main() {
    Point a = new Point(3, 4);
    Point b = new Point(3, 4);
    IO.println(a);
    IO.println(a.x());
    IO.println(a.equals(b));
}
```

```text
Point[x=3, y=4]
3
true
```

A **record** gets everything a data class needs: a constructor, a method to read each value, `equals`, and `toString`. Its fields are `private final`, so a record never changes. What you've checked stays checked.

A record can check its values too, in a constructor without a parameter list:

```java
record Percent(int value) {
    Percent {
        if (value < 0 || value > 100) {
            throw new IllegalArgumentException("a percentage is 0 to 100, not " + value);
        }
    }
}

void main() {
    IO.println(new Percent(40));
    IO.println(new Percent(140));
}
```

```text
Percent[value=40]
Exception in thread "main" java.lang.IllegalArgumentException: a percentage is 0 to 100, not 140
	at Main$Percent.<init>(Main.java:4)
	at Main.main(Main.java:11)
```

A method that takes a `Percent` doesn't need to check anything. There is no `Percent` of 140 anywhere in the program.

> [!PITFALL]
> A record's `toString` shows **every** value. For a record with a password or a token in it, write your own `toString` that leaves it out. And a record that holds an array has the same hole as in JV5: copy it in the constructor, and when you hand it out.

## null, the value that isn't there

A variable for an object can hold `null`: no object. Any method call on it stops the program. Three rules keep that rare:

1. **Refuse it at the door.** `Objects.requireNonNull(role, "role")` in a constructor stops at once and names the culprit, instead of three files later.
2. **Return something better.** For "maybe there's a result", return an `Optional`:

```java
Optional<String> findPhone(String name) {
    if (name.equals("ada")) {
        return Optional.of("555-0100");
    }
    return Optional.empty();
}

void main() {
    IO.println(findPhone("ada").orElse("unknown"));
    IO.println(findPhone("bob").orElse("unknown"));
}
```

```text
555-0100
unknown
```

The type tells every caller that there may be nothing, and `orElse` says what to use then.

3. **When `null` can come in, make it a "no".** In `badgegate`, no badge means no entry.

## Break it: the new role

Last year, the building had staff, guards and visitors. Somebody wrote "everyone except visitors". Today, contractors join the list, and nobody remembers this method:

```java
enum Role { STAFF, GUARD, VISITOR, CONTRACTOR }

boolean mayEnterServerRoom(Role role) {
    return switch (role) {
        case VISITOR -> false;
        default -> true;
    };
}

void main() {
    for (Role role : Role.values()) {
        IO.println(role + ": " + mayEnterServerRoom(role));
    }
}
```

```text
$ java Naive.java
STAFF: true
GUARD: true
VISITOR: false
CONTRACTOR: true
```

The contractor walks into the server room. Nobody decided that. It fell out of a `default`.

You could write `default -> false`, as in JV3, and that is safe. But then a role that *should* get in is shut out, and you only find out when somebody stands at the door. With an enum there's something better. List **every** value, and write no `default`:

```java
// does not compile
enum Role { STAFF, GUARD, VISITOR, CONTRACTOR }

boolean mayEnterServerRoom(Role role) {
    return switch (role) {
        case GUARD -> true;
        case STAFF, VISITOR -> false;
    };
}

void main() {
    IO.println(mayEnterServerRoom(Role.CONTRACTOR));
}
```

```text
Main.java:5: error: the switch expression does not cover all possible input values
    return switch (role) {
           ^
1 error
```

The program doesn't build until a person has decided what a contractor may do. A forgotten case has become a compiler error.

## Secure habit 7: let the compiler check for gaps

> [!TIP]
> In a `switch` over your own enum or sealed type, name every case and leave out `default`. For text and numbers from outside, where you can't list everything, use `default` and make it the safe answer.

## sealed: a fixed list of types

An enum lists values. Sometimes the cases carry different data: a granted entry has a person and a zone, a refused one has a reason. A **sealed interface** lists which types there are:

```java
sealed interface Decision permits Granted, Denied {}

record Granted(String holder, Zone zone) implements Decision {}

record Denied(String reason) implements Decision {}
```

"Interface" means a kind of thing here: every `Granted` and every `Denied` **is a** `Decision`, and there are no others. JV7 and later modules use interfaces for much more.

A `switch` can then ask for the type and unpack the record at once, as in `case Denied(String reason) -> ...`. The compiler checks that both types are covered.

Compare this with a method that returns `true` or `false`. A `boolean` can't say why, and it's easy to mix up: does `true` mean "open" or "locked"? `Denied("badge has expired")` can't be misread.

## Build badgegate

```java
enum Role { STAFF, GUARD, VISITOR }

enum Zone { LOBBY, OFFICE, SERVER_ROOM }

record Badge(String holder, Role role, LocalDate lastDay) {
    Badge {
        Objects.requireNonNull(role, "role");
        Objects.requireNonNull(lastDay, "lastDay");
        if (holder == null || !holder.matches("[a-z][a-z0-9_-]{2,19}")) {
            throw new IllegalArgumentException("not a valid holder name");
        }
    }
}

sealed interface Decision permits Granted, Denied {}

record Granted(String holder, Zone zone) implements Decision {}

record Denied(String reason) implements Decision {}

boolean allowed(Role role, Zone zone) {
    return switch (role) {
        case GUARD -> true;
        case STAFF -> zone != Zone.SERVER_ROOM;
        case VISITOR -> zone == Zone.LOBBY;
    };
}

Decision decide(Badge badge, Zone zone, LocalDate today) {
    if (badge == null) {
        return new Denied("no badge");
    }
    if (today.isAfter(badge.lastDay())) {
        return new Denied("badge has expired");
    }
    if (!allowed(badge.role(), zone)) {
        return new Denied(badge.role() + " may not enter " + zone);
    }
    return new Granted(badge.holder(), zone);
}

String describe(Decision decision) {
    return switch (decision) {
        case Granted(String holder, Zone zone) -> "open   " + holder + " -> " + zone;
        case Denied(String reason) -> "closed " + reason;
    };
}

void main() {
    LocalDate today = LocalDate.of(2027, 1, 15);
    Badge ada = new Badge("ada", Role.STAFF, LocalDate.of(2027, 12, 31));
    Badge grace = new Badge("grace", Role.GUARD, LocalDate.of(2027, 12, 31));
    Badge linus = new Badge("linus", Role.GUARD, LocalDate.of(2027, 1, 14));

    IO.println(describe(decide(ada, Zone.OFFICE, today)));
    IO.println(describe(decide(ada, Zone.SERVER_ROOM, today)));
    IO.println(describe(decide(grace, Zone.SERVER_ROOM, today)));
    IO.println(describe(decide(linus, Zone.LOBBY, today)));
    IO.println(describe(decide(null, Zone.LOBBY, today)));
}
```

Follow a badge through it:

1. **`Badge`** can only exist with a valid name, a role and a last day.
2. **`allowed`** is the whole policy in four lines, with no `default`. Someone who doesn't program can read and check it.
3. **`decide`** asks one question after another. Every "no" returns at once, with a reason. `Granted` is the last line, and you only get there when nothing spoke against it.
4. **`today` is a parameter.** The method doesn't look at the clock itself, so you can test any day you like, such as the day after a badge has run out.

The reason in `Denied` is for the log of the building. On the display at the door, a plain "No entry" is enough: "badge has expired" tells a thief that the badge is real.

## Practice

**1.** Is a badge valid on its last day? Find the answer in the code, then prove it with a check.

:::solution
Yes. `today.isAfter(lastDay)` is false when both are the same day.

```java
LocalDate day = LocalDate.of(2027, 1, 14);
Badge badge = new Badge("linus", Role.GUARD, day);
IO.println(decide(badge, Zone.LOBBY, day) instanceof Granted);
IO.println(decide(badge, Zone.LOBBY, day.plusDays(1)) instanceof Denied);
```

Both print `true`. `instanceof` asks whether an object has a certain type. "Until" is unclear in everyday language, so the edge needs a check of its own.
:::

**2.** Add a role `CONTRACTOR` who may enter the lobby and the office, but only from Monday to Friday. Let the compiler lead you.

:::hint
`today.getDayOfWeek()` gives a `DayOfWeek`, which is an enum. `allowed` needs one more parameter.
:::

:::solution
```java
enum Role { STAFF, GUARD, VISITOR, CONTRACTOR }

enum Zone { LOBBY, OFFICE, SERVER_ROOM }

boolean isWorkday(DayOfWeek day) {
    return switch (day) {
        case MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY -> true;
        case SATURDAY, SUNDAY -> false;
    };
}

boolean allowed(Role role, Zone zone, LocalDate today) {
    return switch (role) {
        case GUARD -> true;
        case STAFF -> zone != Zone.SERVER_ROOM;
        case VISITOR -> zone == Zone.LOBBY;
        case CONTRACTOR -> zone != Zone.SERVER_ROOM && isWorkday(today.getDayOfWeek());
    };
}

void main() {
    LocalDate friday = LocalDate.of(2027, 1, 15);
    IO.println(allowed(Role.CONTRACTOR, Zone.OFFICE, friday));
    IO.println(allowed(Role.CONTRACTOR, Zone.OFFICE, friday.plusDays(1)));
    IO.println(allowed(Role.CONTRACTOR, Zone.SERVER_ROOM, friday));
}
```

```text
true
false
false
```
:::

**3.** `case STAFF -> zone != Zone.SERVER_ROOM` has the same weakness as the naive program. Where is it, and how do you repair it?

:::answer
It names what is forbidden. If the building gets a `VAULT`, staff may enter it without anybody deciding so. Name what is allowed: `zone == Zone.LOBBY || zone == Zone.OFFICE`. The same goes for `CONTRACTOR`. A rule that lets **everyone** of a kind in, like the one for guards, should be a decision you made on purpose.
:::

## Quick reference

| Task | How |
|---|---|
| Fixed list of values | `enum Role { STAFF, GUARD }` |
| All of them | `Role.values()` |
| Text to enum | `Role.valueOf("STAFF")`, throws if unknown |
| Data that never changes | `record Point(int x, int y) {}` |
| Check in a record | `Point { if (...) throw ...; }` |
| Fixed list of types | `sealed interface A permits B, C {}` |
| Unpack in a switch | `case Denied(String reason) -> ...` |
| Refuse null | `Objects.requireNonNull(x, "x")` |
| Maybe a value | `Optional.of(x)`, `Optional.empty()`, `.orElse(y)` |

## Self-check

**Q1.** Why does `allowed` have no `default`?

:::answer
So that the compiler refuses to build the program when a new role is added and nobody has decided what it may do.
:::

**Q2.** When is `default` still the right choice?

:::answer
When you can't list every value, as with text or numbers from outside. Then `default` must be the safe answer.
:::

**Q3.** What does a record give you that helps with security?

:::answer
Its values are checked once, in the constructor, and can't change afterwards. So every record you hold is a valid one, as long as it doesn't hold something changeable, such as an array.
:::

## Checkpoint

Part 1 is done. You can write a complete program, and you have seven habits that stop every attack you tried in this part:

- [ ] 1. Know where your tools come from
- [ ] 2. Check the range before you calculate
- [ ] 3. Say what is allowed, not what is forbidden
- [ ] 4. When in doubt, the answer is no
- [ ] 5. Secrets need `SecureRandom`
- [ ] 6. Make wrong states impossible
- [ ] 7. Let the compiler check for gaps

Part 2 is about real tools. It starts with [collections](/tracks/java-foundations/jv07-collections), and a counter that a stranger can fill until it bursts.
