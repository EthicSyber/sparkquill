---
title: "F3.2: The judge"
group: "Level 3: Engine (kilnscript)"
summary: Refuse scripts that make no sense before they run, run the others with a simple interpreter, and stop every endless one with a single budget.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

Scripts that run, and a set of evil ones that don't get far:

```text
$ java -jar target/kilnscript-1.0.0.jar delivery.kiln delivery 1000 3500 false
840
(4 units of fuel)
```

```text
$ java -jar target/kilnscript-1.0.0.jar evil.kiln memory
line 8: this takes too long
```

The second one tried to make a text as large as your memory.

## What you'll learn

- Checking types, once, so that nobody has to check them again
- Running a tree
- Why you can't stop a thread, and what to do instead
- Finding out what a program really costs

## Break it: "after a second, we just stop it"

There will be scripts with `while true { }`, by mistake or on purpose. The first idea is to give each script a thread, and to stop the thread when it takes too long:

```java
// "If the script takes longer than a second, we stop its thread."
void main() throws Exception {
    AtomicLong rounds = new AtomicLong();
    Thread script = Thread.ofPlatform().daemon().start(() -> {
        while (true) {
            rounds.incrementAndGet();
        }
    });
    Thread.sleep(1_000);
    script.interrupt();
    Thread.sleep(1_000);
    IO.println("a second after interrupt(): " + script.getState() + ", and it's still counting");
    try {
        Thread.class.getMethod("stop").invoke(script);
    } catch (ReflectiveOperationException e) {
        IO.println("stop(): " + (e.getCause() == null ? e : e.getCause()));
    }
}
```

```text
$ java NaiveStop.java
a second after interrupt(): RUNNABLE, and it's still counting
stop(): java.lang.UnsupportedOperationException
```

`interrupt()` is a polite request. Code that computes doesn't notice it. And `stop()`, which did it by force, doesn't work any more, for good reasons: it could hit in the middle of a change and leave half-finished data behind.

So **nobody outside can stop a script. It has to stop itself.** That's easy for us, because we decide what "run" means.

## Step 1: does it make sense?

```java
package kilnscript.core;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Decides if a tree makes sense, and turns it into Code. Everything that can be known before running is checked here. */
public final class Checker {
    static final int MAX_SLOTS = 100;

    private final Map<String, Integer> numbers = new HashMap<>();
    private final List<Syntax.Function> functions;

    // These belong to the function that is being read.
    private final Map<String, Integer> visible = new HashMap<>();
    private final List<Type> slots = new ArrayList<>();
    private Type result = Type.NUM;

    private Checker(List<Syntax.Function> functions) {
        this.functions = functions;
    }

    public static Code.Program check(String script) throws ScriptError {
        List<Syntax.Function> functions = Parser.parse(script);
        Checker checker = new Checker(functions);
        for (Syntax.Function function : functions) {
            String name = function.at().text();
            if (List.of("len", "text").contains(name) || checker.numbers.putIfAbsent(name, checker.numbers.size()) != null) {
                throw new ScriptError(function.at(), "there's already a function " + name);
            }
        }
        List<Code.Function> done = new ArrayList<>();
        for (Syntax.Function function : functions) {
            done.add(checker.function(function));
        }
        return new Code.Program(List.copyOf(done));
    }

    private Code.Function function(Syntax.Function function) throws ScriptError {
        visible.clear();
        slots.clear();
        result = Type.of(function.result());
        for (Syntax.Parameter parameter : function.parameters()) {
            declare(parameter.at(), Type.of(parameter.type()));
        }
        List<Type> parameters = List.copyOf(slots);
        List<Code.Step> body = block(function.body());
        if (!alwaysReturns(body)) {
            throw new ScriptError(function.at(), "this function can end without a return");
        }
        return new Code.Function(function.at().text(), parameters, result, List.copyOf(slots), body, function.depth());
    }

    private int declare(Token name, Type type) throws ScriptError {
        if (visible.putIfAbsent(name.text(), slots.size()) != null) {
            throw new ScriptError(name, "there's already a " + name.text());
        }
        if (slots.size() == MAX_SLOTS) {
            throw new ScriptError(name, "a function has at most " + MAX_SLOTS + " variables");
        }
        slots.add(type);
        return slots.size() - 1;
    }

    /** What's declared in a block can't be seen after it. */
    private List<Code.Step> block(List<Syntax.Statement> statements) throws ScriptError {
        Map<String, Integer> outside = Map.copyOf(visible);
        List<Code.Step> steps = new ArrayList<>();
        for (Syntax.Statement statement : statements) {
            if (alwaysReturns(steps)) {
                throw new ScriptError(statement.at(), "nobody ever gets here");
            }
            steps.add(statement(statement));
        }
        visible.keySet().retainAll(outside.keySet());
        return List.copyOf(steps);
    }

    static boolean alwaysReturns(List<Code.Step> steps) {
        return !steps.isEmpty() && switch (steps.getLast()) {
            case Code.Return _ -> true;
            case Code.If(_, var then, var otherwise) -> alwaysReturns(then) && alwaysReturns(otherwise);
            default -> false;
        };
    }

    private Code.Step statement(Syntax.Statement statement) throws ScriptError {
        return switch (statement) {
            case Syntax.Let(Token name, var written) -> {
                Code.Value value = value(written);
                yield new Code.Store(declare(name, value.type()), value);
            }
            case Syntax.Assign(Token name, var written) -> {
                Code.Local target = local(name);
                yield new Code.Store(target.slot(), value(written, target.type()));
            }
            case Syntax.If(_, var condition, var then, var otherwise) ->
                new Code.If(value(condition, Type.BOOL), block(then), block(otherwise));
            case Syntax.While(Token at, var condition, var body) ->
                new Code.While(value(condition, Type.BOOL), block(body), at.line());
            case Syntax.Return(_, var written) -> new Code.Return(value(written, result));
            case Syntax.Do(_, var written) -> new Code.Do(value(written));
        };
    }

    private Code.Local local(Token name) throws ScriptError {
        Integer slot = visible.get(name.text());
        if (slot == null) {
            throw new ScriptError(name, "I don't know " + name.text());
        }
        return new Code.Local(slots.get(slot), slot);
    }

    private Code.Value value(Syntax.Expression expression, Type expected) throws ScriptError {
        Code.Value value = value(expression);
        if (value.type() != expected) {
            throw new ScriptError(expression.at(), "this should be a " + expected + ", but it's a " + value.type());
        }
        return value;
    }

    private Code.Value value(Syntax.Expression expression) throws ScriptError {
        return switch (expression) {
            case Syntax.Number(Token at) -> new Code.Constant(Type.NUM, Long.valueOf(at.text()));
            case Syntax.Text(Token at) -> new Code.Constant(Type.TEXT, at.text());
            case Syntax.Truth(Token at) -> new Code.Constant(Type.BOOL, at.is("true"));
            case Syntax.Name(Token at) -> local(at);
            case Syntax.Unary(Token at, var inner) when at.is("!") -> new Code.Not(value(inner, Type.BOOL));
            case Syntax.Unary(Token at, var inner) ->
                new Code.Compute(Code.Arithmetic.SUBTRACT, new Code.Constant(Type.NUM, 0L), value(inner, Type.NUM), at.line());
            case Syntax.Binary binary -> binary(binary);
            case Syntax.Call call -> call(call);
        };
    }

    private Code.Value binary(Syntax.Binary binary) throws ScriptError {
        Token at = binary.at();
        Code.Value left = value(binary.left());
        Code.Value right = value(binary.right(), left.type());
        Type type = left.type();
        return switch (at.text()) {
            case "&&", "||" -> new Code.Both(at.is("&&"), needs(Type.BOOL, left, at), right);
            case "==" -> new Code.Compare(Code.Comparison.EQUAL, left, right, at.line());
            case "!=" -> new Code.Compare(Code.Comparison.NOT_EQUAL, left, right, at.line());
            case "<" -> new Code.Compare(Code.Comparison.LESS, needs(Type.NUM, left, at), right, at.line());
            case "<=" -> new Code.Compare(Code.Comparison.LESS_OR_EQUAL, needs(Type.NUM, left, at), right, at.line());
            case ">" -> new Code.Compare(Code.Comparison.GREATER, needs(Type.NUM, left, at), right, at.line());
            case ">=" -> new Code.Compare(Code.Comparison.GREATER_OR_EQUAL, needs(Type.NUM, left, at), right, at.line());
            case "+" -> type == Type.TEXT ? new Code.Join(left, right, at.line())
                    : new Code.Compute(Code.Arithmetic.ADD, needs(Type.NUM, left, at), right, at.line());
            case "-" -> new Code.Compute(Code.Arithmetic.SUBTRACT, needs(Type.NUM, left, at), right, at.line());
            case "*" -> new Code.Compute(Code.Arithmetic.MULTIPLY, needs(Type.NUM, left, at), right, at.line());
            case "/" -> new Code.Compute(Code.Arithmetic.DIVIDE, needs(Type.NUM, left, at), right, at.line());
            case "%" -> new Code.Compute(Code.Arithmetic.REMAINDER, needs(Type.NUM, left, at), right, at.line());
            default -> throw new IllegalStateException("the parser knows a sign that I don't: " + at);
        };
    }

    private static Code.Value needs(Type type, Code.Value value, Token sign) throws ScriptError {
        if (value.type() != type) {
            throw new ScriptError(sign, "'" + sign.text() + "' doesn't work with a " + value.type());
        }
        return value;
    }

    private Code.Value call(Syntax.Call call) throws ScriptError {
        Token name = call.at();
        switch (name.text()) {
            case "len" -> {
                return new Code.Length(arguments(call, List.of(Type.TEXT)).getFirst());
            }
            case "text" -> {
                return new Code.AsText(arguments(call, List.of(Type.NUM)).getFirst(), name.line());
            }
            default -> {
                Integer number = numbers.get(name.text());
                if (number == null) {
                    throw new ScriptError(name, "I don't know a function " + name.text());
                }
                List<Type> wanted = new ArrayList<>();
                for (Syntax.Parameter parameter : functions.get(number).parameters()) {
                    wanted.add(Type.of(parameter.type()));
                }
                return new Code.Call(Type.of(functions.get(number).result()), number, arguments(call, wanted), name.line());
            }
        }
    }

    private List<Code.Value> arguments(Syntax.Call call, List<Type> wanted) throws ScriptError {
        if (call.arguments().size() != wanted.size()) {
            throw new ScriptError(call.at(), call.at().text() + " takes " + wanted.size() + " values, not " + call.arguments().size());
        }
        List<Code.Value> values = new ArrayList<>();
        for (int i = 0; i < wanted.size(); i++) {
            values.add(value(call.arguments().get(i), wanted.get(i)));
        }
        return List.copyOf(values);
    }
}
```

The checker walks over the tree once and builds a new one:

```java
package kilnscript.core;

import java.util.List;

/**
 * A script that makes sense. There are no names left to look up and no types that could be wrong,
 * so whoever runs or translates it has nothing to check.
 */
public sealed interface Code {
    sealed interface Value extends Code {
        Type type();
    }

    record Constant(Type type, Object value) implements Value {}

    /** A parameter or a variable, by its number. */
    record Local(Type type, int slot) implements Value {}

    enum Arithmetic { ADD, SUBTRACT, MULTIPLY, DIVIDE, REMAINDER }

    record Compute(Arithmetic how, Value left, Value right, int line) implements Value {
        @Override
        public Type type() {
            return Type.NUM;
        }
    }

    /** Puts two texts together. */
    record Join(Value left, Value right, int line) implements Value {
        @Override
        public Type type() {
            return Type.TEXT;
        }
    }

    enum Comparison { EQUAL, NOT_EQUAL, LESS, LESS_OR_EQUAL, GREATER, GREATER_OR_EQUAL }

    record Compare(Comparison how, Value left, Value right, int line) implements Value {
        @Override
        public Type type() {
            return Type.BOOL;
        }
    }

    /** "and" stops at the first false, "or" at the first true. */
    record Both(boolean isAnd, Value left, Value right) implements Value {
        @Override
        public Type type() {
            return Type.BOOL;
        }
    }

    record Not(Value value) implements Value {
        @Override
        public Type type() {
            return Type.BOOL;
        }
    }

    record Length(Value text) implements Value {
        @Override
        public Type type() {
            return Type.NUM;
        }
    }

    record AsText(Value number, int line) implements Value {
        @Override
        public Type type() {
            return Type.TEXT;
        }
    }

    record Call(Type type, int function, List<Value> arguments, int line) implements Value {}

    sealed interface Step extends Code {}

    record Store(int slot, Value value) implements Step {}

    record If(Value condition, List<Step> then, List<Step> otherwise) implements Step {}

    record While(Value condition, List<Step> body, int line) implements Step {}

    record Return(Value value) implements Step {}

    record Do(Value value) implements Step {}

    /** The first slots are the parameters. The depth says how much of our stack a call can need. */
    record Function(String name, List<Type> parameters, Type result, List<Type> slots, List<Step> body, int depth) implements Code {}

    record Program(List<Function> functions) implements Code {}
}
```

What's the difference between `Syntax` and `Code`? In `Code`, **nothing can be wrong any more**. There are no names, only numbers: "the third variable", "the second function". Every value has a type, and the types fit. If a script has got here, it has been checked. You can't even write down one that hasn't, because the types don't let you.

You know this as [habit 17](/tracks/java-foundations/jv16-data-from-strangers): turn it into your own type, once, at the border. Everything after it is simpler. The interpreter below has no error message for a wrong type, since there can't be one.

`alwaysReturns` deserves a look. A function that could end without a `return` is refused, and so is a line that nobody ever gets to. The first one would need a value from nowhere. The second is almost always a mistake by the author, and it will make the next lesson easier.

## Step 2: walk the tree

```java
package kilnscript.core;

import java.util.List;

/** Runs Code by walking through the tree. Slow, and so simple that you can see that it's right. */
public final class Interpreter {
    private final Code.Program program;
    private final Machine machine;

    public Interpreter(Code.Program program, Machine machine) {
        this.program = program;
        this.machine = machine;
    }

    public Object call(int function, List<Object> arguments, int line) {
        Code.Function code = program.functions().get(function);
        machine.enter(code.depth(), line);
        Object[] slots = new Object[code.slots().size()];
        for (int i = 0; i < arguments.size(); i++) {
            slots[i] = arguments.get(i);
        }
        Object result = run(code.body(), slots);
        machine.leave(code.depth());
        return result;
    }

    /** The result of the function if one of the steps was a return, and otherwise null. */
    private Object run(List<Code.Step> steps, Object[] slots) {
        for (Code.Step step : steps) {
            Object result = switch (step) {
                case Code.Store(int slot, var value) -> {
                    slots[slot] = value(value, slots);
                    yield null;
                }
                case Code.If(var condition, var then, var otherwise) -> run(truth(condition, slots) ? then : otherwise, slots);
                case Code.While loop -> loop(loop, slots);
                case Code.Return(var value) -> value(value, slots);
                case Code.Do(var value) -> {
                    value(value, slots);
                    yield null;
                }
            };
            if (result != null) {
                return result;
            }
        }
        return null;
    }

    private Object loop(Code.While loop, Object[] slots) {
        while (truth(loop.condition(), slots)) {
            machine.burn(1, loop.line());
            Object result = run(loop.body(), slots);
            if (result != null) {
                return result;
            }
        }
        return null;
    }

    private long number(Code.Value value, Object[] slots) {
        return (long) value(value, slots);
    }

    private boolean truth(Code.Value value, Object[] slots) {
        return (boolean) value(value, slots);
    }

    private String text(Code.Value value, Object[] slots) {
        return (String) value(value, slots);
    }

    private Object value(Code.Value value, Object[] slots) {
        return switch (value) {
            case Code.Constant(_, var constant) -> constant;
            case Code.Local(_, int slot) -> slots[slot];
            case Code.Compute(var how, var left, var right, int line) -> Machine.compute(how, number(left, slots), number(right, slots), line);
            case Code.Join(var left, var right, int line) -> machine.join(text(left, slots), text(right, slots), line);
            case Code.Compare(var how, var left, var right, int line) when left.type() == Type.TEXT ->
                machine.same(text(left, slots), text(right, slots), line) == (how == Code.Comparison.EQUAL);
            case Code.Compare(var how, var left, var right, _) -> compare(how, value(left, slots), value(right, slots));
            case Code.Both(boolean isAnd, var left, var right) -> truth(left, slots) == isAnd ? truth(right, slots) : !isAnd;
            case Code.Not(var inner) -> !truth(inner, slots);
            case Code.Length(var text) -> (long) text(text, slots).length();
            case Code.AsText(var number, int line) -> machine.asText(number(number, slots), line);
            case Code.Call(_, int function, var arguments, int line) -> call(function, arguments.stream().map(each -> value(each, slots)).toList(), line);
        };
    }

    private static boolean compare(Code.Comparison how, Object a, Object b) {
        return switch (how) {
            case EQUAL -> a.equals(b);
            case NOT_EQUAL -> !a.equals(b);
            case LESS -> (long) a < (long) b;
            case LESS_OR_EQUAL -> (long) a <= (long) b;
            case GREATER -> (long) a > (long) b;
            case GREATER_OR_EQUAL -> (long) a >= (long) b;
        };
    }
}
```

An interpreter does what the tree says. For `a + b`: compute the left side, compute the right side, add. It's slow, because every number gets packed into an object, and every step asks again what kind of step it is.

That's all right. This one isn't meant to be fast. It's meant to be **so simple that you can see that it's right**. In F3.4, it'll be the judge over the fast one.

## Step 3: fuel

```java
package kilnscript.core;

/** What a running script can use up, and everything it does that can go wrong. There's a new one for each run. */
public final class Machine {
    /** All the calls that are open at the same time, each with everything that's nested in it. */
    static final int MAX_DEPTH = 500;

    private long fuel;
    private int depth;

    public Machine(long fuel) {
        this.fuel = fuel;
    }

    public long fuel() {
        return fuel;
    }

    /**
     * One unit for each round of a loop and each call, and one for each character of a text
     * that is made or compared.
     */
    void burn(long units, int line) {
        fuel -= units;
        if (fuel < 0) {
            fuel = 0;
            throw new Stopped(Stopped.Why.OUT_OF_FUEL, line);
        }
    }

    void enter(int needed, int line) {
        burn(1, line);
        depth += needed;
        if (depth > MAX_DEPTH) {
            throw new Stopped(Stopped.Why.TOO_DEEP, line);
        }
    }

    void leave(int needed) {
        depth -= needed;
    }

    static long compute(Code.Arithmetic how, long a, long b, int line) {
        if (b == 0 && (how == Code.Arithmetic.DIVIDE || how == Code.Arithmetic.REMAINDER)) {
            throw new Stopped(Stopped.Why.DIVIDED_BY_ZERO, line);
        }
        try {
            return switch (how) {
                case ADD -> Math.addExact(a, b);
                case SUBTRACT -> Math.subtractExact(a, b);
                case MULTIPLY -> Math.multiplyExact(a, b);
                case DIVIDE -> Math.divideExact(a, b);
                case REMAINDER -> a % b;
            };
        } catch (ArithmeticException e) {
            throw new Stopped(Stopped.Why.TOO_LARGE, line);
        }
    }

    /** Pays first. Otherwise the memory would already be gone. */
    String join(String a, String b, int line) {
        burn((long) a.length() + b.length(), line);
        return a + b;
    }

    boolean same(String a, String b, int line) {
        burn(Math.min(a.length(), b.length()), line);
        return a.equals(b);
    }

    String asText(long number, int line) {
        burn(20, line);
        return Long.toString(number);
    }
}
```

Each run gets a tank. Each round of a loop and each call burns one unit. When the tank is empty, it's over. Fuel is better than a clock in two ways:

- **It's always the same.** With the same values, a script stops at the same place, on every computer, on every day. With a clock, it would work on your fast laptop and fail in the evening on the busy server.
- **It works for memory, too.** Look at `join`: a new text costs one unit for each character, and it's paid **before** the text is made. `s = s + s` doubles each time, so after 30 rounds it would be larger than your memory. With a million units, all texts that a script ever makes have a million characters together. We don't need a second limit.

Numbers don't wrap around silently. `addExact` and its siblings throw, and we turn that into a sentence with a line number. A discount that suddenly becomes negative nine trillion isn't a number, it's a story in the newspaper.

```java
void everyEvilFunctionIsStopped() throws Exception {
    String script = Files.readString(Path.of("scripts/evil.kiln"));
    assertEquals("line 2: this takes too long", stopped(script, "forever"));
    assertEquals("line 8: this takes too long", stopped(script, "memory"));
    assertEquals("line 13: too many functions call each other", stopped(script, "deep", 0L));
    assertEquals("line 17: too many functions call each other", stopped(script, "both", 0L));
    String brackets = "fn f(n: num) -> num { return " + "-".repeat(90) + "f(n); }";
    assertEquals("line 1: too many functions call each other", stopped(brackets, "f", 1L));
    assertEquals("line 22: the number gets too large", stopped(script, "large"));
    assertEquals("line 27: divided by zero", stopped(script, "zero", 0L));
}
```

## Two holes that I made

I was content at that point, and all tests were green. Then I asked for each thing a script can do: **is the price right?**

**Comparing was free.** `a == b` for two texts looks at every character. A round of a loop costs one unit, whatever happens in it. So:

```text
fn slow() -> num {
    let a = "x";
    while len(a) < 200000 { a = a + a; }
    let b = a + "";
    let n = 0;
    while true { if a == b { n = n + 1; } }
    return n;
}
```

This took 1.7 seconds, for the same million units that an empty loop uses up in a few milliseconds. A script could keep a processor busy a hundred times longer than intended. Now comparing burns the length of the shorter text (`Machine.same`), and it's over in 0.08 seconds.

**Not every call is the same size.** I allowed 200 calls inside each other. That's not much, and a stack has room for thousands. Then I wrote this one:

```text
fn f(n: num) -> num { return ------ … ------f(n); }
```

With 90 minus signs, each call needs 90 levels in the interpreter, and 200 calls need 18,000. The result was a `StackOverflowError`, from a script that keeps to all the limits. Two limits that are fine one by one had multiplied. So `enter` now takes the depth that the parser had written down, and there's a single budget for calls **times** nesting. How large may it be? I measured: at 3,000 it still broke on a normal thread with one megabyte of stack, and at 1,000 it broke with half a megabyte. So it's 500, and there's a reserve.

Both holes have the same cause. A limit counts one thing, and the attacker uses another. When you set a limit, ask what the **most expensive** thing is that somebody can do for one unit.

```text
$ mvn test
[INFO] Tests run: 11, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** What does `false && 1 / 0 == 1` give, and why is that not a detail?

:::answer
`false`. After a `false` on the left, the right side isn't computed. People rely on it: `n != 0 && 100 / n > 5`. So it's a part of the language, and every other way to run a script must do the same.
:::

**2.** Add a function `max(a, b)` that's built in. Which files change?

:::solution
Only the checker, if you're clever. A function that can be written in the language itself doesn't need anything new. Read a small script with `fn max(a: num, b: num) -> num { if a > b { return a; } return b; }` in front of each script, and it's there. Its line numbers have to be taken off again in the errors, though.

If it has to be fast, it becomes a new kind in `Code`. Then Java's compiler shows you every `switch` that has to know about it. That's what `sealed` is for.
:::

**3.** A host gives each script a million units. How do you find out if that's a good number?

:::answer
Measure both ends. How much do the real scripts burn? Take a hundred times that. And how long does the worst script take that you can think of, for the whole tank? That has to be less than what a visitor is willing to wait. If there's no number that satisfies both, some price is wrong.
:::

## The files

:::solution scripts/evil.kiln
```text
fn forever() -> num {
    while true { }
    return 0;
}

fn memory() -> num {
    let s = "xxxxxxxxxxxxxxxx";
    while true { s = s + s; }
    return len(s);
}

fn deep(n: num) -> num {
    return deep(n + 1);
}

fn both(n: num) -> num {
    return both(n - 1) + both(n - 1);
}

fn large() -> num {
    let n = 2;
    while true { n = n * n; }
    return n;
}

fn zero(n: num) -> num {
    return 1 / n;
}
```
:::

:::solution src/main/java/kilnscript/app/Main.java
```java
package kilnscript.app;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.IntStream;
import kilnscript.core.Checker;
import kilnscript.core.Code;
import kilnscript.core.Interpreter;
import kilnscript.core.Machine;
import kilnscript.core.ScriptError;
import kilnscript.core.Stopped;
import kilnscript.core.Type;

public class Main {
    private static final long FUEL = 1_000_000;

    public static void main(String[] args) throws IOException {
        if (args.length < 2) {
            System.err.println("usage: kilnscript SCRIPT FUNCTION [VALUE...]");
            System.exit(2);
        }
        String script = Files.readString(Path.of(args[0]));
        try {
            Code.Program program = Checker.check(script);
            int function = IntStream.range(0, program.functions().size()).filter(i -> program.functions().get(i).name().equals(args[1])).findFirst()
                    .orElseThrow(() -> new IllegalArgumentException("there's no function " + args[1]));
            List<Object> values = values(program.functions().get(function).parameters(), List.of(args).subList(2, args.length));
            Machine machine = new Machine(FUEL);
            System.out.println(new Interpreter(program, machine).call(function, values, 0));
            System.out.println("(" + (FUEL - machine.fuel()) + " units of fuel)");
        } catch (ScriptError e) {
            System.err.println(e.explain(script));
            System.exit(1);
        } catch (Stopped | IllegalArgumentException e) {
            System.err.println(e.getMessage());
            System.exit(1);
        }
    }

    private static List<Object> values(List<Type> types, List<String> words) {
        if (types.size() != words.size()) {
            throw new IllegalArgumentException("it takes " + types.size() + " values, not " + words.size());
        }
        List<Object> values = new ArrayList<>();
        for (int i = 0; i < types.size(); i++) {
            String word = words.get(i);
            values.add(switch (types.get(i)) {
                case NUM -> Long.valueOf(word);
                case BOOL -> Boolean.valueOf(word);
                case TEXT -> word;
            });
        }
        return values;
    }
}
```
:::

:::solution src/main/java/kilnscript/core/Checker.java
```java
package kilnscript.core;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Decides if a tree makes sense, and turns it into Code. Everything that can be known before running is checked here. */
public final class Checker {
    static final int MAX_SLOTS = 100;

    private final Map<String, Integer> numbers = new HashMap<>();
    private final List<Syntax.Function> functions;

    // These belong to the function that is being read.
    private final Map<String, Integer> visible = new HashMap<>();
    private final List<Type> slots = new ArrayList<>();
    private Type result = Type.NUM;

    private Checker(List<Syntax.Function> functions) {
        this.functions = functions;
    }

    public static Code.Program check(String script) throws ScriptError {
        List<Syntax.Function> functions = Parser.parse(script);
        Checker checker = new Checker(functions);
        for (Syntax.Function function : functions) {
            String name = function.at().text();
            if (List.of("len", "text").contains(name) || checker.numbers.putIfAbsent(name, checker.numbers.size()) != null) {
                throw new ScriptError(function.at(), "there's already a function " + name);
            }
        }
        List<Code.Function> done = new ArrayList<>();
        for (Syntax.Function function : functions) {
            done.add(checker.function(function));
        }
        return new Code.Program(List.copyOf(done));
    }

    private Code.Function function(Syntax.Function function) throws ScriptError {
        visible.clear();
        slots.clear();
        result = Type.of(function.result());
        for (Syntax.Parameter parameter : function.parameters()) {
            declare(parameter.at(), Type.of(parameter.type()));
        }
        List<Type> parameters = List.copyOf(slots);
        List<Code.Step> body = block(function.body());
        if (!alwaysReturns(body)) {
            throw new ScriptError(function.at(), "this function can end without a return");
        }
        return new Code.Function(function.at().text(), parameters, result, List.copyOf(slots), body, function.depth());
    }

    private int declare(Token name, Type type) throws ScriptError {
        if (visible.putIfAbsent(name.text(), slots.size()) != null) {
            throw new ScriptError(name, "there's already a " + name.text());
        }
        if (slots.size() == MAX_SLOTS) {
            throw new ScriptError(name, "a function has at most " + MAX_SLOTS + " variables");
        }
        slots.add(type);
        return slots.size() - 1;
    }

    /** What's declared in a block can't be seen after it. */
    private List<Code.Step> block(List<Syntax.Statement> statements) throws ScriptError {
        Map<String, Integer> outside = Map.copyOf(visible);
        List<Code.Step> steps = new ArrayList<>();
        for (Syntax.Statement statement : statements) {
            if (alwaysReturns(steps)) {
                throw new ScriptError(statement.at(), "nobody ever gets here");
            }
            steps.add(statement(statement));
        }
        visible.keySet().retainAll(outside.keySet());
        return List.copyOf(steps);
    }

    static boolean alwaysReturns(List<Code.Step> steps) {
        return !steps.isEmpty() && switch (steps.getLast()) {
            case Code.Return _ -> true;
            case Code.If(_, var then, var otherwise) -> alwaysReturns(then) && alwaysReturns(otherwise);
            default -> false;
        };
    }

    private Code.Step statement(Syntax.Statement statement) throws ScriptError {
        return switch (statement) {
            case Syntax.Let(Token name, var written) -> {
                Code.Value value = value(written);
                yield new Code.Store(declare(name, value.type()), value);
            }
            case Syntax.Assign(Token name, var written) -> {
                Code.Local target = local(name);
                yield new Code.Store(target.slot(), value(written, target.type()));
            }
            case Syntax.If(_, var condition, var then, var otherwise) ->
                new Code.If(value(condition, Type.BOOL), block(then), block(otherwise));
            case Syntax.While(Token at, var condition, var body) ->
                new Code.While(value(condition, Type.BOOL), block(body), at.line());
            case Syntax.Return(_, var written) -> new Code.Return(value(written, result));
            case Syntax.Do(_, var written) -> new Code.Do(value(written));
        };
    }

    private Code.Local local(Token name) throws ScriptError {
        Integer slot = visible.get(name.text());
        if (slot == null) {
            throw new ScriptError(name, "I don't know " + name.text());
        }
        return new Code.Local(slots.get(slot), slot);
    }

    private Code.Value value(Syntax.Expression expression, Type expected) throws ScriptError {
        Code.Value value = value(expression);
        if (value.type() != expected) {
            throw new ScriptError(expression.at(), "this should be a " + expected + ", but it's a " + value.type());
        }
        return value;
    }

    private Code.Value value(Syntax.Expression expression) throws ScriptError {
        return switch (expression) {
            case Syntax.Number(Token at) -> new Code.Constant(Type.NUM, Long.valueOf(at.text()));
            case Syntax.Text(Token at) -> new Code.Constant(Type.TEXT, at.text());
            case Syntax.Truth(Token at) -> new Code.Constant(Type.BOOL, at.is("true"));
            case Syntax.Name(Token at) -> local(at);
            case Syntax.Unary(Token at, var inner) when at.is("!") -> new Code.Not(value(inner, Type.BOOL));
            case Syntax.Unary(Token at, var inner) ->
                new Code.Compute(Code.Arithmetic.SUBTRACT, new Code.Constant(Type.NUM, 0L), value(inner, Type.NUM), at.line());
            case Syntax.Binary binary -> binary(binary);
            case Syntax.Call call -> call(call);
        };
    }

    private Code.Value binary(Syntax.Binary binary) throws ScriptError {
        Token at = binary.at();
        Code.Value left = value(binary.left());
        Code.Value right = value(binary.right(), left.type());
        Type type = left.type();
        return switch (at.text()) {
            case "&&", "||" -> new Code.Both(at.is("&&"), needs(Type.BOOL, left, at), right);
            case "==" -> new Code.Compare(Code.Comparison.EQUAL, left, right, at.line());
            case "!=" -> new Code.Compare(Code.Comparison.NOT_EQUAL, left, right, at.line());
            case "<" -> new Code.Compare(Code.Comparison.LESS, needs(Type.NUM, left, at), right, at.line());
            case "<=" -> new Code.Compare(Code.Comparison.LESS_OR_EQUAL, needs(Type.NUM, left, at), right, at.line());
            case ">" -> new Code.Compare(Code.Comparison.GREATER, needs(Type.NUM, left, at), right, at.line());
            case ">=" -> new Code.Compare(Code.Comparison.GREATER_OR_EQUAL, needs(Type.NUM, left, at), right, at.line());
            case "+" -> type == Type.TEXT ? new Code.Join(left, right, at.line())
                    : new Code.Compute(Code.Arithmetic.ADD, needs(Type.NUM, left, at), right, at.line());
            case "-" -> new Code.Compute(Code.Arithmetic.SUBTRACT, needs(Type.NUM, left, at), right, at.line());
            case "*" -> new Code.Compute(Code.Arithmetic.MULTIPLY, needs(Type.NUM, left, at), right, at.line());
            case "/" -> new Code.Compute(Code.Arithmetic.DIVIDE, needs(Type.NUM, left, at), right, at.line());
            case "%" -> new Code.Compute(Code.Arithmetic.REMAINDER, needs(Type.NUM, left, at), right, at.line());
            default -> throw new IllegalStateException("the parser knows a sign that I don't: " + at);
        };
    }

    private static Code.Value needs(Type type, Code.Value value, Token sign) throws ScriptError {
        if (value.type() != type) {
            throw new ScriptError(sign, "'" + sign.text() + "' doesn't work with a " + value.type());
        }
        return value;
    }

    private Code.Value call(Syntax.Call call) throws ScriptError {
        Token name = call.at();
        switch (name.text()) {
            case "len" -> {
                return new Code.Length(arguments(call, List.of(Type.TEXT)).getFirst());
            }
            case "text" -> {
                return new Code.AsText(arguments(call, List.of(Type.NUM)).getFirst(), name.line());
            }
            default -> {
                Integer number = numbers.get(name.text());
                if (number == null) {
                    throw new ScriptError(name, "I don't know a function " + name.text());
                }
                List<Type> wanted = new ArrayList<>();
                for (Syntax.Parameter parameter : functions.get(number).parameters()) {
                    wanted.add(Type.of(parameter.type()));
                }
                return new Code.Call(Type.of(functions.get(number).result()), number, arguments(call, wanted), name.line());
            }
        }
    }

    private List<Code.Value> arguments(Syntax.Call call, List<Type> wanted) throws ScriptError {
        if (call.arguments().size() != wanted.size()) {
            throw new ScriptError(call.at(), call.at().text() + " takes " + wanted.size() + " values, not " + call.arguments().size());
        }
        List<Code.Value> values = new ArrayList<>();
        for (int i = 0; i < wanted.size(); i++) {
            values.add(value(call.arguments().get(i), wanted.get(i)));
        }
        return List.copyOf(values);
    }
}
```
:::

:::solution src/main/java/kilnscript/core/Code.java
```java
package kilnscript.core;

import java.util.List;

/**
 * A script that makes sense. There are no names left to look up and no types that could be wrong,
 * so whoever runs or translates it has nothing to check.
 */
public sealed interface Code {
    sealed interface Value extends Code {
        Type type();
    }

    record Constant(Type type, Object value) implements Value {}

    /** A parameter or a variable, by its number. */
    record Local(Type type, int slot) implements Value {}

    enum Arithmetic { ADD, SUBTRACT, MULTIPLY, DIVIDE, REMAINDER }

    record Compute(Arithmetic how, Value left, Value right, int line) implements Value {
        @Override
        public Type type() {
            return Type.NUM;
        }
    }

    /** Puts two texts together. */
    record Join(Value left, Value right, int line) implements Value {
        @Override
        public Type type() {
            return Type.TEXT;
        }
    }

    enum Comparison { EQUAL, NOT_EQUAL, LESS, LESS_OR_EQUAL, GREATER, GREATER_OR_EQUAL }

    record Compare(Comparison how, Value left, Value right, int line) implements Value {
        @Override
        public Type type() {
            return Type.BOOL;
        }
    }

    /** "and" stops at the first false, "or" at the first true. */
    record Both(boolean isAnd, Value left, Value right) implements Value {
        @Override
        public Type type() {
            return Type.BOOL;
        }
    }

    record Not(Value value) implements Value {
        @Override
        public Type type() {
            return Type.BOOL;
        }
    }

    record Length(Value text) implements Value {
        @Override
        public Type type() {
            return Type.NUM;
        }
    }

    record AsText(Value number, int line) implements Value {
        @Override
        public Type type() {
            return Type.TEXT;
        }
    }

    record Call(Type type, int function, List<Value> arguments, int line) implements Value {}

    sealed interface Step extends Code {}

    record Store(int slot, Value value) implements Step {}

    record If(Value condition, List<Step> then, List<Step> otherwise) implements Step {}

    record While(Value condition, List<Step> body, int line) implements Step {}

    record Return(Value value) implements Step {}

    record Do(Value value) implements Step {}

    /** The first slots are the parameters. The depth says how much of our stack a call can need. */
    record Function(String name, List<Type> parameters, Type result, List<Type> slots, List<Step> body, int depth) implements Code {}

    record Program(List<Function> functions) implements Code {}
}
```
:::

:::solution src/main/java/kilnscript/core/Interpreter.java
```java
package kilnscript.core;

import java.util.List;

/** Runs Code by walking through the tree. Slow, and so simple that you can see that it's right. */
public final class Interpreter {
    private final Code.Program program;
    private final Machine machine;

    public Interpreter(Code.Program program, Machine machine) {
        this.program = program;
        this.machine = machine;
    }

    public Object call(int function, List<Object> arguments, int line) {
        Code.Function code = program.functions().get(function);
        machine.enter(code.depth(), line);
        Object[] slots = new Object[code.slots().size()];
        for (int i = 0; i < arguments.size(); i++) {
            slots[i] = arguments.get(i);
        }
        Object result = run(code.body(), slots);
        machine.leave(code.depth());
        return result;
    }

    /** The result of the function if one of the steps was a return, and otherwise null. */
    private Object run(List<Code.Step> steps, Object[] slots) {
        for (Code.Step step : steps) {
            Object result = switch (step) {
                case Code.Store(int slot, var value) -> {
                    slots[slot] = value(value, slots);
                    yield null;
                }
                case Code.If(var condition, var then, var otherwise) -> run(truth(condition, slots) ? then : otherwise, slots);
                case Code.While loop -> loop(loop, slots);
                case Code.Return(var value) -> value(value, slots);
                case Code.Do(var value) -> {
                    value(value, slots);
                    yield null;
                }
            };
            if (result != null) {
                return result;
            }
        }
        return null;
    }

    private Object loop(Code.While loop, Object[] slots) {
        while (truth(loop.condition(), slots)) {
            machine.burn(1, loop.line());
            Object result = run(loop.body(), slots);
            if (result != null) {
                return result;
            }
        }
        return null;
    }

    private long number(Code.Value value, Object[] slots) {
        return (long) value(value, slots);
    }

    private boolean truth(Code.Value value, Object[] slots) {
        return (boolean) value(value, slots);
    }

    private String text(Code.Value value, Object[] slots) {
        return (String) value(value, slots);
    }

    private Object value(Code.Value value, Object[] slots) {
        return switch (value) {
            case Code.Constant(_, var constant) -> constant;
            case Code.Local(_, int slot) -> slots[slot];
            case Code.Compute(var how, var left, var right, int line) -> Machine.compute(how, number(left, slots), number(right, slots), line);
            case Code.Join(var left, var right, int line) -> machine.join(text(left, slots), text(right, slots), line);
            case Code.Compare(var how, var left, var right, int line) when left.type() == Type.TEXT ->
                machine.same(text(left, slots), text(right, slots), line) == (how == Code.Comparison.EQUAL);
            case Code.Compare(var how, var left, var right, _) -> compare(how, value(left, slots), value(right, slots));
            case Code.Both(boolean isAnd, var left, var right) -> truth(left, slots) == isAnd ? truth(right, slots) : !isAnd;
            case Code.Not(var inner) -> !truth(inner, slots);
            case Code.Length(var text) -> (long) text(text, slots).length();
            case Code.AsText(var number, int line) -> machine.asText(number(number, slots), line);
            case Code.Call(_, int function, var arguments, int line) -> call(function, arguments.stream().map(each -> value(each, slots)).toList(), line);
        };
    }

    private static boolean compare(Code.Comparison how, Object a, Object b) {
        return switch (how) {
            case EQUAL -> a.equals(b);
            case NOT_EQUAL -> !a.equals(b);
            case LESS -> (long) a < (long) b;
            case LESS_OR_EQUAL -> (long) a <= (long) b;
            case GREATER -> (long) a > (long) b;
            case GREATER_OR_EQUAL -> (long) a >= (long) b;
        };
    }
}
```
:::

:::solution src/main/java/kilnscript/core/Machine.java
```java
package kilnscript.core;

/** What a running script can use up, and everything it does that can go wrong. There's a new one for each run. */
public final class Machine {
    /** All the calls that are open at the same time, each with everything that's nested in it. */
    static final int MAX_DEPTH = 500;

    private long fuel;
    private int depth;

    public Machine(long fuel) {
        this.fuel = fuel;
    }

    public long fuel() {
        return fuel;
    }

    /**
     * One unit for each round of a loop and each call, and one for each character of a text
     * that is made or compared.
     */
    void burn(long units, int line) {
        fuel -= units;
        if (fuel < 0) {
            fuel = 0;
            throw new Stopped(Stopped.Why.OUT_OF_FUEL, line);
        }
    }

    void enter(int needed, int line) {
        burn(1, line);
        depth += needed;
        if (depth > MAX_DEPTH) {
            throw new Stopped(Stopped.Why.TOO_DEEP, line);
        }
    }

    void leave(int needed) {
        depth -= needed;
    }

    static long compute(Code.Arithmetic how, long a, long b, int line) {
        if (b == 0 && (how == Code.Arithmetic.DIVIDE || how == Code.Arithmetic.REMAINDER)) {
            throw new Stopped(Stopped.Why.DIVIDED_BY_ZERO, line);
        }
        try {
            return switch (how) {
                case ADD -> Math.addExact(a, b);
                case SUBTRACT -> Math.subtractExact(a, b);
                case MULTIPLY -> Math.multiplyExact(a, b);
                case DIVIDE -> Math.divideExact(a, b);
                case REMAINDER -> a % b;
            };
        } catch (ArithmeticException e) {
            throw new Stopped(Stopped.Why.TOO_LARGE, line);
        }
    }

    /** Pays first. Otherwise the memory would already be gone. */
    String join(String a, String b, int line) {
        burn((long) a.length() + b.length(), line);
        return a + b;
    }

    boolean same(String a, String b, int line) {
        burn(Math.min(a.length(), b.length()), line);
        return a.equals(b);
    }

    String asText(long number, int line) {
        burn(20, line);
        return Long.toString(number);
    }
}
```
:::

:::solution src/main/java/kilnscript/core/Stopped.java
```java
package kilnscript.core;

/** A script had to stop while it ran. */
public final class Stopped extends RuntimeException {
    private static final long serialVersionUID = 1;

    public enum Why {
        OUT_OF_FUEL("this takes too long"), TOO_DEEP("too many functions call each other"),
        TOO_LARGE("the number gets too large"), DIVIDED_BY_ZERO("divided by zero");

        private final String text;

        Why(String text) {
            this.text = text;
        }
    }

    private final Why why;
    private final int line;

    Stopped(Why why, int line) {
        super("line " + line + ": " + why.text);
        this.why = why;
        this.line = line;
    }

    public Why why() {
        return why;
    }

    public int line() {
        return line;
    }
}
```
:::

:::solution src/main/java/kilnscript/core/Type.java
```java
package kilnscript.core;

import java.util.Arrays;
import java.util.Locale;

/** Every value is one of these. In Java, they're a long, a boolean and a String. */
public enum Type {
    NUM(long.class), BOOL(boolean.class), TEXT(String.class);

    final Class<?> java;

    Type(Class<?> java) {
        this.java = java;
    }

    static Type of(Token name) throws ScriptError {
        return Arrays.stream(values()).filter(type -> type.toString().equals(name.text())).findFirst()
                .orElseThrow(() -> new ScriptError(name, "a type is num, bool or text"));
    }

    @Override
    public String toString() {
        return name().toLowerCase(Locale.ROOT);
    }
}
```
:::

:::solution src/test/java/kilnscript/InterpreterTest.java
```java
package kilnscript;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.stream.IntStream;
import kilnscript.core.Checker;
import kilnscript.core.Code;
import kilnscript.core.Interpreter;
import kilnscript.core.Machine;
import kilnscript.core.ScriptError;
import kilnscript.core.Stopped;
import org.junit.jupiter.api.Test;

class InterpreterTest {
    static final long FUEL = 100_000;

    static Object run(String script, String name, Object... arguments) throws ScriptError {
        Code.Program program = Checker.check(script);
        List<String> names = program.functions().stream().map(Code.Function::name).toList();
        return new Interpreter(program, new Machine(FUEL)).call(names.indexOf(name), List.of(arguments), 0);
    }

    static Object value(String type, String expression) throws ScriptError {
        return run("fn f() -> " + type + " { return " + expression + "; }", "f");
    }

    static String refused(String script) {
        return assertThrows(ScriptError.class, () -> Checker.check(script), script).getMessage();
    }

    @Test
    void aRealScript() throws Exception {
        String script = Files.readString(Path.of("scripts/delivery.kiln"));
        assertEquals(390L, run(script, "delivery", 1_000L, 500L, false));
        assertEquals(390L + 2 * 150, run(script, "delivery", 1_000L, 2_500L, true));
        assertEquals(0L, run(script, "delivery", 2_000L, 2_500L, true));
        assertEquals("Welcome back, Ada!", run(script, "greeting", "Ada", true));
    }

    @Test
    void valuesAndSigns() throws ScriptError {
        assertEquals(-7L, value("num", "3 - 5 * 2"));
        assertEquals(-3L, value("num", "-7 / 2"));
        assertEquals(-1L, value("num", "-7 % 2"));
        assertEquals("n = 42", value("text", "\"n = \" + text(6 * 7)"));
        assertEquals(true, value("bool", "false && 1 / 0 == 1 || len(\"abc\") == 3"));
        assertEquals(true, value("bool", "\"a\" + \"b\" == \"ab\""));
    }

    @Test
    void whatMakesNoSenseIsRefusedBeforeItRuns() {
        assertEquals("'&&' doesn't work with a num", refused("fn f() -> bool { return 1 && 2; }"));
        assertEquals("this should be a num, but it's a text", refused("fn f() -> num { return 1 + \"1\"; }"));
        assertEquals("this function can end without a return", refused("fn f(a: bool) -> num { if a { return 1; } }"));
        assertEquals("nobody ever gets here", refused("fn f() -> num { return 1; return 2; }"));
        assertEquals("I don't know b", refused("fn f() -> num { if true { let b = 1; } return b; }"));
        assertEquals("there's already a a", refused("fn f(a: num) -> num { let a = 2; return a; }"));
        assertEquals("f takes 1 values, not 0", refused("fn f(a: num) -> num { return f(); }"));
        refused("fn f() -> num { return 1; } fn f() -> num { return 2; }");
        refused("fn len() -> num { return 1; }");
        refused("fn f() -> num { " + IntStream.range(0, 101).mapToObj(i -> "let a" + i + " = 1; ").reduce("", String::concat) + "return 1; }");
    }

    @Test
    void everyEvilFunctionIsStopped() throws Exception {
        String script = Files.readString(Path.of("scripts/evil.kiln"));
        assertEquals("line 2: this takes too long", stopped(script, "forever"));
        assertEquals("line 8: this takes too long", stopped(script, "memory"));
        assertEquals("line 13: too many functions call each other", stopped(script, "deep", 0L));
        assertEquals("line 17: too many functions call each other", stopped(script, "both", 0L));
        String brackets = "fn f(n: num) -> num { return " + "-".repeat(90) + "f(n); }";
        assertEquals("line 1: too many functions call each other", stopped(brackets, "f", 1L));
        assertEquals("line 22: the number gets too large", stopped(script, "large"));
        assertEquals("line 27: divided by zero", stopped(script, "zero", 0L));
    }

    /** A round of a loop costs one unit. What it does in that round may cost much more. */
    @Test
    void comparingLongTextsIsNotFree() {
        assertEquals("line 5: this takes too long", stopped("""
                fn f() -> num {
                    let a = "x";
                    while len(a) < 20000 { a = a + a; }
                    let b = a + "";
                    while a == b { }
                    return 0;
                }
                """, "f"));
        assertThrows(Stopped.class, () -> run("fn f(a: text) -> bool { return a == a + \"\"; }", "f", "x".repeat(60_000)));
    }

    static String stopped(String script, String name, Object... arguments) {
        long start = System.nanoTime();
        String message = assertThrows(Stopped.class, () -> run(script, name, arguments)).getMessage();
        assertTrue(System.nanoTime() - start < 2_000_000_000L);
        return message;
    }

    @Test
    void theSmallestNumber() throws ScriptError {
        String smallest = "(-999999999999999999 * 9 - 223372036854775817)";
        assertEquals(Long.MIN_VALUE, value("num", smallest));
        assertThrows(Stopped.class, () -> value("num", smallest + " / -1"));
        assertThrows(Stopped.class, () -> value("num", "-" + smallest));
        assertEquals(0L, value("num", smallest + " % -1"));
    }
}
```
:::

## Self-check

**Q1.** Why can't another thread simply stop a script that never ends?

:::answer
Java has no way to do it by force any more. `interrupt()` only asks, and code that computes doesn't listen. The script has to check by itself, and that's what burning fuel does.
:::

**Q2.** What's the advantage of fuel over a limit in seconds?

:::answer
It gives the same result every time. How far a script gets doesn't depend on the computer or on what else is running.
:::

**Q3.** What did the checker gain by building a second kind of tree?

:::answer
In that tree, nothing can be wrong. Whoever gets one doesn't have to check names or types again, and can't forget to.
:::

## Checkpoint

It's right, and it's slow. Next, scripts become [real Java classes](/tracks/java-full-scale/f3-3-compiler), byte by byte.
