---
title: "F3.5: Doors in the cage"
group: "Level 3: Engine (kilnscript)"
summary: Give scripts exactly the powers you choose, prove on the finished classes that they have no others, and run them for years without filling the memory.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

A script that does something in the world, through a gate that you've opened:

```text
fn remind(name: text, days: num) -> bool {
    if days < 0 {
        return say(name + ", this is " + text(-days) + " days late.");
    }
    while days > 0 {
        say(text(days) + "...");
        days = days - 1;
    }
    return say("Today, " + name + "!");
}
```

```text
$ java -jar target/kilnscript-1.0.0.jar reminder.kiln remind Ada 3
> 3...
> 2...
> 1...
> Today, Ada!
true
(497 units of fuel)
```

## What you'll learn

- Opening a program for scripts without opening it for everything
- Proving a promise on the result, and not on the plan
- Classes that go away when nobody needs them
- Putting the language into a program of your own

## Break it: a convenient little trick

How does a script get the name of the user? Many programs allow something like `{user.name}`, and look up the method with reflection. It's convenient, because every new field works by itself:

```java
import java.lang.reflect.Method;
import java.util.regex.*;

record User(String name, String city) {}

// {user.name} calls name() on the user. A convenient little trick with reflection.
String fill(String template, Object user) throws ReflectiveOperationException {
    Matcher field = Pattern.compile("\\{user((\\.\\w+)+)}").matcher(template);
    StringBuilder out = new StringBuilder();
    while (field.find()) {
        Object value = user;
        for (String step : field.group(1).substring(1).split("\\.")) {
            Method method = value.getClass().getMethod(step);
            method.trySetAccessible();
            value = method.invoke(value);
        }
        field.appendReplacement(out, Matcher.quoteReplacement(value.toString()));
    }
    return field.appendTail(out).toString();
}

void main() throws Exception {
    User ada = new User("Ada", "London");
    IO.println(fill("Hello {user.name}, how is {user.city}?", ada));
    IO.println(fill("Hello {user.getClass.getClassLoader.getParent.getName}", ada));
    IO.println(fill("Hello {user.getClass.getProtectionDomain.getCodeSource.getLocation}", ada));
}
```

```text
$ java NaiveTemplate.java
Hello Ada, how is London?
Hello app
Hello file:/home/ada/shop/NaiveTemplate.java
```

The first line is what we wanted. The others are what we got. Every object in Java has `getClass()`, and from there you can walk to the class loader, to the files of the program, and on. With arguments for the methods, you'd get to `Runtime.exec`. The hole called Spring4Shell in 2022 started at this very place, with `class.` in the name of a form field.

The mistake isn't a missing check. The mistake is the direction: **everything is open, until somebody closes it.** We turn it around.

## Step 1: gates

```java
package kilnscript.core;

import java.util.List;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;

/** Everything from the outside world that a script may use. What isn't in here doesn't exist for it. */
public final class Host {
    public static final Host NOTHING = new Host(List.of());

    /** One gate: a function that's written in Java, with its price in fuel. The action gets values of exactly these types. */
    public record Gate(String name, List<Type> parameters, Type result, int price, Function<List<Object>, Object> action) {
        public Gate {
            if (!name.matches("[a-z][a-z0-9_]{0,29}") || price < 1) {
                throw new IllegalArgumentException("a gate needs a simple name and a price");
            }
            parameters = List.copyOf(parameters);
        }
    }

    private final List<Gate> gates;

    private Host(List<Gate> gates) {
        this.gates = gates;
    }

    public static Host of(Gate... gates) {
        Set<String> names = List.of(gates).stream().map(Gate::name).collect(Collectors.toSet());
        if (names.size() != gates.length) {
            throw new IllegalArgumentException("two gates have the same name");
        }
        return new Host(List.of(gates));
    }

    List<Gate> gates() {
        return gates;
    }

    int find(String name) {
        return gates.stream().map(Gate::name).toList().indexOf(name);
    }
}
```

A script can call the gates that you've written, and there's nothing else. No objects get in, only numbers, texts, `true` and `false`. A number has no `getClass()`.

What's behind the gate is ordinary Java, and it can do everything. So the gate is where you have to think:

```java
Host shop = Host.of(
        new Host.Gate("stock", List.of(Type.TEXT), Type.NUM, 1_000,
                values -> warehouse.count((String) values.getFirst())));
```

A gate `read_file(name: text)` would be a hole as big as a barn. `stock(item: text)` answers one question. Make gates small, and treat what comes in as what it is: text from a stranger.

## Step 2: asking has a price

```java
/** The price first. Then the answer, which has to have the type that was promised, and is paid for by its length. */
Object ask(int number, Object[] arguments, int line) {
    Host.Gate gate = host.gates().get(number);
    burn(gate.price(), line);
    Object answer = gate.action().apply(List.of(arguments));
    if (!gate.result().fits(answer)) {
        throw new IllegalStateException("the gate " + gate.name() + " has to give a " + gate.result());
    }
    if (answer instanceof String text) {
        burn(text.length(), line);
    }
    return answer;
}
```

- **Each gate has a price.** A question to a database costs a thousand times more than an addition. Without a price, a script could ask a million times with a million units. That's the hole from F3.2 again, only much bigger.
- **The length of the answer is paid as well**, because a text takes up memory.
- **The type of the answer is checked.** The author of a gate can make mistakes, and `42` in Java is an `Integer` and not a `Long`. We want to hear about it here, with the name of the gate, and not three steps later.

And look at `connect` in the same class. A gate is only a number for the compiled code: "gate 2". If somebody ran a script with a machine that has other gates, number 2 could be a different one. So the script brings its own gates to every run. Nobody can mix them up.

## Step 3: look at the result

Here's our promise: a script can't do more than its gates allow. We've built the compiler that way. But you know from F1.2 how to check such a thing properly. Don't look at the plan. **Look at the finished classes:**

```java
/** Everything that a compiled script may call, for ever. A new line here needs a good reason. */
private static final Set<String> ALLOWED = Set.of(
        "kilnscript/core/Machine.add", "kilnscript/core/Machine.subtract", "kilnscript/core/Machine.multiply",
        "kilnscript/core/Machine.divide", "kilnscript/core/Machine.remainder", "kilnscript/core/Machine.join",
        "kilnscript/core/Machine.same", "kilnscript/core/Machine.asText", "kilnscript/core/Machine.burn",
        "kilnscript/core/Machine.enter", "kilnscript/core/Machine.leave", "kilnscript/core/Machine.ask",
        "java/lang/String.length", "java/lang/Long.valueOf", "java/lang/Long.longValue",
        "java/lang/Boolean.valueOf", "java/lang/Boolean.booleanValue");

private static void collect(byte[] bytes, Set<String> calls) {
    for (MethodModel method : ClassFile.of().parse(bytes).methods()) {
        for (CodeElement element : method.code().orElseThrow()) {
            if (element instanceof InvokeInstruction call) {
                ClassEntry owner = call.owner();
                if (!owner.asInternalName().equals("kilnscript/core/Compiled")) {
                    calls.add(owner.asInternalName() + "." + call.name().stringValue());
                }
            }
            assertFalse(element instanceof FieldInstruction || element instanceof InvokeDynamicInstruction, element.toString());
        }
    }
}
```

```java
void noScriptCallsAnythingElse() throws ScriptError {
    Set<String> calls = new TreeSet<>();
    for (long seed = 0; seed < 5_000; seed++) {
        String source = ScriptMaker.write(seed, HOST.gates().toArray(Host.Gate[]::new));
        Compiler.compile(Checker.check(source, HOST)).ifPresent(bytes -> collect(bytes, calls));
    }
    assertEquals(new TreeSet<>(ALLOWED), calls);
}
```

5,000 random scripts are compiled, and the test collects every single call in all of them. 17 methods, and that's the whole world of a script. No fields, no lambdas, nothing.

The comparison demands that both lists are **equal**, and not only that nothing else was called. That was a lucky decision. The test failed on its first run: `Boolean.booleanValue` was never called, because I had no gate that returns a `bool`. So a part of the compiler had never been looked at, and with a mere "nothing else" I'd never have known.

Now let's hear what emberscope from level 1 says about our jar:

```text
$ emberscope check target/kilnscript-1.0.0.jar
kilnscript-1.0.0.jar
  LOAD            1  loads classes that aren't in the jar
                     such as kilnscript.core.Script.load
  FILES           1  reads or writes files
                     such as kilnscript.app.Main.main
  REFLECTION      1  calls methods by name, so a scanner can't see which
                     such as kilnscript.core.Script.call
```

It's right in all three cases. `LOAD` is the most dangerous thing on the list: we make classes and load them. There's exactly one place for that, `Script.load`, and it only takes bytes that our own compiler has just made. If you ever feel like storing compiled scripts on disk to save time, think of this line. Whoever can write to that folder would own your program.

## Step 4: for years

Rules change. Somebody edits one, and we compile it again. What becomes of the old class?

```java
import java.lang.classfile.ClassFile;
import java.lang.constant.*;
import java.lang.invoke.MethodHandles;
import java.lang.management.*;

byte[] empty(String name) {
    return ClassFile.of().build(ClassDesc.of(name), type -> { });
}

// 100,000 times, somebody changes a script, and we forget the old one. Where are the classes?
void main(String[] args) throws Exception {
    MethodHandles.Lookup lookup = MethodHandles.lookup();
    for (int i = 0; i < 100_000; i++) {
        if (args.length > 0) {
            lookup.defineHiddenClass(empty("Script"), true);
        } else {
            lookup.defineClass(empty("Script" + i));
        }
    }
    System.gc();
    long used = ManagementFactory.getMemoryPoolMXBeans().stream().filter(pool -> pool.getName().contains("Metaspace"))
            .mapToLong(pool -> pool.getUsage().getUsed()).sum();
    IO.println((args.length > 0 ? "hidden classes: " : "normal classes: ")
            + ManagementFactory.getClassLoadingMXBean().getLoadedClassCount() + " loaded, " + used / 1_000_000 + " MB");
}
```

```text
$ java Classes.java && java Classes.java hidden
normal classes: 102727 loaded, 88 MB
hidden classes: 2727 loaded, 10 MB
```

A normal class stays as long as its class loader, and for us, that's as long as the program runs. A hidden class goes when nobody uses it any more. That's the second reason for `defineHiddenClass`. A test makes sure that it stays this way: it compiles 500 scripts, forgets them and counts how many classes Java has unloaded.

If you keep compiled scripts in a map, you hold on to them by yourself. Give that map a limit. You know the rule by now.

## Step 5: put it to work

```java
Script rule = Script.compile(source, shop);          // once, when the rule is saved
...
Object price = rule.call("delivery", 100_000, total, weight, member);
```

- **Compile when it's saved**, and not when it's needed. Then the author sees the `ScriptError` with its little arrow, and not your customer.
- **One `Script` for all threads.** It never changes, and everything that does is in the `Machine`, which is new for each run. `oneScriptForManyThreads` tests that with eight threads.
- **Decide what happens when a rule stops.** A `Stopped` in the price for delivery: is it free, or do you take the normal price? That's a question for the shop and not for the language. But there has to be an answer.

```text
$ mvn test
[INFO] Tests run: 20, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## What you have now

A language in 1,500 lines. It reads, checks, runs and compiles. People you've never met can write programs for it, and you can run them inside yours.

| The usual way | What went wrong | kilnscript |
|---|---|---|
| run rules as Java | prints the password of the database | a language without a word for it |
| nested brackets | `StackOverflowError` | one limit for all directions |
| stop the thread | can't be stopped | fuel, the same on every computer |
| translate to Java source | `\u0022` ends the text | classes without source |
| a few examples | four of seven mistakes unnoticed | 10,000 scripts and a judge |
| reflection | a way to everything | gates with a price |

Let's be honest about the limits, too. This cage is made of our code and of Java. If there's a hole in Java itself, or in one of your gates, the script is out. For scripts from people who really mean harm, put the whole thing into a process of its own, with as few rights as the service in [F2.5](/tracks/java-full-scale/f2-5-for-weeks). Two walls are better than one, because it takes two mistakes to get through.

## Practice

**1.** Write a gate `random(limit: num) -> num`. What do you have to think about?

:::solution
```java
new Host.Gate("random", List.of(Type.NUM), Type.NUM, 10, values -> {
    long limit = (long) values.getFirst();
    return limit < 1 ? 0L : ThreadLocalRandom.current().nextLong(limit);
})
```

A limit of zero or less must not throw an exception, since a stranger can send it. If the numbers decide about anything of value, take `SecureRandom`. And be aware that scripts no longer give the same result every time. The twins couldn't be compared any more. For tests, make a gate with a fixed seed.
:::

**2.** What happens if the code behind a gate throws an exception?

:::answer
It goes through the script and out to whoever called `call`. The script can't catch it, because the language has no word for that. That's good: the author of the script never sees the message, which may contain names of files or tables. Your program sees it and can log it.
:::

**3.** Let flamewarden from level 2 decide with a script who may sign in from where. Which gates would you give it, and which not?

:::answer
For example `hour() -> num`, `is_known_device() -> bool` and `country() -> text`, all of them about **this** sign-in. No gate that takes a name and tells something about another user. And if the script stops, the answer has to be no: fail closed.
:::

## The files

:::solution scripts/reminder.kiln
```text
fn remind(name: text, days: num) -> bool {
    if days < 0 {
        return say(name + ", this is " + text(-days) + " days late.");
    }
    while days > 0 {
        say(text(days) + "...");
        days = days - 1;
    }
    return say("Today, " + name + "!");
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
import kilnscript.core.Host;
import kilnscript.core.Machine;
import kilnscript.core.Script;
import kilnscript.core.ScriptError;
import kilnscript.core.Stopped;
import kilnscript.core.Type;

public class Main {
    private static final long FUEL = 1_000_000;

    /** The only thing that a script can do to the outside: say something. */
    private static final Host HOST = Host.of(new Host.Gate("say", List.of(Type.TEXT), Type.BOOL, 100, values -> {
        System.out.println("> " + values.getFirst().toString().replaceAll("\\p{Cntrl}", "?"));
        return true;
    }));

    public static void main(String[] args) throws IOException {
        if (args.length < 2) {
            System.err.println("usage: kilnscript SCRIPT FUNCTION [VALUE...]");
            System.exit(2);
        }
        String script = Files.readString(Path.of(args[0]));
        try {
            Script ready = Script.compile(script, HOST);
            List<Object> values = values(ready.parameters(args[1]), List.of(args).subList(2, args.length));
            Machine machine = new Machine(FUEL);
            System.out.println(ready.call(args[1], machine, values.toArray()));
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
    private final Host host;

    // These belong to the function that is being read.
    private final Map<String, Integer> visible = new HashMap<>();
    private final List<Type> slots = new ArrayList<>();
    private Type result = Type.NUM;

    private Checker(List<Syntax.Function> functions, Host host) {
        this.functions = functions;
        this.host = host;
    }

    public static Code.Program check(String script, Host host) throws ScriptError {
        List<Syntax.Function> functions = Parser.parse(script);
        Checker checker = new Checker(functions, host);
        for (Syntax.Function function : functions) {
            String name = function.at().text();
            if (List.of("len", "text").contains(name) || host.find(name) >= 0 || checker.numbers.putIfAbsent(name, checker.numbers.size()) != null) {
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
                int gate = host.find(name.text());
                if (gate >= 0) {
                    Host.Gate called = host.gates().get(gate);
                    return new Code.Ask(called.result(), gate, arguments(call, called.parameters()), name.line());
                }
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

    /** Goes through a gate of the host, by its number. */
    record Ask(Type type, int gate, List<Value> arguments, int line) implements Value {}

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

:::solution src/main/java/kilnscript/core/Compiler.java
```java
package kilnscript.core;

import java.lang.classfile.ClassFile;
import java.lang.classfile.CodeBuilder;
import java.lang.classfile.Label;
import java.lang.classfile.Opcode;
import java.lang.classfile.TypeKind;
import java.lang.constant.ClassDesc;
import java.lang.constant.ConstantDescs;
import java.lang.constant.MethodTypeDesc;
import java.util.List;
import java.util.Locale;
import java.util.Optional;

/** Translates Code into a Java class. Each function becomes a static method, with the Machine as its first parameter. */
final class Compiler {
    private static final ClassDesc SELF = ClassDesc.of("kilnscript.core.Compiled");
    private static final ClassDesc MACHINE = describe(Machine.class);
    private static final ClassDesc STRING = ConstantDescs.CD_String;
    private static final ClassDesc INT = ConstantDescs.CD_int;
    private static final ClassDesc LONG = ConstantDescs.CD_long;
    private static final ClassDesc VOID = ConstantDescs.CD_void;

    private final Code.Program program;
    private final CodeBuilder out;
    private final int[] places;

    private Compiler(Code.Program program, Code.Function function, CodeBuilder out) {
        this.program = program;
        this.out = out;
        places = new int[function.slots().size()];
        int next = 1;                               // the Machine is at 0
        for (int i = 0; i < places.length; i++) {
            places[i] = next;
            next += kind(function.slots().get(i)).slotSize();
        }
    }

    /** Empty if a function gets longer than the 65,535 bytes that Java allows. Then the judge has to do the work. */
    static Optional<byte[]> compile(Code.Program program) {
        try {
            return Optional.of(translate(program));
        } catch (IllegalArgumentException e) {
            return Optional.empty();
        }
    }

    private static byte[] translate(Code.Program program) {
        return ClassFile.of().build(SELF, type -> {
            type.withFlags(ClassFile.ACC_FINAL | ClassFile.ACC_SUPER);
            for (int i = 0; i < program.functions().size(); i++) {
                Code.Function function = program.functions().get(i);
                type.withMethodBody(name(i), signature(function), ClassFile.ACC_STATIC,
                        out -> new Compiler(program, function, out).steps(function.body()));
            }
        });
    }

    /** Not the name from the script: whatever people call their functions, it can't get in our way. */
    static String name(int function) {
        return "f" + function;
    }

    private static MethodTypeDesc signature(Code.Function function) {
        List<ClassDesc> parameters = function.parameters().stream().map(type -> describe(type.java)).toList();
        return MethodTypeDesc.of(describe(function.result().java), parameters).insertParameterTypes(0, MACHINE);
    }

    private static ClassDesc describe(Class<?> type) {
        return type.describeConstable().orElseThrow();
    }

    private static TypeKind kind(Type type) {
        return TypeKind.from(type.java);
    }

    private void steps(List<Code.Step> steps) {
        steps.forEach(this::step);
    }

    private void step(Code.Step step) {
        switch (step) {
            case Code.Store(int slot, var value) -> {
                value(value);
                out.storeLocal(kind(value.type()), places[slot]);
            }
            case Code.If(var condition, var then, var otherwise) -> {
                Label toOtherwise = out.newLabel();
                Label end = out.newLabel();
                value(condition);
                out.ifeq(toOtherwise);
                steps(then);
                if (!Checker.alwaysReturns(then)) {
                    out.goto_(end);
                }
                out.labelBinding(toOtherwise);
                steps(otherwise);
                out.labelBinding(end);
            }
            case Code.While(var condition, var body, int line) -> {
                Label start = out.newLabel();
                Label end = out.newLabel();
                out.labelBinding(start);
                value(condition);
                out.ifeq(end);
                out.aload(0).lconst_1().loadConstant(line);
                machine("burn", VOID, LONG, INT);
                steps(body);
                if (!Checker.alwaysReturns(body)) {
                    out.goto_(start);
                }
                out.labelBinding(end);
            }
            case Code.Return(var value) -> {
                value(value);
                out.return_(kind(value.type()));
            }
            case Code.Do(var value) -> {
                value(value);
                if (kind(value.type()).slotSize() == 2) {
                    out.pop2();
                } else {
                    out.pop();
                }
            }
        }
    }

    /** Calls a method of the Machine that lies on the stack below the arguments. */
    private void machine(String name, ClassDesc result, ClassDesc... parameters) {
        out.invokevirtual(MACHINE, name, MethodTypeDesc.of(result, parameters));
    }

    /** Leaves the value on the stack. */
    private void value(Code.Value value) {
        switch (value) {
            case Code.Constant(_, Boolean truth) -> out.loadConstant(truth ? 1 : 0);
            case Code.Constant(_, Long number) -> out.loadConstant(number.longValue());
            case Code.Constant(_, var text) -> out.loadConstant((String) text);
            case Code.Local(Type type, int slot) -> out.loadLocal(kind(type), places[slot]);
            case Code.Compute(var how, var left, var right, int line) -> {
                value(left);
                value(right);
                out.loadConstant(line);
                out.invokestatic(MACHINE, how.name().toLowerCase(Locale.ROOT), MethodTypeDesc.of(LONG, LONG, LONG, INT));
            }
            case Code.Join(var left, var right, int line) -> {
                out.aload(0);
                value(left);
                value(right);
                out.loadConstant(line);
                machine("join", STRING, STRING, STRING, INT);
            }
            case Code.Compare compare -> compare(compare);
            case Code.Both(boolean isAnd, var left, var right) -> {
                Label end = out.newLabel();
                value(left);
                out.dup();
                if (isAnd) {
                    out.ifeq(end);
                } else {
                    out.ifne(end);
                }
                out.pop();
                value(right);
                out.labelBinding(end);
            }
            case Code.Not(var inner) -> {
                value(inner);
                out.iconst_1().ixor();
            }
            case Code.Length(var text) -> {
                value(text);
                out.invokevirtual(STRING, "length", MethodTypeDesc.of(INT)).i2l();
            }
            case Code.AsText(var number, int line) -> {
                out.aload(0);
                value(number);
                out.loadConstant(line);
                machine("asText", STRING, LONG, INT);
            }
            case Code.Ask(Type type, int gate, var arguments, int line) -> {
                out.aload(0).loadConstant(gate).loadConstant(arguments.size()).anewarray(ConstantDescs.CD_Object);
                for (int i = 0; i < arguments.size(); i++) {
                    out.dup().loadConstant(i);
                    value(arguments.get(i));
                    box(arguments.get(i).type());
                    out.aastore();
                }
                out.loadConstant(line);
                machine("ask", ConstantDescs.CD_Object, INT, ConstantDescs.CD_Object.arrayType(), INT);
                unbox(type);
            }
            case Code.Call(_, int function, var arguments, int line) -> {
                out.aload(0);
                arguments.forEach(this::value);
                Code.Function called = program.functions().get(function);
                out.aload(0).loadConstant(called.depth()).loadConstant(line);
                machine("enter", VOID, INT, INT);
                out.invokestatic(SELF, name(function), signature(called));
                out.aload(0).loadConstant(called.depth());
                machine("leave", VOID, INT);
            }
        }
    }

    private void box(Type type) {
        switch (type) {
            case NUM -> out.invokestatic(ConstantDescs.CD_Long, "valueOf", MethodTypeDesc.of(ConstantDescs.CD_Long, LONG));
            case BOOL -> out.invokestatic(ConstantDescs.CD_Boolean, "valueOf", MethodTypeDesc.of(ConstantDescs.CD_Boolean, ConstantDescs.CD_boolean));
            case TEXT -> { }
        }
    }

    private void unbox(Type type) {
        switch (type) {
            case NUM -> out.checkcast(ConstantDescs.CD_Long).invokevirtual(ConstantDescs.CD_Long, "longValue", MethodTypeDesc.of(LONG));
            case BOOL -> out.checkcast(ConstantDescs.CD_Boolean).invokevirtual(ConstantDescs.CD_Boolean, "booleanValue", MethodTypeDesc.of(ConstantDescs.CD_boolean));
            case TEXT -> out.checkcast(STRING);
        }
    }

    private void compare(Code.Compare compare) {
        Type type = compare.left().type();
        if (type == Type.TEXT) {
            out.aload(0);
        }
        value(compare.left());
        value(compare.right());
        switch (type) {
            case TEXT -> {
                out.loadConstant(compare.line());
                machine("same", ConstantDescs.CD_boolean, STRING, STRING, INT);
                out.iconst_1();
                out.isub();                         // 0 if they're the same, like the two others
            }
            case NUM -> out.lcmp();
            case BOOL -> out.isub();
        }
        Opcode jump = switch (compare.how()) {
            case EQUAL -> Opcode.IFEQ;
            case NOT_EQUAL -> Opcode.IFNE;
            case LESS -> Opcode.IFLT;
            case LESS_OR_EQUAL -> Opcode.IFLE;
            case GREATER -> Opcode.IFGT;
            case GREATER_OR_EQUAL -> Opcode.IFGE;
        };
        out.ifThenElse(jump, yes -> yes.iconst_1(), no -> no.iconst_0());
    }
}
```
:::

:::solution src/main/java/kilnscript/core/Host.java
```java
package kilnscript.core;

import java.util.List;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;

/** Everything from the outside world that a script may use. What isn't in here doesn't exist for it. */
public final class Host {
    public static final Host NOTHING = new Host(List.of());

    /** One gate: a function that's written in Java, with its price in fuel. The action gets values of exactly these types. */
    public record Gate(String name, List<Type> parameters, Type result, int price, Function<List<Object>, Object> action) {
        public Gate {
            if (!name.matches("[a-z][a-z0-9_]{0,29}") || price < 1) {
                throw new IllegalArgumentException("a gate needs a simple name and a price");
            }
            parameters = List.copyOf(parameters);
        }
    }

    private final List<Gate> gates;

    private Host(List<Gate> gates) {
        this.gates = gates;
    }

    public static Host of(Gate... gates) {
        Set<String> names = List.of(gates).stream().map(Gate::name).collect(Collectors.toSet());
        if (names.size() != gates.length) {
            throw new IllegalArgumentException("two gates have the same name");
        }
        return new Host(List.of(gates));
    }

    List<Gate> gates() {
        return gates;
    }

    int find(String name) {
        return gates.stream().map(Gate::name).toList().indexOf(name);
    }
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
            case Code.Ask(_, int gate, var arguments, int line) -> machine.ask(gate, arguments.stream().map(each -> value(each, slots)).toArray(), line);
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

import java.util.List;

/** What a running script can use up, and everything it does that can go wrong. There's a new one for each run. */
public final class Machine {
    /** All the calls that are open at the same time, each with everything that's nested in it. */
    static final int MAX_DEPTH = 500;

    private long fuel;
    private int depth;
    private Host host = Host.NOTHING;

    public Machine(long fuel) {
        this.fuel = fuel;
    }

    /** Before each run: the gates that this script was checked with, and no others. */
    void connect(Host host) {
        this.host = host;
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

    /** The price first. Then the answer, which has to have the type that was promised, and is paid for by its length. */
    Object ask(int number, Object[] arguments, int line) {
        Host.Gate gate = host.gates().get(number);
        burn(gate.price(), line);
        Object answer = gate.action().apply(List.of(arguments));
        if (!gate.result().fits(answer)) {
            throw new IllegalStateException("the gate " + gate.name() + " has to give a " + gate.result());
        }
        if (answer instanceof String text) {
            burn(text.length(), line);
        }
        return answer;
    }

    static long compute(Code.Arithmetic how, long a, long b, int line) {
        return switch (how) {
            case ADD -> add(a, b, line);
            case SUBTRACT -> subtract(a, b, line);
            case MULTIPLY -> multiply(a, b, line);
            case DIVIDE -> divide(a, b, line);
            case REMAINDER -> remainder(a, b, line);
        };
    }

    static long add(long a, long b, int line) {
        long sum = a + b;
        if (((a ^ sum) & (b ^ sum)) < 0) {      // the sign is one that neither of them had
            throw new Stopped(Stopped.Why.TOO_LARGE, line);
        }
        return sum;
    }

    static long subtract(long a, long b, int line) {
        long difference = a - b;
        if (((a ^ b) & (a ^ difference)) < 0) {
            throw new Stopped(Stopped.Why.TOO_LARGE, line);
        }
        return difference;
    }

    static long multiply(long a, long b, int line) {
        long product = a * b;
        if (Math.multiplyHigh(a, b) != product >> 63) {
            throw new Stopped(Stopped.Why.TOO_LARGE, line);
        }
        return product;
    }

    static long divide(long a, long b, int line) {
        if (b == 0) {
            throw new Stopped(Stopped.Why.DIVIDED_BY_ZERO, line);
        }
        if (a == Long.MIN_VALUE && b == -1) {
            throw new Stopped(Stopped.Why.TOO_LARGE, line);
        }
        return a / b;
    }

    static long remainder(long a, long b, int line) {
        if (b == 0) {
            throw new Stopped(Stopped.Why.DIVIDED_BY_ZERO, line);
        }
        return a % b;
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

:::solution src/main/java/kilnscript/core/Script.java
```java
package kilnscript.core;

import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/** A script that's ready to run. It never changes, so any number of threads can use it at the same time. */
public final class Script {
    private final Code.Program program;
    private final Host host;
    private final List<MethodHandle> functions;

    private Script(Code.Program program, Host host, List<MethodHandle> functions) {
        this.program = program;
        this.host = host;
        this.functions = functions;
    }

    public static Script compile(String source) throws ScriptError {
        return compile(source, Host.NOTHING);
    }

    public static Script compile(String source, Host host) throws ScriptError {
        Code.Program program = Checker.check(source, host);
        Optional<byte[]> bytes = Compiler.compile(program);
        return new Script(program, host, bytes.isPresent() ? load(program, bytes.get()) : List.of());
    }

    private static List<MethodHandle> load(Code.Program program, byte[] bytes) {
        try {
            MethodHandles.Lookup compiled = MethodHandles.lookup().defineHiddenClass(bytes, true);
            List<MethodHandle> functions = new ArrayList<>();
            for (int i = 0; i < program.functions().size(); i++) {
                Code.Function function = program.functions().get(i);
                MethodType type = MethodType.methodType(function.result().java, function.parameters().stream().<Class<?>>map(each -> each.java).toList())
                        .insertParameterTypes(0, Machine.class);
                functions.add(compiled.findStatic(compiled.lookupClass(), Compiler.name(i), type));
            }
            return List.copyOf(functions);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("our own class doesn't fit", e);
        }
    }

    /** Numbers are Long, texts are String, and true and false are Boolean. */
    public Object call(String name, long fuel, Object... arguments) {
        return call(name, new Machine(fuel), arguments);
    }

    public Object call(String name, Machine machine, Object... arguments) {
        if (functions.isEmpty()) {
            return callSlowly(name, machine, arguments);
        }
        int number = find(name, arguments);
        machine.connect(host);
        machine.enter(program.functions().get(number).depth(), 0);
        List<Object> all = new ArrayList<>(List.of(arguments));
        all.addFirst(machine);
        try {
            return functions.get(number).invokeWithArguments(all);
        } catch (RuntimeException | Error e) {
            throw e;
        } catch (Throwable e) {
            throw new IllegalStateException("a script can't throw this", e);
        }
    }

    /** The same with the judge, who walks through the tree. */
    public Object callSlowly(String name, Machine machine, Object... arguments) {
        machine.connect(host);
        return new Interpreter(program, machine).call(find(name, arguments), List.of(arguments), 0);
    }

    private int find(String name, Object[] arguments) {
        for (int i = 0; i < program.functions().size(); i++) {
            Code.Function function = program.functions().get(i);
            if (function.name().equals(name)) {
                check(function, arguments);
                return i;
            }
        }
        throw new IllegalArgumentException("there's no function " + name);
    }

    private static void check(Code.Function function, Object[] arguments) {
        boolean fits = arguments.length == function.parameters().size();
        for (int i = 0; fits && i < arguments.length; i++) {
            fits = function.parameters().get(i).fits(arguments[i]);
        }
        if (!fits) {
            throw new IllegalArgumentException(function.name() + " takes " + function.parameters());
        }
    }

    /** The types of the values that a function takes. */
    public List<Type> parameters(String name) {
        return program.functions().stream().filter(function -> function.name().equals(name)).findFirst()
                .orElseThrow(() -> new IllegalArgumentException("there's no function " + name)).parameters();
    }
}
```
:::

:::solution src/main/java/kilnscript/core/Type.java
```java
package kilnscript.core;

import java.lang.invoke.MethodType;
import java.util.Arrays;
import java.util.Locale;

/** Every value is one of these. In Java, they're a long, a boolean and a String. */
public enum Type {
    NUM(long.class), BOOL(boolean.class), TEXT(String.class);

    final Class<?> java;

    Type(Class<?> java) {
        this.java = java;
    }

    /** False for null, too. */
    boolean fits(Object value) {
        return MethodType.methodType(java).wrap().returnType().isInstance(value);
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

:::solution src/test/java/kilnscript/ScriptMaker.java
```java
package kilnscript;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import kilnscript.core.Host;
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
    private final List<Host.Gate> gates;

    private ScriptMaker(long seed, List<Host.Gate> gates) {
        random = new Random(seed);
        this.gates = gates;
    }

    public static String write(long seed, Host.Gate... gates) {
        ScriptMaker maker = new ScriptMaker(seed, List.of(gates));
        maker.functions.add(new Function("main", List.of(Type.NUM, Type.TEXT, Type.BOOL), Type.TEXT));
        for (int i = maker.random.nextInt(4); i > 0; i--) {
            List<Type> parameters = maker.random.ints(maker.random.nextInt(4), 0, TYPES.length).mapToObj(type -> TYPES[type]).toList();
            maker.functions.add(new Function("g" + i, parameters, maker.type()));
        }
        maker.gates.forEach(gate -> maker.functions.add(new Function(gate.name(), gate.parameters(), gate.result())));
        maker.functions.stream().filter(function -> !function.name().startsWith("gate")).forEach(maker::function);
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

import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.stream.LongStream;
import kilnscript.core.Host;
import kilnscript.core.Script;
import kilnscript.core.Type;
import org.junit.jupiter.api.Test;

/** Two ways to run a script that must never differ: not in the result, not in the reason for a stop, and not in the fuel. */
class TwinTest {
    private static final Host.Gate[] GATES = {
        new Host.Gate("gate_sum", List.of(Type.NUM, Type.NUM), Type.NUM, 3, values -> (long) values.get(0) ^ (long) values.get(1)),
        new Host.Gate("gate_twice", List.of(Type.TEXT, Type.BOOL), Type.TEXT, 5, values -> values.get(0) + "" + values.get(1)),
        new Host.Gate("gate_not", List.of(Type.BOOL), Type.BOOL, 1, values -> !(boolean) values.get(0)),
    };

    private static String outcome(long seed) {
        String source = ScriptMaker.write(seed, GATES);
        try {
            ScriptTest.Outcome outcome = ScriptTest.runBoth(Script.compile(source, Host.of(GATES)), "main", seed % 10, "text", seed % 2 == 0);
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

:::solution src/test/java/kilnscript/core/CageTest.java
```java
package kilnscript.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.lang.classfile.ClassFile;
import java.lang.classfile.CodeElement;
import java.lang.classfile.MethodModel;
import java.lang.classfile.constantpool.ClassEntry;
import java.lang.classfile.instruction.FieldInstruction;
import java.lang.classfile.instruction.InvokeDynamicInstruction;
import java.lang.classfile.instruction.InvokeInstruction;
import java.lang.management.ClassLoadingMXBean;
import java.lang.management.ManagementFactory;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import kilnscript.ScriptMaker;
import org.junit.jupiter.api.Test;

/** Looks at the finished classes, not at the compiler's good intentions. */
class CageTest {
    private static final Host HOST = Host.of(
            new Host.Gate("gate_price", List.of(Type.TEXT), Type.NUM, 10, values -> (long) values.getFirst().toString().length()),
            new Host.Gate("gate_open", List.of(Type.BOOL), Type.BOOL, 10, values -> values.getFirst()),
            new Host.Gate("gate_name", List.of(Type.NUM, Type.BOOL), Type.TEXT, 10, values -> "x".repeat(Math.clamp((long) values.getFirst(), 0, 1_000))));

    /** Everything that a compiled script may call, for ever. A new line here needs a good reason. */
    private static final Set<String> ALLOWED = Set.of(
            "kilnscript/core/Machine.add", "kilnscript/core/Machine.subtract", "kilnscript/core/Machine.multiply",
            "kilnscript/core/Machine.divide", "kilnscript/core/Machine.remainder", "kilnscript/core/Machine.join",
            "kilnscript/core/Machine.same", "kilnscript/core/Machine.asText", "kilnscript/core/Machine.burn",
            "kilnscript/core/Machine.enter", "kilnscript/core/Machine.leave", "kilnscript/core/Machine.ask",
            "java/lang/String.length", "java/lang/Long.valueOf", "java/lang/Long.longValue",
            "java/lang/Boolean.valueOf", "java/lang/Boolean.booleanValue");

    private static void collect(byte[] bytes, Set<String> calls) {
        for (MethodModel method : ClassFile.of().parse(bytes).methods()) {
            for (CodeElement element : method.code().orElseThrow()) {
                if (element instanceof InvokeInstruction call) {
                    ClassEntry owner = call.owner();
                    if (!owner.asInternalName().equals("kilnscript/core/Compiled")) {
                        calls.add(owner.asInternalName() + "." + call.name().stringValue());
                    }
                }
                assertFalse(element instanceof FieldInstruction || element instanceof InvokeDynamicInstruction, element.toString());
            }
        }
    }

    @Test
    void noScriptCallsAnythingElse() throws ScriptError {
        Set<String> calls = new TreeSet<>();
        for (long seed = 0; seed < 5_000; seed++) {
            String source = ScriptMaker.write(seed, HOST.gates().toArray(Host.Gate[]::new));
            Compiler.compile(Checker.check(source, HOST)).ifPresent(bytes -> collect(bytes, calls));
        }
        assertEquals(new TreeSet<>(ALLOWED), calls);
    }

    @Test
    void whatIsNotOnTheListDoesNotExist() throws ScriptError {
        String script = "fn f() -> num { return gate_price(\"abc\"); }";
        assertEquals(3L, Script.compile(script, HOST).call("f", 100));
        assertEquals("I don't know a function gate_price", assertThrows(ScriptError.class, () -> Script.compile(script)).getMessage());
        assertThrows(ScriptError.class, () -> Script.compile("fn gate_price(s: text) -> num { return 0; }", HOST));
    }

    @Test
    void aGateIsNotForFree() throws ScriptError {
        Script script = Script.compile("fn f() -> num { let n = 0; while true { gate_name(1000, true); n = n + 1; } return n; }", HOST);
        assertEquals(Stopped.Why.OUT_OF_FUEL, assertThrows(Stopped.class, () -> script.call("f", 100_000)).why());
    }

    @Test
    void aGateThatLiesIsNoticed() throws ScriptError {
        Host broken = Host.of(new Host.Gate("answer", List.of(), Type.NUM, 1, _ -> 42));        // an Integer, not a Long
        Script script = Script.compile("fn f() -> num { return answer(); }", broken);
        assertEquals("the gate answer has to give a num", assertThrows(IllegalStateException.class, () -> script.call("f", 100)).getMessage());
    }

    @Test
    void oneScriptForManyThreads() throws Exception {
        Script script = Script.compile("fn sum(n: num) -> num { let s = 0; while n > 0 { s = s + n; n = n - 1; } return s; }");
        List<Future<Object>> results = new ArrayList<>();
        try (ExecutorService threads = Executors.newFixedThreadPool(8)) {
            for (long n = 0; n < 2_000; n++) {
                long limit = n;
                results.add(threads.submit(() -> script.call("sum", limit + 1, limit)));
            }
        }
        for (int n = 0; n < results.size(); n++) {
            assertEquals((long) n * (n + 1) / 2, results.get(n).get());
        }
    }

    @Test
    void forgottenScriptsLeaveNothingBehind() throws Exception {
        ClassLoadingMXBean classes = ManagementFactory.getClassLoadingMXBean();
        long before = classes.getUnloadedClassCount();
        for (int i = 0; i < 500; i++) {
            Script.compile("fn f() -> num { return " + i + "; }");
        }
        for (int i = 0; i < 50 && classes.getUnloadedClassCount() < before + 400; i++) {
            System.gc();
            Thread.sleep(10);
        }
        assertTrue(classes.getUnloadedClassCount() >= before + 400);
    }
}
```
:::

## Self-check

**Q1.** What was wrong with `{user.name}` through reflection?

:::answer
It opened every method of every object, and `getClass()` leads from the user to the rest of the program. Nobody had decided to allow that. It was simply never forbidden.
:::

**Q2.** Why does the cage test look at compiled classes and not at the compiler?

:::answer
The promise is about what runs. Reading the compiler tells you what it's meant to do. The finished class shows what it does.
:::

**Q3.** Why does a gate need a price?

:::answer
A call of a gate can cost much more than a step of a script. Without a price, a script could cause endless work with a small tank.
:::

## Checkpoint

Level 3 is done. You've built an engine: something that others import, with promises you've tested. In level 4, it gets lonely at the top. **forgequorum** is a ledger on several machines, and some of them lie. No single one can be believed, and still the result has to be right. Next: [a ledger nobody can bend](/tracks/java-full-scale/f4-1-ledger).
