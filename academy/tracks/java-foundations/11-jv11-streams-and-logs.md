---
title: "JV11: Streams, patterns and logs"
group: "Part 2: Real tools"
summary: Lambdas and streams, reading a log of any size, writing logs that help, and one line of spaces that stops the analyzer.
decks: [java]
---
## What you'll build

`ashlog`, which reads a login log and shows which addresses are guessing passwords, and which of them got in:

```text
$ java -jar target/ashlog-1.0.0.jar auth.log
203.0.113.9    4 failures
198.51.100.4   2 failures  AND GOT IN
```

## What you'll learn

- Lambdas: small methods you can hand over
- Streams: filter, change, group and collect
- Patterns that take a line apart
- Write a log, and what must never be in it
- **Secure habit 12:** limit the work a stranger can cause

## Lambdas

You've met `port -> port == 22`. This is a **lambda**, a method without a name: on the left what comes in, on the right what comes out. It fits wherever Java expects an object with a single method, such as a rule for sorting or removing:

```java
List<String> names = new ArrayList<>(List.of("grace", "ada", "linus"));
names.sort((a, b) -> a.length() - b.length());
IO.println(names);
names.sort(Comparator.comparing(String::length));
IO.println(names);
```

```text
[ada, grace, linus]
[ada, grace, linus]
```

`String::length` is short for `s -> s.length()`. Both lines sort in the same way, and the second one says so more clearly.

## Streams

A **stream** sends values through a row of steps. Each line below reads like a sentence:

```java
List<String> users = List.of("ada", "root", "bob", "root", "administrator");
List<String> result = users.stream()
        .filter(name -> name.length() > 3)
        .distinct()
        .map(String::toUpperCase)
        .sorted()
        .toList();
IO.println(result);
```

```text
[ADMINISTRATOR, ROOT]
```

| Step | Does |
|---|---|
| `filter(x -> ...)` | keeps what fits |
| `map(x -> ...)` | turns each value into another |
| `sorted()`, `distinct()`, `limit(n)` | order, no repeats, the first n |
| `toList()`, `count()`, `sum()` | the end: collect, count, add up |
| `anyMatch(...)`, `allMatch(...)` | is it true for one, for all? |

Nothing happens until the last step asks for a result. And the list you started with stays as it was.

Grouping is the most useful ending of all:

```java
List<String> addresses = List.of("203.0.113.9", "192.0.2.20", "203.0.113.9");
Map<String, Long> counts = addresses.stream()
        .collect(Collectors.groupingBy(a -> a, TreeMap::new, Collectors.counting()));
IO.println(counts);
```

```text
{192.0.2.20=1, 203.0.113.9=2}
```

> [!PITFALL]
> `List.of().stream().allMatch(...)` is **true**, because nothing in the empty list breaks the rule. So `checks.stream().allMatch(c -> c.passed())` says yes when there were no checks at all. Ask for `!checks.isEmpty()` too.

> [!TIP]
> A stream isn't better than a `for` loop, only different. Use it when the steps read well. When you need three variables and a `break`, write a loop.

## Take a line apart

A round bracket in a pattern is a **group**, and you can ask for what was inside:

```java
Pattern line = Pattern.compile("([A-Z]+) ([a-z]+) from ([0-9.]+)");
Matcher m = line.matcher("FAILED root from 203.0.113.9");
if (m.matches()) {
    IO.println(m.group(1) + " | " + m.group(2) + " | " + m.group(3));
}
```

```text
FAILED | root | 203.0.113.9
```

Compile a pattern once and keep it. `s.matches(...)` compiles it again each time.

## Break it: a line of spaces

A line in the log looks like this: `2027-01-15 09:14:02 FAILED root from 203.0.113.9`. The quickest pattern for it is one many people write: anything, a space, anything, a space, and so on. `.*` stands for any number of any characters:

```java
void main() {
    Pattern line = Pattern.compile("(.*) (.*) (.*) (.*) from (.*)");
    IO.println(line.matcher("2027-01-15 09:14:02 FAILED root from 203.0.113.9").matches());

    for (int spaces = 50; spaces <= 300; spaces += 50) {
        String evil = " ".repeat(spaces);
        long began = System.nanoTime();
        line.matcher(evil).matches();
        IO.println(spaces + " spaces: " + (System.nanoTime() - began) / 1_000_000 + " ms");
    }
}
```

```text
$ java Slow.java
true
50 spaces: 50 ms
100 spaces: 123 ms
150 spaces: 226 ms
200 spaces: 678 ms
250 spaces: 1680 ms
300 spaces: 3566 ms
```

A real line takes no time. A line of 300 spaces keeps the processor busy for seconds, and one of 2,000 would keep it busy for hours.

`.*` matches spaces too. So with 300 spaces there are hundreds of millions of ways to share them out among the four groups, and Java patiently tries them all before it says no. Twice the length means about **sixteen** times the work. The person who writes the log line needs a second, for example by sending spaces as a user name. This attack is called **ReDoS**, denial of service by regular expression. In 2019, one such pattern took a large part of the web offline for half an hour.

And this is the program that's supposed to *find* attackers.

## Secure habit 12: limit the work a stranger can cause

> [!TIP]
> Ask of every loop, pattern and calculation: who decides how long this takes? If it's a stranger, set a limit.

For patterns this means:

1. **Limit the length** first. It's one line, and it stops the worst.
2. **Say exactly what you expect.** `[^ ]{1,40}` means "1 to 40 characters that aren't a space". Then a space can only be the separator, and there's only one way to share out the text.
3. **Avoid `.*` more than once** in a pattern, and repeats inside repeats such as `(a+)+`.

## Build ashlog

Make a Maven project `ashlog` with the `pom.xml` from JV10. Change `artifactId` to `ashlog` and `mainClass` to `ashlog.Main`. First, one line:

```java
package ashlog;

import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** One login attempt. */
public record LogLine(String time, boolean ok, String user, String address) {
    static final int MAX_LENGTH = 200;

    private static final Pattern LINE = Pattern.compile(
            "([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}) (OK|FAILED) ([^ ]{1,40}) from ([0-9a-f.:]{2,45})");

    /** Empty when the line isn't a login attempt. */
    public static Optional<LogLine> parse(String line) {
        if (line.length() > MAX_LENGTH) {
            return Optional.empty();
        }
        Matcher m = LINE.matcher(line);
        if (!m.matches()) {
            return Optional.empty();
        }
        return Optional.of(new LogLine(m.group(1), m.group(2).equals("OK"), m.group(3), m.group(4)));
    }
}
```

`parse` doesn't throw for a line it doesn't know. In a log this is normal, so an empty `Optional` is the honest answer.

Then the question you have for the log:

```java
package ashlog;

import static java.util.stream.Collectors.counting;
import static java.util.stream.Collectors.groupingBy;

import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

/** Finds addresses that failed often, and the ones that got in afterwards. */
public record Report(List<Suspect> suspects) {
    public record Suspect(String address, long failures, boolean gotIn) {}

    public static Report of(List<LogLine> lines, int atLeast) {
        Map<String, Long> failures = lines.stream()
                .filter(line -> !line.ok())
                .collect(groupingBy(LogLine::address, counting()));

        Set<String> gotIn = lines.stream()
                .filter(LogLine::ok)
                .map(LogLine::address)
                .collect(Collectors.toSet());

        List<Suspect> suspects = failures.entrySet().stream()
                .filter(e -> e.getValue() >= atLeast)
                .map(e -> new Suspect(e.getKey(), e.getValue(), gotIn.contains(e.getKey())))
                .sorted(Comparator.comparingLong(Suspect::failures).reversed().thenComparing(Suspect::address))
                .toList();
        return new Report(suspects);
    }
}
```

Three small streams, each with one job: count failures by address, collect who got in, and put both together. `Report` knows nothing about files. That's why it's easy to test.

Last, the outside world:

```java
package ashlog;

import java.io.IOException;
import java.lang.System.Logger;
import java.lang.System.Logger.Level;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Optional;
import java.util.stream.Stream;

public class Main {
    private static final Logger LOG = System.getLogger("ashlog");
    private static final int MAX_LINES = 1_000_000;

    public static void main(String[] args) {
        if (args.length != 1) {
            System.err.println("Usage: ashlog FILE");
            System.exit(2);
        }
        try {
            run(Path.of(args[0]));
        } catch (IOException e) {
            LOG.log(Level.ERROR, "can't read the file", e);
            System.exit(1);
        }
    }

    static void run(Path file) throws IOException {
        List<Optional<LogLine>> parsed;
        try (Stream<String> lines = Files.lines(file, StandardCharsets.ISO_8859_1)) {
            parsed = lines.limit(MAX_LINES).map(LogLine::parse).toList();
        }
        List<LogLine> good = parsed.stream().flatMap(Optional::stream).toList();

        for (Report.Suspect s : Report.of(good, 2).suspects()) {
            System.out.printf("%-14s %d failures%s%n", s.address(), s.failures(), s.gotIn() ? "  AND GOT IN" : "");
        }
        LOG.log(Level.INFO, "{0} lines read, {1} not understood", parsed.size(), parsed.size() - good.size());
        if (parsed.size() == MAX_LINES) {
            LOG.log(Level.WARNING, "stopped at the limit of {0} lines", MAX_LINES);
        }
    }
}
```

- **`Files.lines`** reads line by line as the stream asks for them. The file is open meanwhile, so the stream goes into the round brackets of a `try`.
- **`ISO_8859_1`** accepts every possible byte. With UTF-8, one broken byte in a log ends the program with an exception, and an attacker can put such a byte there.
- **`limit(MAX_LINES)`** is habit 8, and the message at the end tells you when it was reached. One hole is left: a single line without an end is read whole, before `parse` can look at its length. For your own system's log that's fine. JV16 shows how to read from a stranger.
- **Lines it doesn't understand are counted and reported.** If that number jumps one day, the format has changed, or somebody is playing with your log. A program that skips them in silence is blind and doesn't know it.

Put this into `auth.log`:

```text
2027-01-15 09:14:02 FAILED root from 203.0.113.9
2027-01-15 09:14:03 FAILED root from 203.0.113.9
2027-01-15 09:14:05 FAILED admin from 203.0.113.9
2027-01-15 09:15:40 OK ada from 192.0.2.17
2027-01-15 09:16:11 FAILED bob from 192.0.2.20
2027-01-15 09:16:19 OK bob from 192.0.2.20
2027-01-15 09:17:00 FAILED root from 203.0.113.9
service restarted
2027-01-15 09:18:27 FAILED backup from 198.51.100.4
2027-01-15 09:18:30 FAILED test from 198.51.100.4
2027-01-15 09:18:33 OK backup from 198.51.100.4
```

The address `198.51.100.4` is the one to call about: two failures, and then it got in.

> [!NOTE]
> "Got in" here means at any time in the file, also before the failures. For a real alarm you'd compare the times. That's the first practice.

## Your own log

A log is what you have left when something went wrong at night. Java has a simple logger built in, `System.Logger`. By default it writes to `System.err`, apart from the results:

```text
$ java -jar target/ashlog-1.0.0.jar auth.log > report.txt
Dec 25, 2026 7:23:26 PM ashlog.Main run
INFO: 11 lines read, 1 not understood
```

`{0}` and `{1}` are places for values. The **level** says how serious it is:

| Level | For |
|---|---|
| `ERROR` | somebody has to act |
| `WARNING` | strange, but the program goes on |
| `INFO` | the normal big steps |
| `DEBUG` | details for you, off by default |

**Do log** who did what and when, every refused login and every refused access, and every limit that was reached. **Never log** passwords, tokens, keys, whole card numbers, or more about people than you need. And whatever comes from a stranger goes through the allow list from JV2 before it goes into a log.

## Test it

```java
package ashlog;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTimeoutPreemptively;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.Duration;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class AshlogTest {
    private static LogLine line(boolean ok, String address) {
        return new LogLine("2027-01-15 09:14:02", ok, "root", address);
    }

    @Test
    void readsALine() {
        LogLine line = LogLine.parse("2027-01-15 09:14:02 FAILED root from 203.0.113.9").orElseThrow();
        assertEquals(new LogLine("2027-01-15 09:14:02", false, "root", "203.0.113.9"), line);
    }

    @ParameterizedTest
    @ValueSource(strings = {"", "service restarted", "2027-01-15 09:14:02 FAILED root from",
        "2027-01-15 09:14:02 FAILED a b from 203.0.113.9", "x 2027-01-15 09:14:02 OK root from 203.0.113.9"})
    void refusesWhatItDoesNotKnow(String text) {
        assertTrue(LogLine.parse(text).isEmpty());
    }

    @ParameterizedTest
    @ValueSource(strings = {" ", "a", "0", "2027-01-15 09:14:02 FAILED root from "})
    void isQuickWithEvilLines(String part) {
        String evil = part.repeat(100_000);
        assertTimeoutPreemptively(Duration.ofSeconds(1), () -> LogLine.parse(evil));
        assertTimeoutPreemptively(Duration.ofSeconds(1), () -> LogLine.parse(evil.substring(0, LogLine.MAX_LENGTH)));
    }

    @Test
    void findsWhoFailedAndThenGotIn() {
        Report report = Report.of(List.of(line(false, "203.0.113.9"), line(false, "203.0.113.9"),
                line(false, "198.51.100.4"), line(false, "198.51.100.4"), line(false, "198.51.100.4"),
                line(true, "198.51.100.4"), line(false, "192.0.2.20")), 2);
        assertEquals(List.of(new Report.Suspect("198.51.100.4", 3, true), new Report.Suspect("203.0.113.9", 2, false)),
                report.suspects());
    }

    @Test
    void nothingInNothingOut() {
        assertTrue(Report.of(List.of(), 1).suspects().isEmpty());
    }
}
```

`assertTimeoutPreemptively` stops the test when it takes longer than a second. Put the slow pattern from above into `LogLine`, remove the length check, and watch it fail.

```text
$ mvn test
[INFO] Tests run: 12, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** Report an address only as "got in" when the success came **after** a failure.

:::hint
The lines are in order. The times are text of the form `2027-01-15 09:14:02`, and in this form `compareTo` puts them in the right order.
:::

:::solution
Find the first failure of each address, and compare:

```java
Map<String, String> firstFailure = lines.stream()
        .filter(line -> !line.ok())
        .collect(Collectors.toMap(LogLine::address, LogLine::time, (a, b) -> a.compareTo(b) <= 0 ? a : b));

Set<String> gotIn = lines.stream()
        .filter(LogLine::ok)
        .filter(line -> firstFailure.containsKey(line.address()))
        .filter(line -> line.time().compareTo(firstFailure.get(line.address())) > 0)
        .map(LogLine::address)
        .collect(Collectors.toSet());
```

The third value of `toMap` says what to do when an address comes up twice: keep the earlier time. Without it, `toMap` throws.
:::

**2.** Find the addresses that tried **many different names**. Guessing one password for many users is called password spraying, and it stays below any limit per user.

:::solution
```java
Map<String, Long> namesPerAddress = lines.stream()
        .filter(line -> !line.ok())
        .collect(groupingBy(LogLine::address,
                Collectors.mapping(LogLine::user, Collectors.collectingAndThen(Collectors.toSet(), s -> (long) s.size()))));
```

If this is hard to read, a loop with a `Map<String, Set<String>>` is just as good.
:::

**3.** Which of these patterns can a stranger slow down? `[a-z]+@[a-z]+`, `(.*),(.*),(.*)`, `[^,]*,[^,]*,[^,]*`

:::answer
The second. `.*` matches commas too, so a line with many commas can be shared out in many ways. In the third, a comma can only be a separator. In the first, `@` can't be part of the letters, so there's only one way.
:::

## Quick reference

| Task | How |
|---|---|
| Keep some, change each | `.filter(x -> ...)`, `.map(X::name)` |
| Into a list | `.toList()` |
| Count by group | `.collect(groupingBy(X::key, counting()))` |
| A file line by line | `try (var lines = Files.lines(path)) { }` |
| Parts of a text | `Pattern.compile("(...)")`, `m.group(1)` |
| Anything but a space | `[^ ]{1,40}` |
| Write a log | `System.getLogger("name").log(Level.INFO, "...")` |

## Self-check

**Q1.** What does `filter` do to the list you started with?

:::answer
Nothing. A stream reads from the list and builds something new.
:::

**Q2.** Why does `ashlog` report how many lines it didn't understand?

:::answer
So that somebody notices when it's blind: after a change of the format, or when an attacker writes lines the program skips.
:::

**Q3.** Why is `(.*) (.*) (.*) (.*) from (.*)` slow for a line of spaces, but fine for real lines?

:::answer
A real line fits almost at once. A line of spaces never fits, and there are hundreds of millions of ways to share the spaces among the groups. All of them are tried before the answer is no.
:::

## Checkpoint

You can question a log of any size, and nobody can stop you with a line of spaces. Next: [dates and times](/tracks/java-foundations/jv12-dates-and-times), and a link that stays open an hour too long, once a year.
