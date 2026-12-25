---
title: "F3.4: Twins"
group: "Level 3: Engine (kilnscript)"
summary: Let a program write thousands of random scripts, compare two ways of running them, and find out with planted mistakes how good your tests really are.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

A machine that writes scripts, and one that compares:

```text
$ mvn test -Dtest=TwinTest
{a result=5944,
 divided by zero=769,
 the number gets too large=169,
 this takes too long=1068,
 too many functions call each other=2050}
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0
```

## What you'll learn

- Differential testing: two programs, one answer
- Making random input that's **allowed**, and still wild
- Testing your tests, by planting mistakes
- What twins can never find

## Break it: how good are twelve green tests?

After the last lesson, all tests were green. I wanted to know what that's worth. So I built mistakes into the program, one at a time, all of them of the kind that happens on a tired evening. Then I ran the twelve tests on each:

| Planted mistake | What it does | Our tests |
|---|---|---|
| a `long` takes one place, not two | variables lie on top of each other | red |
| the line of a division is always 1 | the wrong place in the message | red |
| fuel is burned at the end of a loop | off by one round | red |
| `<=` compiled like `<` | wrong for exactly one value | **green** |
| `leave` is forgotten | a script stops after some calls, one after the other | **green** |
| the left side of `&&` is computed twice | right result, too much fuel | **green** |
| a wrong check for numbers that get too large | wrong for one pair of numbers | **green** |

Four of seven would have been shipped. And I had thought of those tests with some care.

You can't think of every mistake. But we have something that most programs don't have: **somebody who knows the right answer**. The judge from F3.2 is slow and simple, and it's right. So we need no examples with results. Any script will do, and the judge says what should come out.

## Step 1: a program that writes scripts

In F3.1, we damaged a good script. Those mostly end in the parser, and never get to the compiler. Here we need scripts that the checker **accepts**. So the generator thinks like the checker, only backwards. The checker asks "which type does this have?". The generator says "I need a `num`" and rolls dice for how to get one:

```java
package kilnscript;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import kilnscript.core.Type;

/** Writes scripts that make no sense to people, but that the checker accepts. The same seed gives the same script. */
public final class ScriptMaker {
    private static final Type[] TYPES = Type.values();

    private record Variable(String name, Type type) {}

    private record Function(String name, List<Type> parameters, Type result) {}

    private final Random random;
    private final StringBuilder out = new StringBuilder();
    private final List<Function> functions = new ArrayList<>();
    private final List<Variable> visible = new ArrayList<>();
    private int names;

    private ScriptMaker(long seed) {
        random = new Random(seed);
    }

    public static String write(long seed) {
        ScriptMaker maker = new ScriptMaker(seed);
        maker.functions.add(new Function("main", List.of(Type.NUM, Type.TEXT, Type.BOOL), Type.TEXT));
        for (int i = maker.random.nextInt(4); i > 0; i--) {
            List<Type> parameters = maker.random.ints(maker.random.nextInt(4), 0, TYPES.length).mapToObj(type -> TYPES[type]).toList();
            maker.functions.add(new Function("g" + i, parameters, maker.type()));
        }
        maker.functions.forEach(maker::function);
        return maker.out.toString();
    }

    private Type type() {
        return TYPES[random.nextInt(TYPES.length)];
    }

    private void function(Function function) {
        visible.clear();
        names = 0;
        List<String> parameters = new ArrayList<>();
        for (Type type : function.parameters()) {
            Variable parameter = declare(type);
            parameters.add(parameter.name() + ": " + type);
        }
        out.append("fn ").append(function.name()).append('(').append(String.join(", ", parameters)).append(") -> ").append(function.result()).append(" {\n");
        block(function.result(), 3, true);
        out.append("}\n");
    }

    private Variable declare(Type type) {
        Variable variable = new Variable("v" + names++, type);
        visible.add(variable);
        return variable;
    }

    /** True if nobody gets past this block. The checker allows nothing after that. */
    private boolean block(Type result, int depth, boolean mustReturn) {
        int before = visible.size();
        boolean isOver = false;
        for (int i = random.nextInt(4); i > 0 && !isOver; i--) {
            isOver = statement(result, depth);
        }
        if (!isOver && mustReturn && depth > 0 && random.nextInt(4) == 0) {
            isOver = condition(result, depth, true);
        } else if (!isOver && (mustReturn || random.nextInt(5) == 0)) {
            out.append("return ").append(value(result, 3)).append(";\n");
            isOver = true;
        }
        visible.subList(before, visible.size()).clear();
        return isOver;
    }

    private boolean condition(Type result, int depth, boolean mustReturn) {
        out.append("if ").append(value(Type.BOOL, 2)).append(" {\n");
        boolean first = block(result, depth - 1, mustReturn);
        out.append("} else {\n");
        boolean second = block(result, depth - 1, mustReturn);
        out.append("}\n");
        return first && second;
    }

    private boolean statement(Type result, int depth) {
        switch (random.nextInt(depth > 0 ? 6 : 3)) {
            case 0 -> {
                Type type = type();
                String value = value(type, 3);
                out.append("let ").append(declare(type).name()).append(" = ").append(value).append(";\n");
            }
            case 1 -> {
                if (!visible.isEmpty()) {
                    Variable variable = visible.get(random.nextInt(visible.size()));
                    out.append(variable.name()).append(" = ").append(value(variable.type(), 3)).append(";\n");
                }
            }
            case 2 -> out.append(value(type(), 2)).append(";\n");
            case 3 -> {
                out.append("while ").append(value(Type.BOOL, 2)).append(" {\n");
                block(result, depth - 1, random.nextInt(5) == 0);
                out.append("}\n");
            }
            default -> {
                return condition(result, depth, false);
            }
        }
        return false;
    }

    private String one(String... choices) {
        return choices[random.nextInt(choices.length)];
    }

    private String value(Type type, int depth) {
        List<Variable> fitting = visible.stream().filter(variable -> variable.type() == type).toList();
        if (!fitting.isEmpty() && random.nextInt(3) == 0) {
            return fitting.get(random.nextInt(fitting.size())).name();
        }
        List<Function> callable = functions.stream().filter(function -> function.result() == type).toList();
        if (depth > 0 && !callable.isEmpty() && random.nextInt(8) == 0) {
            Function function = callable.get(random.nextInt(callable.size()));
            return function.name() + "(" + String.join(", ", function.parameters().stream().map(each -> value(each, depth - 1)).toList()) + ")";
        }
        if (depth == 0 || random.nextInt(4) == 0) {
            return switch (type) {
                case NUM -> one("0", "1", "2", "3", "7", "1000", "999999999999999999", Integer.toString(random.nextInt(100)));
                case BOOL -> one("true", "false");
                case TEXT -> one("\"\"", "\"a\"", "\"b\"", "\"\\\"\\n\"", "\"long, longer\"");
            };
        }
        return switch (type) {
            case NUM -> random.nextInt(6) == 0 ? "len(" + value(Type.TEXT, depth - 1) + ")"
                    : "(" + value(Type.NUM, depth - 1) + one(" + ", " - ", " * ", " / ", " % ") + value(Type.NUM, depth - 1) + ")";
            case TEXT -> random.nextInt(3) == 0 ? "text(" + value(Type.NUM, depth - 1) + ")"
                    : "(" + value(Type.TEXT, depth - 1) + " + " + value(Type.TEXT, depth - 1) + ")";
            case BOOL -> switch (random.nextInt(4)) {
                case 0 -> "!" + value(Type.BOOL, depth - 1);
                case 1 -> "(" + value(Type.BOOL, depth - 1) + one(" && ", " || ", " == ", " != ") + value(Type.BOOL, depth - 1) + ")";
                case 2 -> "(" + value(Type.TEXT, depth - 1) + one(" == ", " != ") + value(Type.TEXT, depth - 1) + ")";
                default -> "(" + value(Type.NUM, depth - 1) + one(" == ", " != ", " < ", " <= ", " > ", " >= ") + value(Type.NUM, depth - 1) + ")";
            };
        };
    }
}
```

- **It remembers what's visible.** A variable is only used where it exists. `visible` grows with each `let` and shrinks at the end of each block, exactly like in the checker.
- **It has favorite numbers.** 0, 1 and 999999999999999999 come up far more often than chance would allow. Mistakes live at the edges.
- **It has a depth**, or it would never come to an end.
- **The same seed gives the same script.** When something fails, the message contains the seed, and you can run it again as often as you like.

My generator was wrong at first, and not my compiler: it wrote statements after an `if` where both sides return. The checker refused it, "nobody ever gets here". That's a good sign for the checker.

This is one of the scripts:

```text
$ java Show.java 9
fn main(v0: num, v1: text, v2: bool) -> text {
return ("long, longer" + v1);
}
fn g2(v0: bool) -> bool {
((1000 - 3) < 0);
if !("" == "\"\n") {
} else {
let v1 = 1;
v1;
("\"\n" + "");
}
return true;
}
fn g1(v0: num, v1: text, v2: num) -> bool {
return !((7 - 0) > (3 + 3));
}
```

Nobody would write that. That's the point.

## Step 2: compare everything

```java
package kilnscript;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Map;
import java.util.TreeMap;
import java.util.stream.LongStream;
import kilnscript.core.Script;
import org.junit.jupiter.api.Test;

/** Two ways to run a script that must never differ: not in the result, not in the reason for a stop, and not in the fuel. */
class TwinTest {
    private static String outcome(long seed) {
        String source = ScriptMaker.write(seed);
        try {
            ScriptTest.Outcome outcome = ScriptTest.runBoth(Script.compile(source), "main", seed % 10, "text", seed % 2 == 0);
            return outcome.stopped() == null ? "a result" : outcome.stopped().replaceFirst("line [0-9]+: ", "");
        } catch (Throwable e) {
            throw new AssertionError("seed " + seed + "\n" + source, e);
        }
    }

    @Test
    void tenThousandScripts() {
        int count = Integer.getInteger("scripts", 10_000);
        Map<String, Integer> outcomes = new TreeMap<>();
        LongStream.range(0, count).parallel().mapToObj(TwinTest::outcome).toList().forEach(outcome -> outcomes.merge(outcome, 1, Integer::sum));
        System.out.println(outcomes);
        assertTrue(outcomes.size() == 5, "some way to end never happened, so nobody has compared it");
    }
}
```

What's compared? The result, the reason for a stop **with its line**, and the fuel that's left. The last one is the sharpest. Two programs can come to the same result in different ways, but hardly ever with the same number of units.

And look at the last line of the test. It demands that all five endings have happened: a result, and each of the four reasons to stop. When a generator only writes scripts that end after one step, all of them agree, and the test is green and worthless. **Always check that your random tests reach the interesting places.**

In that spirit: 10,000 scripts, and no difference. I was a little disappointed.

## Step 3: plant the mistakes

So does the test find anything at all? Now the mistakes from the table have their turn again. How many scripts does it take?

| Planted mistake | Found after |
|---|---|
| a `long` takes one place, not two | 1 script |
| fuel is burned at the end of a loop | 4 |
| the line of a division is always 1 | 16 |
| `leave` is forgotten | 51 |
| the left side of `&&` is computed twice | 130 |
| `<=` compiled like `<` | 261 |
| a wrong check for numbers that get too large | **not in 30,000** |

The first six are found within a blink, and three of them had been invisible before. This is called **mutation testing**, and it answers a question that no number of green tests can answer: would you notice?

## Step 4: what twins have in common

The last one isn't found, and it never will be. The mistake was in `Machine.multiply`:

```java
long product = a * b;
if (a != 0 && product / a != b) {       // looks right
    throw new Stopped(Stopped.Why.TOO_LARGE, line);
}
```

"Divide again, and see if you get back what you had." You'll find this check in many programs. It misses one case: `-1 * -9223372036854775808`. The product is too large and wraps around to the smallest number, and divided by -1 it wraps around once more, back to `b`.

Judge and compiler both call `Machine.multiply`. So they're **both wrong in the same way**, and agree. Two witnesses who read the same newspaper are one witness. For what the twins share, we need a different judge:

```java
package kilnscript;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.math.BigInteger;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.BinaryOperator;
import kilnscript.core.Machine;
import kilnscript.core.Script;
import kilnscript.core.ScriptError;
import kilnscript.core.Stopped;
import org.junit.jupiter.api.Test;

/** Both ways to run a script use the same arithmetic, so comparing them says nothing about it. This judge is BigInteger. */
class ArithmeticTest {
    private static final Map<String, BinaryOperator<BigInteger>> SIGNS = Map.of(
            "+", BigInteger::add, "-", BigInteger::subtract, "*", BigInteger::multiply, "/", BigInteger::divide, "%", BigInteger::remainder);

    @Test
    void theEdgesOfTheNumbers() throws ScriptError {
        List<Long> interesting = new ArrayList<>();
        for (long base : new long[] {0, Long.MAX_VALUE, Long.MIN_VALUE, 1L << 31, 1L << 32, 3_037_000_499L, -3_037_000_499L, Long.MIN_VALUE / 2}) {
            for (long near = -3; near <= 3; near++) {
                interesting.add(base + near);
            }
        }
        for (var sign : SIGNS.entrySet()) {
            Script script = Script.compile("fn f(a: num, b: num) -> num { return a " + sign.getKey() + " b; }");
            for (long a : interesting) {
                for (long b : interesting) {
                    assertEquals(expected(sign.getValue(), a, b), actual(script, a, b), a + " " + sign.getKey() + " " + b);
                }
            }
        }
    }

    private static Object expected(BinaryOperator<BigInteger> operation, long a, long b) {
        try {
            BigInteger exact = operation.apply(BigInteger.valueOf(a), BigInteger.valueOf(b));
            return exact.bitLength() < 64 ? exact.longValue() : Stopped.Why.TOO_LARGE;
        } catch (ArithmeticException e) {
            return Stopped.Why.DIVIDED_BY_ZERO;
        }
    }

    private static Object actual(Script script, long a, long b) {
        try {
            return script.call("f", new Machine(100), a, b);
        } catch (Stopped e) {
            return e.why();
        }
    }
}
```

`BigInteger` has no largest number. The test takes the numbers around every edge, all of them with all others, and finds the planted mistake at once:

```text
-1 * -9223372036854775808 ==> expected: <TOO_LARGE>
                              but was: <-9223372036854775808>
```

```text
$ mvn test
[INFO] Tests run: 14, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

You can use this way of testing far more often than you'd think. The old version of a program and the new one. Your fast search and a simple loop. Your parser and the one from a library. Whenever two things should do the same, let the dice write the questions.

## Practice

**1.** Plant a mistake of your own in `Compiler` or `Interpreter`. How many scripts does it take?

:::hint
Good ones are small: a `>` for a `>=`, two swapped arguments, a forgotten `dup`. Run it with `mvn test -Dtest=TwinTest`.
:::

**2.** Let it run through the night, with other scripts than in the daytime.

:::solution
The number of scripts can already be set: `mvn test -Dtest=TwinTest -DargLine=-Dscripts=5000000`. For other scripts, add a start for the seeds:

```java
long first = Long.getLong("seed", 0);
LongStream.range(first, first + count)
```

At night, pass the date as the seed and keep the output. In the normal build, keep the seed fixed. A build that's red today and green tomorrow with the same code is one that people stop believing.
:::

**3.** A failing script has 60 lines. How do you find the 3 that matter?

:::solution
Let the computer do it. Take out one line. Does it still compile, and do the twins still differ? Then leave it out, otherwise put it back. Repeat until no line can go. It's called **shrinking**, and libraries such as jqwik do it for you.
:::

## The files

:::solution src/test/java/kilnscript/ArithmeticTest.java
```java
package kilnscript;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.math.BigInteger;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.BinaryOperator;
import kilnscript.core.Machine;
import kilnscript.core.Script;
import kilnscript.core.ScriptError;
import kilnscript.core.Stopped;
import org.junit.jupiter.api.Test;

/** Both ways to run a script use the same arithmetic, so comparing them says nothing about it. This judge is BigInteger. */
class ArithmeticTest {
    private static final Map<String, BinaryOperator<BigInteger>> SIGNS = Map.of(
            "+", BigInteger::add, "-", BigInteger::subtract, "*", BigInteger::multiply, "/", BigInteger::divide, "%", BigInteger::remainder);

    @Test
    void theEdgesOfTheNumbers() throws ScriptError {
        List<Long> interesting = new ArrayList<>();
        for (long base : new long[] {0, Long.MAX_VALUE, Long.MIN_VALUE, 1L << 31, 1L << 32, 3_037_000_499L, -3_037_000_499L, Long.MIN_VALUE / 2}) {
            for (long near = -3; near <= 3; near++) {
                interesting.add(base + near);
            }
        }
        for (var sign : SIGNS.entrySet()) {
            Script script = Script.compile("fn f(a: num, b: num) -> num { return a " + sign.getKey() + " b; }");
            for (long a : interesting) {
                for (long b : interesting) {
                    assertEquals(expected(sign.getValue(), a, b), actual(script, a, b), a + " " + sign.getKey() + " " + b);
                }
            }
        }
    }

    private static Object expected(BinaryOperator<BigInteger> operation, long a, long b) {
        try {
            BigInteger exact = operation.apply(BigInteger.valueOf(a), BigInteger.valueOf(b));
            return exact.bitLength() < 64 ? exact.longValue() : Stopped.Why.TOO_LARGE;
        } catch (ArithmeticException e) {
            return Stopped.Why.DIVIDED_BY_ZERO;
        }
    }

    private static Object actual(Script script, long a, long b) {
        try {
            return script.call("f", new Machine(100), a, b);
        } catch (Stopped e) {
            return e.why();
        }
    }
}
```
:::

:::solution src/test/java/kilnscript/ScriptMaker.java
```java
package kilnscript;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import kilnscript.core.Type;

/** Writes scripts that make no sense to people, but that the checker accepts. The same seed gives the same script. */
public final class ScriptMaker {
    private static final Type[] TYPES = Type.values();

    private record Variable(String name, Type type) {}

    private record Function(String name, List<Type> parameters, Type result) {}

    private final Random random;
    private final StringBuilder out = new StringBuilder();
    private final List<Function> functions = new ArrayList<>();
    private final List<Variable> visible = new ArrayList<>();
    private int names;

    private ScriptMaker(long seed) {
        random = new Random(seed);
    }

    public static String write(long seed) {
        ScriptMaker maker = new ScriptMaker(seed);
        maker.functions.add(new Function("main", List.of(Type.NUM, Type.TEXT, Type.BOOL), Type.TEXT));
        for (int i = maker.random.nextInt(4); i > 0; i--) {
            List<Type> parameters = maker.random.ints(maker.random.nextInt(4), 0, TYPES.length).mapToObj(type -> TYPES[type]).toList();
            maker.functions.add(new Function("g" + i, parameters, maker.type()));
        }
        maker.functions.forEach(maker::function);
        return maker.out.toString();
    }

    private Type type() {
        return TYPES[random.nextInt(TYPES.length)];
    }

    private void function(Function function) {
        visible.clear();
        names = 0;
        List<String> parameters = new ArrayList<>();
        for (Type type : function.parameters()) {
            Variable parameter = declare(type);
            parameters.add(parameter.name() + ": " + type);
        }
        out.append("fn ").append(function.name()).append('(').append(String.join(", ", parameters)).append(") -> ").append(function.result()).append(" {\n");
        block(function.result(), 3, true);
        out.append("}\n");
    }

    private Variable declare(Type type) {
        Variable variable = new Variable("v" + names++, type);
        visible.add(variable);
        return variable;
    }

    /** True if nobody gets past this block. The checker allows nothing after that. */
    private boolean block(Type result, int depth, boolean mustReturn) {
        int before = visible.size();
        boolean isOver = false;
        for (int i = random.nextInt(4); i > 0 && !isOver; i--) {
            isOver = statement(result, depth);
        }
        if (!isOver && mustReturn && depth > 0 && random.nextInt(4) == 0) {
            isOver = condition(result, depth, true);
        } else if (!isOver && (mustReturn || random.nextInt(5) == 0)) {
            out.append("return ").append(value(result, 3)).append(";\n");
            isOver = true;
        }
        visible.subList(before, visible.size()).clear();
        return isOver;
    }

    private boolean condition(Type result, int depth, boolean mustReturn) {
        out.append("if ").append(value(Type.BOOL, 2)).append(" {\n");
        boolean first = block(result, depth - 1, mustReturn);
        out.append("} else {\n");
        boolean second = block(result, depth - 1, mustReturn);
        out.append("}\n");
        return first && second;
    }

    private boolean statement(Type result, int depth) {
        switch (random.nextInt(depth > 0 ? 6 : 3)) {
            case 0 -> {
                Type type = type();
                String value = value(type, 3);
                out.append("let ").append(declare(type).name()).append(" = ").append(value).append(";\n");
            }
            case 1 -> {
                if (!visible.isEmpty()) {
                    Variable variable = visible.get(random.nextInt(visible.size()));
                    out.append(variable.name()).append(" = ").append(value(variable.type(), 3)).append(";\n");
                }
            }
            case 2 -> out.append(value(type(), 2)).append(";\n");
            case 3 -> {
                out.append("while ").append(value(Type.BOOL, 2)).append(" {\n");
                block(result, depth - 1, random.nextInt(5) == 0);
                out.append("}\n");
            }
            default -> {
                return condition(result, depth, false);
            }
        }
        return false;
    }

    private String one(String... choices) {
        return choices[random.nextInt(choices.length)];
    }

    private String value(Type type, int depth) {
        List<Variable> fitting = visible.stream().filter(variable -> variable.type() == type).toList();
        if (!fitting.isEmpty() && random.nextInt(3) == 0) {
            return fitting.get(random.nextInt(fitting.size())).name();
        }
        List<Function> callable = functions.stream().filter(function -> function.result() == type).toList();
        if (depth > 0 && !callable.isEmpty() && random.nextInt(8) == 0) {
            Function function = callable.get(random.nextInt(callable.size()));
            return function.name() + "(" + String.join(", ", function.parameters().stream().map(each -> value(each, depth - 1)).toList()) + ")";
        }
        if (depth == 0 || random.nextInt(4) == 0) {
            return switch (type) {
                case NUM -> one("0", "1", "2", "3", "7", "1000", "999999999999999999", Integer.toString(random.nextInt(100)));
                case BOOL -> one("true", "false");
                case TEXT -> one("\"\"", "\"a\"", "\"b\"", "\"\\\"\\n\"", "\"long, longer\"");
            };
        }
        return switch (type) {
            case NUM -> random.nextInt(6) == 0 ? "len(" + value(Type.TEXT, depth - 1) + ")"
                    : "(" + value(Type.NUM, depth - 1) + one(" + ", " - ", " * ", " / ", " % ") + value(Type.NUM, depth - 1) + ")";
            case TEXT -> random.nextInt(3) == 0 ? "text(" + value(Type.NUM, depth - 1) + ")"
                    : "(" + value(Type.TEXT, depth - 1) + " + " + value(Type.TEXT, depth - 1) + ")";
            case BOOL -> switch (random.nextInt(4)) {
                case 0 -> "!" + value(Type.BOOL, depth - 1);
                case 1 -> "(" + value(Type.BOOL, depth - 1) + one(" && ", " || ", " == ", " != ") + value(Type.BOOL, depth - 1) + ")";
                case 2 -> "(" + value(Type.TEXT, depth - 1) + one(" == ", " != ") + value(Type.TEXT, depth - 1) + ")";
                default -> "(" + value(Type.NUM, depth - 1) + one(" == ", " != ", " < ", " <= ", " > ", " >= ") + value(Type.NUM, depth - 1) + ")";
            };
        };
    }
}
```
:::

:::solution src/test/java/kilnscript/TwinTest.java
```java
package kilnscript;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Map;
import java.util.TreeMap;
import java.util.stream.LongStream;
import kilnscript.core.Script;
import org.junit.jupiter.api.Test;

/** Two ways to run a script that must never differ: not in the result, not in the reason for a stop, and not in the fuel. */
class TwinTest {
    private static String outcome(long seed) {
        String source = ScriptMaker.write(seed);
        try {
            ScriptTest.Outcome outcome = ScriptTest.runBoth(Script.compile(source), "main", seed % 10, "text", seed % 2 == 0);
            return outcome.stopped() == null ? "a result" : outcome.stopped().replaceFirst("line [0-9]+: ", "");
        } catch (Throwable e) {
            throw new AssertionError("seed " + seed + "\n" + source, e);
        }
    }

    @Test
    void tenThousandScripts() {
        int count = Integer.getInteger("scripts", 10_000);
        Map<String, Integer> outcomes = new TreeMap<>();
        LongStream.range(0, count).parallel().mapToObj(TwinTest::outcome).toList().forEach(outcome -> outcomes.merge(outcome, 1, Integer::sum));
        System.out.println(outcomes);
        assertTrue(outcomes.size() == 5, "some way to end never happened, so nobody has compared it");
    }
}
```
:::

## Self-check

**Q1.** Why do the random scripts need no expected results?

:::answer
The judge gives them. It's the simple version that does the same, and only the difference between the two matters.
:::

**Q2.** Why does the test demand that every kind of ending has happened?

:::answer
Otherwise it could be green although the generator only makes harmless scripts. Then it would have compared almost nothing.
:::

**Q3.** Which mistakes can comparing twins never find?

:::answer
Those in the parts that both share. Both are wrong in the same way and agree.
:::

## Checkpoint

Now you know that the fast one is right, and you know how well you know it. One thing is missing. A script that can only compute is safe and a bit lonely. Next: [doors in the cage](/tracks/java-full-scale/f3-5-cage).
