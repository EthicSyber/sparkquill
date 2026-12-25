---
title: "JV12: Dates and times"
group: "Part 2: Real tools"
summary: Days, moments and time zones, dates from strangers, code you can test at any hour, and a link that lives an hour too long.
decks: [java]
---
## What you'll build

`passlink`, which makes links to a file that work once, and only for 15 minutes:

```text
$ java -jar target/passlink-1.0.0.jar
Link:  https://files.example/5336cef9f2e568337dff563a85bbdc55
Until: 25 December 2026, 20:38 Europe/Oslo
First visit:  report.pdf
Second visit: This link doesn't work.
```

## What you'll learn

- The difference between a day, a time on the wall and a moment
- Calculate with dates, and show them to people
- Read a date without accepting 30 February
- Test code that depends on the clock
- **Secure habit 13:** a deadline is an `Instant`

## Three questions, three types

| Question | Type | Example |
|---|---|---|
| Which day? | `LocalDate` | a birthday, an invoice date |
| Which moment, everywhere in the world? | `Instant` | when somebody logged in |
| What does the clock on the wall say there? | `ZonedDateTime` | a meeting in Oslo |

There's also `LocalDateTime`, a date and a time **without** a place. It looks like what you want for everything, and it's behind most mistakes with time. "15 January, 9:00" is a different moment in Oslo and in Los Angeles.

```java
Instant moment = Instant.parse("2027-01-15T17:00:00Z");
IO.println(moment.atZone(ZoneId.of("Europe/Oslo")));
IO.println(moment.atZone(ZoneId.of("America/Los_Angeles")));
```

```text
2027-01-15T18:00+01:00[Europe/Oslo]
2027-01-15T09:00-08:00[America/Los_Angeles]
```

One moment, two clocks. The `Z` stands for UTC, the time all others are measured from.

The rule: **store and compare instants. Turn them into a local time only when you show them to a person.**

## Calculate

```java
LocalDate day = LocalDate.of(2027, 1, 31);
IO.println(day.plusMonths(1));
IO.println(day.plusDays(30));
IO.println(ChronoUnit.DAYS.between(day, LocalDate.of(2027, 12, 24)));
IO.println(Duration.ofMinutes(135).toHours());
```

```text
2027-02-28
2027-03-02
327
2
```

A `Duration` is an exact stretch of time, such as 15 minutes. A month isn't one, because months have different lengths. Like strings, all these values never change: `plusDays` hands you a new one.

## Dates from strangers

People write dates in their own way, so you tell Java the pattern. Look at what the usual way does with a day that doesn't exist:

```java
DateTimeFormatter usual = DateTimeFormatter.ofPattern("dd.MM.uuuu");
IO.println(LocalDate.parse("30.02.2027", usual));
```

```text
2027-02-28
```

It bends the date to fit, without a word. For a birthday that's odd. For a contract it's a problem. Ask for strictness:

```java
DateTimeFormatter strict = DateTimeFormatter.ofPattern("dd.MM.uuuu").withResolverStyle(ResolverStyle.STRICT);
IO.println(LocalDate.parse("28.02.2027", strict));
try {
    LocalDate.parse("30.02.2027", strict);
} catch (DateTimeParseException e) {
    IO.println(e.getMessage());
}
```

```text
2027-02-28
Text '30.02.2027' could not be parsed: Invalid date 'FEBRUARY 30'
```

Use `uuuu` for the year. `yyyy` means "year of the era", and in strict mode it doesn't work without the era. Then check the range as always (habit 2): a birthday in the year 9999 is a real date, and still nonsense.

## Break it: the link that lives too long

A program makes links that are valid for 15 minutes. It looks at the clock on the wall, adds 15 minutes, and compares later:

```java
void main() {
    ZoneId zone = ZoneId.of("America/Los_Angeles");
    Instant created = Instant.parse("2027-11-07T08:50:00Z");

    // what the program stores: the time on the wall, plus 15 minutes
    LocalDateTime wall = LocalDateTime.ofInstant(created, zone);
    LocalDateTime expires = wall.plusMinutes(15);
    IO.println("Created " + wall.toLocalTime() + ", valid until " + expires.toLocalTime());

    for (int minutes = 0; minutes <= 75; minutes += 15) {
        LocalDateTime now = LocalDateTime.ofInstant(created.plusSeconds(minutes * 60), zone);
        IO.println("after %2d minutes, the clock says %s: %s".formatted(
                minutes, now.toLocalTime(), now.isBefore(expires) ? "open" : "expired"));
    }
}
```

```text
$ java Naive.java
Created 01:50, valid until 02:05
after  0 minutes, the clock says 01:50: open
after 15 minutes, the clock says 01:05: open
after 30 minutes, the clock says 01:20: open
after 45 minutes, the clock says 01:35: open
after 60 minutes, the clock says 01:50: open
after 75 minutes, the clock says 02:05: expired
```

On the night when summer time ends, the clocks in Los Angeles go from 2:00 back to 1:00. After 15 real minutes the clock says 1:05, which is before 2:05, so the link is still open. It stays open for 75 minutes instead of 15. On the night when summer time begins it's the other way round, and some links are dead almost at once.

It gets worse without waiting for November. If one server runs on the time of Los Angeles and another on UTC, they disagree by hours about every deadline. And if the program runs on the user's own computer, the user can simply set the clock back.

## Secure habit 13: a deadline is an Instant

> [!TIP]
> Store when something ends as an `Instant`, from the clock of **your** server. Compare instants with instants. And "it's exactly the deadline" means it's over.

## Build passlink

A new Maven project, `passlink`, with the same `pom.xml` as before and `passlink.Main` as the `mainClass`:

```java
package passlink;

import java.security.SecureRandom;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;
import java.util.Optional;

/** Hands out links that work once, and only for a while. */
public class LinkDesk {
    static final Duration LONGEST = Duration.ofDays(7);
    static final int MAX_LINKS = 10_000;

    private record Link(String file, Instant expires) {}

    private final Clock clock;
    private final SecureRandom random = new SecureRandom();
    private final Map<String, Link> links = new HashMap<>();

    public LinkDesk(Clock clock) {
        this.clock = clock;
    }

    /** Makes a link to a file and returns its token. */
    public String create(String file, Duration validFor) {
        if (!validFor.isPositive() || validFor.compareTo(LONGEST) > 0) {
            throw new IllegalArgumentException("a link lasts up to " + LONGEST.toDays() + " days");
        }
        Instant now = clock.instant();
        links.values().removeIf(link -> !now.isBefore(link.expires()));
        if (links.size() >= MAX_LINKS) {
            throw new IllegalStateException("too many open links");
        }
        byte[] bytes = new byte[16];
        random.nextBytes(bytes);
        String token = HexFormat.of().formatHex(bytes);
        links.put(token, new Link(file, now.plus(validFor)));
        return token;
    }

    /** Uses up the link. Empty if it's unknown, used or expired; the answer doesn't say which. */
    public Optional<String> open(String token) {
        Link link = links.remove(token);
        if (link == null || !clock.instant().isBefore(link.expires())) {
            return Optional.empty();
        }
        return Optional.of(link.file());
    }
}
```

Nearly every habit so far has a place in it:

- **The clock comes in from outside.** `LinkDesk` never calls `Instant.now()`. It asks the `Clock` it was given, and a test can give it one that stands still.
- **`!now.isBefore(expires)`** means "now is the deadline, or later". Written this way, the last moment counts as over.
- **16 random bytes** from `SecureRandom` are 128 bits. Nobody guesses that. `HexFormat` writes them as 32 characters, which are safe in an address.
- **`links.remove(token)`** hands out the link **and** takes it away in one step. So there's no moment between looking and deleting in which it could be used a second time. (With several visitors at the same instant, the map itself needs protection. That's JV15.)
- **One empty answer for unknown, used and expired.** The person at the door doesn't need to know which.
- **Limits**: 7 days at most, and 10,000 links at most. Old ones are cleared out before a new one is made.

```java
package passlink;

import java.time.Clock;
import java.time.Duration;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Locale;

public class Main {
    public static void main(String[] args) {
        Clock clock = Clock.systemUTC();
        LinkDesk desk = new LinkDesk(clock);
        Duration time = Duration.ofMinutes(15);
        String token = desk.create("report.pdf", time);

        DateTimeFormatter format = DateTimeFormatter.ofPattern("d MMMM uuuu, HH:mm VV", Locale.ENGLISH);
        ZonedDateTime until = clock.instant().plus(time).atZone(ZoneId.of("Europe/Oslo"));
        System.out.println("Link:  https://files.example/" + token);
        System.out.println("Until: " + until.format(format));
        System.out.println("First visit:  " + desk.open(token).orElse("This link doesn't work."));
        System.out.println("Second visit: " + desk.open(token).orElse("This link doesn't work."));
    }
}
```

Here, at the very end, the moment becomes a local time for a person. The pattern shows the zone (`VV`), so nobody has to guess whose 9 o'clock it is.

## Test it, at any hour

```java
package passlink;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.util.HashSet;
import java.util.Optional;
import java.util.Set;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class LinkDeskTest {
    /** A clock that stands still until the test moves it. */
    static class TestClock extends Clock {
        Instant now = Instant.parse("2027-11-07T08:50:00Z");

        @Override
        public Instant instant() {
            return now;
        }

        @Override
        public ZoneId getZone() {
            return ZoneOffset.UTC;
        }

        @Override
        public Clock withZone(ZoneId zone) {
            throw new UnsupportedOperationException();
        }
    }

    final TestClock clock = new TestClock();
    final LinkDesk desk = new LinkDesk(clock);
    final Duration quarter = Duration.ofMinutes(15);

    @Test
    void worksOnceAndNeverAgain() {
        String token = desk.create("a.pdf", quarter);
        assertEquals(Optional.of("a.pdf"), desk.open(token));
        assertEquals(Optional.empty(), desk.open(token));
    }

    @Test
    void worksUntilTheLastMillisecond() {
        String token = desk.create("a.pdf", quarter);
        clock.now = clock.now.plus(quarter).minusMillis(1);
        assertEquals(Optional.of("a.pdf"), desk.open(token));
    }

    @Test
    void isClosedOnTheDot() {
        String token = desk.create("a.pdf", quarter);
        clock.now = clock.now.plus(quarter);
        assertEquals(Optional.empty(), desk.open(token));
    }

    @ParameterizedTest
    @ValueSource(strings = {"PT0S", "PT-1M", "P7DT1S", "P36500D"})
    void refusesSillyDurations(String duration) {
        assertThrows(IllegalArgumentException.class, () -> desk.create("a.pdf", Duration.parse(duration)));
    }

    @Test
    void aFloodOfLinksEndsAtTheLimitAndOldOnesMakeRoom() {
        Set<String> tokens = new HashSet<>();
        for (int i = 0; i < LinkDesk.MAX_LINKS; i++) {
            tokens.add(desk.create("a.pdf", quarter));
        }
        assertEquals(LinkDesk.MAX_LINKS, tokens.size());
        assertThrows(IllegalStateException.class, () -> desk.create("a.pdf", quarter));
        clock.now = clock.now.plus(quarter);
        assertEquals(32, desk.create("a.pdf", quarter).length());
    }
}
```

`TestClock` stands still until the test moves it. So you can check the last millisecond, and the moment after, without waiting for a quarter of an hour. The test starts on the night of the clock change, on purpose.

```text
$ mvn test
[INFO] Tests run: 8, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** Write `isAdult(LocalDate birthday, LocalDate today)`: is somebody 18 or older? What about a person born on 29 February?

:::hint
`Period.between(a, b).getYears()` counts whole years.
:::

:::solution
```java
boolean isAdult(LocalDate birthday, LocalDate today) {
    if (birthday.isAfter(today)) {
        throw new IllegalArgumentException("born in the future");
    }
    return Period.between(birthday, today).getYears() >= 18;
}

void main() {
    LocalDate leap = LocalDate.of(2008, 2, 29);
    IO.println(isAdult(leap, LocalDate.of(2026, 2, 28)));
    IO.println(isAdult(leap, LocalDate.of(2026, 3, 1)));
}
```

```text
false
true
```

Counting 18 × 365 days would be wrong by several days. For those born on 29 February, Java waits until 1 March. Countries differ about this, so if it matters, ask somebody who knows the law. `today` is a parameter, so that you can test it.
:::

**2.** An online shop closes "on 31 January". It has customers in Oslo and in Los Angeles. At which `Instant` does it close?

:::answer
Nobody can say, because the sentence has no place in it. Decide on one, and write it down: "31 January, 24:00, Oslo". In Java this is `LocalDate.of(2027, 2, 1).atStartOfDay(ZoneId.of("Europe/Oslo")).toInstant()`. Taking the start of the next day avoids the question whether 23:59:59 is the last moment.
:::

**3.** A program measures how long something takes with `Instant.now()` before and after. Sometimes the result is negative. Why?

:::answer
The computer's clock is corrected from time to time, and it can jump back. For measuring, use `System.nanoTime()`, as in JV4. It only ever runs forward. Its numbers mean nothing by themselves, only the difference does.
:::

## Quick reference

| Task | How |
|---|---|
| Today, now | `LocalDate.now(clock)`, `clock.instant()` |
| Later | `instant.plus(Duration.ofMinutes(15))` |
| Before the deadline? | `now.isBefore(expires)` |
| Days between | `ChronoUnit.DAYS.between(a, b)` |
| Show it to people | `instant.atZone(zone).format(formatter)` |
| Read it strictly | `ofPattern("dd.MM.uuuu").withResolverStyle(ResolverStyle.STRICT)` |
| Real clock, still clock | `Clock.systemUTC()`, `Clock.fixed(instant, zone)` |
| Measure | `System.nanoTime()` |

## Self-check

**Q1.** Why is `LocalDateTime` wrong for the end of a session?

:::answer
It has no time zone, so it isn't a moment. Two servers can disagree about it, and when the clocks change, it's an hour wrong.
:::

**Q2.** Why does `LinkDesk` get a `Clock` instead of calling `Instant.now()`?

:::answer
So that tests can set the time, and check the last moment before the deadline and the first one after it.
:::

**Q3.** A link was used, and somebody tries it again. Why doesn't the answer say "already used"?

:::answer
It would confirm that the token was real. The owner can ask you, and your log knows. A stranger gets the same answer as for a made-up token.
:::

## Checkpoint

Part 2 is done. You can build tools that other people use, and six more habits are yours:

- [ ] 8. Put a limit on everything that grows
- [ ] 9. Never swallow an exception
- [ ] 10. A name from outside is never a path
- [ ] 11. Test what must never happen
- [ ] 12. Limit the work a stranger can cause
- [ ] 13. A deadline is an `Instant`

Part 3 takes your programs to the internet: databases, web servers, many visitors at once, and encryption. Next: [databases](/tracks/java-foundations/jv13-databases), and a login that one quotation mark opens.
