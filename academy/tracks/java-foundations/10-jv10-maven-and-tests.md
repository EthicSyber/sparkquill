---
title: "JV10: Projects and tests that bite"
group: "Part 2: Real tools"
summary: Build a project with Maven, test it with JUnit, use libraries without inheriting their problems, and see why green tests can mean nothing.
decks: [java]
---
## What you'll build

A shop's coupon rule as a real project: packages, a build, tests that try to break it, and a jar you can hand to somebody.

```text
$ java -jar target/shop-1.0.0.jar 10000 SPARK10
9000
```

## What you'll learn

- How a Java project is laid out, and what a package is
- Build, test and pack with Maven
- Write tests with JUnit, one by one and in tables
- Judge a library before you use it
- **Secure habit 11:** test what must never happen

## Why a build tool

`java Main.java` is fine for small programs. A project has more to do: many files, libraries by other people, tests, and a file to ship. **Maven** does all of it from one description, and gives the same result on every computer.

Install it with `brew install maven`, `winget install Apache.Maven` or `sudo apt install maven`. If winget doesn't know it, download it from [maven.apache.org](https://maven.apache.org). Check it with `mvn -version`, which must show Java 25 or higher. Maven 3 prints a few lines about `sun.misc.Unsafe` on new Java versions. They're about Maven itself, not about your project.

## The layout

```text
shop/
  pom.xml
  src/main/java/shop/Discount.java
  src/main/java/shop/Main.java
  src/test/java/shop/DiscountTest.java
```

Maven expects exactly these folders. `src/main` is what you ship, `src/test` is what only you see.

The folder `shop` below `java` is a **package**: a family name for classes, so that your `Main` and somebody else's don't clash. Each file says it on its first line, `package shop;`. A class or method without `public` can be used only inside its own package.

## The description

`pom.xml` says what the project is and what it needs:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.example</groupId>
  <artifactId>shop</artifactId>
  <version>1.0.0</version>

  <properties>
    <maven.compiler.release>25</maven.compiler.release>
    <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
  </properties>

  <dependencies>
    <dependency>
      <groupId>org.junit.jupiter</groupId>
      <artifactId>junit-jupiter</artifactId>
      <version>6.1.3</version>
      <scope>test</scope>
    </dependency>
  </dependencies>

  <build>
    <plugins>
      <plugin>
        <artifactId>maven-compiler-plugin</artifactId>
        <version>3.16.0</version>
        <configuration>
          <compilerArgs>
            <arg>-Xlint:all</arg>
            <arg>-Werror</arg>
          </compilerArgs>
        </configuration>
      </plugin>
      <plugin>
        <artifactId>maven-surefire-plugin</artifactId>
        <version>3.7.0</version>
      </plugin>
      <plugin>
        <artifactId>maven-jar-plugin</artifactId>
        <version>3.5.1</version>
        <configuration>
          <archive>
            <manifest>
              <mainClass>shop.Main</mainClass>
            </manifest>
          </archive>
        </configuration>
      </plugin>
    </plugins>
  </build>
</project>
```

| Part | Means |
|---|---|
| `groupId`, `artifactId`, `version` | the project's full name |
| `maven.compiler.release` | which Java it's written for |
| `dependencies` | libraries. `scope` `test` means: only for tests, never shipped |
| `plugins` | the tools that do the work, each with an exact version |
| `-Xlint:all`, `-Werror` | show every warning, and treat it as an error |

The last line is strict on purpose. A warning nobody has to fix is a warning nobody reads.

## The code

```java
package shop;

public class Main {
    public static void main(String[] args) {
        if (args.length != 2 || !args[0].matches("[0-9]{1,8}")) {
            System.err.println("Usage: shop CENTS CODE");
            System.exit(2);
        }
        System.out.println(Discount.priceAfter(Long.parseLong(args[0]), args[1]));
    }
}
```

In a project, `main` is usually written in the long form. `System.err` is for messages and `System.exit(2)` tells whoever started the program that something went wrong (0 means fine).

Here is a first version of the rule. The coupon SPARK10 takes 10% off orders of **at least** 50.00:

```java
package shop;

/** Works out what an order costs after a coupon. All amounts are in cents. */
public final class Discount {
    public static final long MINIMUM = 5_000;
    public static final long MAX_ORDER = 10_000_000;

    private Discount() {}

    /** SPARK10 takes 10% off orders of at least 50.00. An unknown code changes nothing. */
    public static long priceAfter(long cents, String code) {
        if ("SPARK10".equals(code) && cents > MINIMUM) {
            return cents - cents / 10;
        }
        return cents;
    }
}
```

`"SPARK10".equals(code)` is written that way round so that it also works when `code` is `null`.

## Your first tests

```java
package shop;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class DiscountTest {
    @Test
    void takesTenPercentOff() {
        assertEquals(9_000, Discount.priceAfter(10_000, "SPARK10"));
    }

    @Test
    void smallOrdersPayInFull() {
        assertEquals(1_000, Discount.priceAfter(1_000, "SPARK10"));
    }
}
```

`@Test` marks a method as a test. `assertEquals` takes what you **expect** first, and what you got second. Run them inside the folder `shop`. Maven prints a lot, so this page shows only the lines that matter:

```text
$ mvn test
[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

All green. Ship it?

## Break it: green and wrong

Both tests ask what the author had in mind. Now ask what a customer, a tired colleague or an attacker would send:

```java
package shop;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Random;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.NullAndEmptySource;
import org.junit.jupiter.params.provider.ValueSource;

class DiscountEdgeTest {
    @ParameterizedTest
    @CsvSource({"0, 0", "4999, 4999", "5000, 4500", "5001, 4501", "10000000, 9000000"})
    void isRightAtTheEdges(long before, long after) {
        assertEquals(after, Discount.priceAfter(before, "SPARK10"));
    }

    @ParameterizedTest
    @ValueSource(longs = {-1, -5_000, 10_000_001, Long.MIN_VALUE, Long.MAX_VALUE})
    void refusesImpossibleOrders(long cents) {
        assertThrows(IllegalArgumentException.class, () -> Discount.priceAfter(cents, "SPARK10"));
    }

    @ParameterizedTest
    @NullAndEmptySource
    @ValueSource(strings = {"spark10", "SPARK10 ", "SPARK100", "' OR 1=1 --"})
    void anyOtherCodeChangesNothing(String code) {
        assertEquals(10_000, Discount.priceAfter(10_000, code));
    }

    @Test
    void neverCostsMoreAndNeverLessThanNinetyPercent() {
        Random random = new Random(7);
        for (int i = 0; i < 100_000; i++) {
            long cents = random.nextLong(Discount.MAX_ORDER + 1);
            long price = Discount.priceAfter(cents, "SPARK10");
            assertTrue(price <= cents && price * 10 >= cents * 9, () -> "wrong for " + cents);
        }
    }
}
```

- **`@CsvSource`** is a table: each row runs as its own test. Look at the rows. They sit right at the edge: just below it, on it, and just above.
- **`assertThrows`** says that this **must** fail. `() -> ...` wraps the call, so that JUnit can run it and catch the exception.
- **`anyOtherCodeChangesNothing`** tries what is almost right, and what is nonsense.
- **The last test** has no fixed answer. It checks a **rule** that must hold for every order, with 100,000 random ones. The seed 7 makes each run the same, so a failure can be repeated. (Here a predictable `Random` is just what you want.)

```text
$ mvn test
[ERROR]   DiscountEdgeTest.isRightAtTheEdges:18 expected: <4500> but was: <5000>
[ERROR]   DiscountEdgeTest.refusesImpossibleOrders:24 Expected java.lang.IllegalArgumentException to be thrown, but nothing was thrown.
[ERROR] Tests run: 19, Failures: 6, Errors: 0, Skipped: 0
[INFO] BUILD FAILURE
```

Two mistakes were in there all the time. The order of exactly 50.00 pays in full, because the code says `>` instead of `>=`. And negative orders go through, so the shop would again pay the customer.

The first tests ran every line of the program. A tool that measures **coverage** would have shown 100%. Coverage tells you which lines nobody has tried. It doesn't tell you that the tried ones are right.

## Secure habit 11: test what must never happen

> [!TIP]
> For each rule, write a test that breaks it. Try the edge, one step beyond, nothing at all, and nonsense. An attacker does the same, without telling you the result.

A good order of work: write the test first and see it **fail**. A test that has never been red might not test anything.

The repaired rule:

```java
package shop;

/** Works out what an order costs after a coupon. All amounts are in cents. */
public final class Discount {
    public static final long MINIMUM = 5_000;
    public static final long MAX_ORDER = 10_000_000;

    private Discount() {}

    /** SPARK10 takes 10% off orders of at least 50.00. An unknown code changes nothing. */
    public static long priceAfter(long cents, String code) {
        if (cents < 0 || cents > MAX_ORDER) {
            throw new IllegalArgumentException("an order is 0 to " + MAX_ORDER + " cents");
        }
        if ("SPARK10".equals(code) && cents >= MINIMUM) {
            return cents - cents / 10;
        }
        return cents;
    }
}
```

```text
$ mvn package
[INFO] Tests run: 19, Failures: 0, Errors: 0, Skipped: 0
[INFO] Building jar: target/shop-1.0.0.jar
[INFO] BUILD SUCCESS
```

`mvn package` compiles, runs all tests, and only then builds the jar in `target`. When a test fails, there is no jar. Put `target/` into `.gitignore`, because it can always be built again.

When you find a bug one day, write the test that shows it **before** you repair it. Then it can never come back unnoticed.

## Libraries are other people's code in your program

JUnit is one line in `pom.xml`. It brings friends:

```text
$ mvn dependency:tree
com.example:shop:jar:1.0.0
\- org.junit.jupiter:junit-jupiter:jar:6.1.3:test
   +- org.junit.jupiter:junit-jupiter-api:jar:6.1.3:test
   |  +- org.opentest4j:opentest4j:jar:1.3.0:test
   |  +- org.junit.platform:junit-platform-commons:jar:6.1.3:test
   |  +- org.apiguardian:apiguardian-api:jar:1.1.2:test
   |  \- org.jspecify:jspecify:jar:1.0.0:test
   +- org.junit.jupiter:junit-jupiter-params:jar:6.1.3:test
   \- org.junit.jupiter:junit-jupiter-engine:jar:6.1.3:test
      \- org.junit.platform:junit-platform-engine:jar:6.1.3:test
```

You named one library and got eight more. In a program you ship, each of them runs with all the rights of your program. In 2021, a hole in one logging library, Log4j, opened an enormous number of servers all over the world, and many of their owners didn't even know that they were using it.

- **Do you need it?** Ten lines of your own are often better than a library for ten lines.
- **Is it alive?** Look for recent releases and an address for reporting security problems.
- **Check the name twice.** Attackers publish libraries whose names are one letter off.
- **Write exact versions**, as above. Never `LATEST` or a range: the build must not change overnight without you.
- **Watch them.** On GitHub, switch on Dependabot. It tells you when a library you use has a known hole. JV18 builds this check into the release.

## Practice

**1.** Add a coupon `EMBER500` that takes 5.00 off orders of at least 20.00. Write the tests first. What must never happen?

:::solution
The tests:

```java
@ParameterizedTest
@CsvSource({"1999, 1999", "2000, 1500", "2001, 1501"})
void takesFiveOff(long before, long after) {
    assertEquals(after, Discount.priceAfter(before, "EMBER500"));
}
```

And in `priceAfter`, before the last `return`:

```java
if ("EMBER500".equals(code) && cents >= 2_000) {
    return cents - 500;
}
```

What must never happen is a price below zero. It can't here, because the smallest order is larger than the discount. If somebody lowers the 2,000 later, only a test will notice, so extend the random test to this coupon.
:::

**2.** In `Discount`, change `cents / 10` to `cents / 9`, and run the tests. Then change it back, delete the line with `throw`, and run them again. What are you testing?

:::answer
Your tests. A change that makes the program wrong must turn at least one test red. If all stay green, you've found a gap. There are tools that make hundreds of such changes by themselves. This is called mutation testing.
:::

**3.** Move `FailureCounter` from JV7 into a Maven project, and turn `CounterCheck` into JUnit tests.

:::hint
Copy `pom.xml` and change the `artifactId` and the `mainClass`. Give the class a `package` line, and each `check` its own `@Test` method with a name that reads like a sentence.
:::

:::solution
One of the tests:

```java
@Test
void aFloodOfNamesStopsAtTheLimit() {
    FailureCounter counter = new FailureCounter(100);
    for (int i = 0; i < 100_000; i++) {
        counter.add("nobody" + i);
    }
    assertEquals(100, counter.names());
    assertEquals(99_900, counter.notCounted());
}
```

Each test makes its own counter. Tests that share an object can pass or fail depending on their order.
:::

## Quick reference

| Task | How |
|---|---|
| Compile and test | `mvn test` |
| One test class | `mvn test -Dtest=DiscountTest` |
| Test and pack | `mvn package`, result in `target/` |
| Start afresh | `mvn clean` |
| Which libraries? | `mvn dependency:tree` |
| Expect a value | `assertEquals(expected, actual)` |
| Expect a refusal | `assertThrows(X.class, () -> call())` |
| Many cases | `@ParameterizedTest` with `@CsvSource` or `@ValueSource` |

## Self-check

**Q1.** All tests are green and the coverage is 100%. What do you know?

:::answer
That every line ran, and that the answers you asked for were right. You know nothing about the questions you didn't ask, such as the edge or a negative number.
:::

**Q2.** Why should you see a new test fail once?

:::answer
To know that it can. A test with a mistake in it might always pass.
:::

**Q3.** A library is used only by a library you use. Is it your problem?

:::answer
Yes. It's part of your program, and it runs with your program's rights. `mvn dependency:tree` shows you all of them.
:::

## Checkpoint

You can build, test and pack a project. Next: [streams and logs](/tracks/java-foundations/jv11-streams-and-logs), where one line of spaces stops a log analyzer.
