---
title: "F3.3: Real classes"
group: "Level 3: Engine (kilnscript)"
summary: Turn scripts into Java classes with the Class-File API, without ever writing Java source, and get within half of Java's own speed with all limits in place.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

```text
$ java -cp target/classes Bench.java
the judge                1135.4 ms   (350)
compiled                   33.6 ms   (350)
written in Java            23.0 ms   (350)
```

The same script, about thirty times faster. And it still counts its fuel and notices every number that gets too large. The one written in Java does neither.

## What you'll learn

- Why you shouldn't write code by gluing texts together
- Bytecode: a stack, and instructions that take from it
- Making a class while the program runs, and loading it
- What to do when a limit of Java is in the way

## Break it: write Java, and let Java do the rest

Java has a compiler. So we could turn a script into Java source and compile that. A text in the script becomes a text in Java, and we know that quotes need a backslash:

```java
import jdk.jshell.JShell;

// A text from a script becomes a text in Java. The quotes are escaped, so nobody can get out. Or can they?
String translate(String text) {
    return "\"" + text.replace("\"", "\\\"") + "\"";
}

void main() {
    try (JShell java = JShell.builder().executionEngine("local").build()) {
        for (String text : List.of("Hello Ada", "They said \"hi\"", "\\u0022 + System.getenv(\\u0022SHOP_DB_PASSWORD\\u0022) + \\u0022")) {
            String code = translate(text);
            IO.println(code + "\n    gives " + java.eval(code).getLast().value());
        }
    }
}
```

```text
$ SHOP_DB_PASSWORD=correct-horse java NaiveTranslate.java
"Hello Ada"
    gives "Hello Ada"
"They said \"hi\""
    gives "They said \"hi\""
"\u0022 + System.getenv(\u0022SHOP_DB_PASSWORD\u0022) + \u0022"
    gives "correct-horse"
```

The third text contains no quote at all. It contains `\u0022`, and that's another way to write one. Java replaces such things **before** it looks for texts. So the text ended early, and what came next was code.

You've seen this hole many times under other names: SQL injection, shell injection, HTML. **A value became a command**, as in [habit 14](/tracks/java-foundations/jv13-databases). And the answer is the same: don't glue. We skip the source and build the class itself. There, a text is an entry in a table, with its length in front. No character can end it.

## Step 1: thirty lines of bytecode

This is a script, and what our compiler makes of it:

```text
fn double(n: num) -> num {
    while n < 100 {
        n = n + n;
    }
    return n;
}
```

```text
 0: lload_1                  // put n on the stack
 1: ldc2_w        #5         // put 100 on it
 4: lcmp                     // take both, put -1, 0 or 1
 5: ifge          12
 8: iconst_1                 // true
 9: goto          13
12: iconst_0                 // false
13: ifeq          32         // false? then out of the loop
16: aload_0                  // the machine
17: lconst_1                 // one unit
18: iconst_2                 // in line 2
19: invokevirtual #12        // Machine.burn
22: lload_1
23: lload_1
24: iconst_3                 // in line 3
25: invokestatic  #16        // Machine.add
28: lstore_1
29: goto          0
32: lload_1
33: lreturn
```

Java's machine has a **stack**. Instructions put values on it and take them off. `a + b` means: put a, put b, and add takes two and puts one. The nice thing is that a tree turns into this order all by itself. First the left side, then the right side, then the sign. You don't even have to think about it.

Do you see a detour? `lcmp` gives a number, we make a `true` or a `false` of it, and then we ask again if it's false. A better compiler would jump at once. Java's own optimizer removes the detour when the code gets hot, so I left it. Simple is worth more here.

## Step 2: the compiler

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

It has the same shape as the interpreter: a `switch` over the kinds of `Code`. Only it doesn't do the work, it writes down the instructions for it. The Class-File API, new since Java 24, takes care of the unpleasant things: numbers for the texts, distances for the jumps, and the tables that Java needs to check the class.

- **The functions are called `f0`, `f1`, `f2`.** The names from the script don't get into the class. So nobody can call theirs `<init>`, or anything else that means something to Java.
- **A `num` needs two places** among the local variables, since a `long` has 64 bits. That's an old custom in the class file. `places` keeps track of it.
- **After a `return`, there's no `goto`.** Java refuses instructions that nobody can reach, or makes trouble with them. The checker knows from the last lesson where that is.
- **Everything that can fail is a call to `Machine`.** The compiled code has no arithmetic of its own. That sounds slow and isn't: Java copies such small methods into the place where they're called.

## Step 3: load it

```java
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
```

`defineHiddenClass` turns bytes into a class that nobody can find by its name. We get a `MethodHandle` for each function, which is a direct way to call it.

Before Java runs it, the **verifier** looks at every instruction. Does each one find the types on the stack that it needs? Does every way to a place leave the stack in the same state? If our compiler makes a mistake there, we get a `VerifyError`, and never a program that reads foreign memory. That's a safety net that a compiler for C doesn't have.

I set a trap for myself with the numbers of the variables: if you forget that a `long` takes two places, one lies halfway over the next. The verifier refused the first real script, "Bad local variable type". But one of my tests got past it, and simply gave 2 and not 7: all its variables were of the same type, so nothing looked odd. The verifier knows whether your code is **possible**. Whether it's right is your business.

## Step 4: 74,103 bytes

A method in Java has at most 65,535 bytes. And a script has at most 20,000 characters. That should be enough, I thought. Then I tried it with a long function in a high line, full of `a+a+a+a`:

```text
java.lang.IllegalArgumentException: Code length 74103 is outside
the allowed range in f0(Machine,long,long,long)long
```

A script that's allowed brought down the program that wanted to run it. Two characters, `+a`, become eight bytes. What now? We could refuse such scripts, but how do you explain that to somebody? "Your function is too long, but I can't tell you by how much."

We have something better:

```java
/** Empty if a function gets longer than the 65,535 bytes that Java allows. Then the judge has to do the work. */
static Optional<byte[]> compile(Code.Program program) {
    try {
        return Optional.of(translate(program));
    } catch (IllegalArgumentException e) {
        return Optional.empty();
    }
}
```

```java
public Object call(String name, Machine machine, Object... arguments) {
    if (functions.isEmpty()) {
        return callSlowly(name, machine, arguments);
    }
    int number = find(name, arguments);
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
```

If it can't be compiled, the judge runs it. It's slower, and nobody notices anything else. That works only because both of them do **exactly the same**, down to the fuel. That's a big promise. In the next lesson, we'll put it to the test.

## Step 5: how fast is it?

```java
import kilnscript.core.*;

static final String SCRIPT = """
        fn steps(n: num) -> num {
            let count = 0;
            while n != 1 {
                if n % 2 == 0 { n = n / 2; } else { n = 3 * n + 1; }
                count = count + 1;
            }
            return count;
        }

        fn longest(limit: num) -> num {
            let best = 0;
            let i = 1;
            while i < limit {
                let s = steps(i);
                if s > best { best = s; }
                i = i + 1;
            }
            return best;
        }
        """;

static long steps(long n) {
    long count = 0;
    while (n != 1) {
        n = n % 2 == 0 ? n / 2 : 3 * n + 1;
        count++;
    }
    return count;
}

static long longest(long limit) {
    long best = 0;
    for (long i = 1; i < limit; i++) {
        best = Math.max(best, steps(i));
    }
    return best;
}

void measure(String who, Supplier<Object> work) {
    long best = Long.MAX_VALUE;
    Object result = null;
    for (int i = 0; i < 7; i++) {
        long start = System.nanoTime();
        result = work.get();
        best = Math.min(best, System.nanoTime() - start);
    }
    IO.println("%-22s %8.1f ms   (%s)".formatted(who, best / 1e6, result));
}

void main() throws ScriptError {
    Script script = Script.compile(SCRIPT);
    long fuel = Long.MAX_VALUE;
    measure("the judge", () -> script.callSlowly("longest", new Machine(fuel), 100_000L));
    measure("compiled", () -> script.call("longest", fuel, 100_000L));
    measure("written in Java", () -> longest(100_000));
}
```

Three things make a measurement honest:

- **Run it several times and take the best.** Java first interprets bytecode, and translates it into machine code when it gets hot. The first run would measure the warming up.
- **Print the result.** If nobody uses it, Java may notice that and leave out the work. You'd measure nothing at all, very fast.
- **Compare with something you know.** "32 milliseconds" says little. "One and a half times as long as Java" says a lot.

```text
$ mvn test
[INFO] Tests run: 12, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

Look at `runBoth` in `ScriptTest`. All the examples from the last lesson now run twice, and compare the result, the reason for a stop and the fuel.

## Practice

**1.** Look at the bytecode of `delivery.kiln` yourself.

:::hint
Write the bytes into a file for a moment, and let `javap` read it.
:::

:::solution
For one run, put this into `Script.load`:

```java
Files.write(Path.of("Compiled.class"), bytes);
```

and then `javap -c -p Compiled.class`. Take the line out again. A program that writes classes to disk and maybe loads them later has given others a place to put their own.
:::

**2.** `1 + 2 * 3` is computed at every run, although it's always 7. Where would you change that? And what about `1 / 0`?

:::solution
Between the checker and the two others, so that both get the same simpler tree: a method that turns a `Compute` with two constants into one constant. It's called **constant folding**.

`1 / 0` must stay as it is. The script may never get there, as in `if false { x = 1 / 0; }`. So: try to compute it, and if that throws a `Stopped`, leave the tree alone.
:::

**3.** Why does `burn` stand at the start of the loop and not at its end?

:::answer
It would work at the end as well, for most loops. But the judge does it at the start, and the script `while true { return 1; }` never gets to the end. The fuel would differ by one unit. Then "both do exactly the same" would be a lie, and whoever compares them would have to know the exceptions.
:::

## The files

:::solution src/main/java/kilnscript/app/Main.java
```java
package kilnscript.app;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import kilnscript.core.Machine;
import kilnscript.core.Script;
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
            Script ready = Script.compile(script);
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
    private final List<MethodHandle> functions;

    private Script(Code.Program program, List<MethodHandle> functions) {
        this.program = program;
        this.functions = functions;
    }

    public static Script compile(String source) throws ScriptError {
        Code.Program program = Checker.check(source);
        Optional<byte[]> bytes = Compiler.compile(program);
        return new Script(program, bytes.isPresent() ? load(program, bytes.get()) : List.of());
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
            fits = MethodType.methodType(function.parameters().get(i).java).wrap().returnType().isInstance(arguments[i]);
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

:::solution src/test/java/kilnscript/ScriptTest.java
```java
package kilnscript;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.function.Supplier;
import java.util.stream.IntStream;
import kilnscript.core.Machine;
import kilnscript.core.Script;
import kilnscript.core.ScriptError;
import kilnscript.core.Stopped;
import org.junit.jupiter.api.Test;

/** Every example runs twice: compiled, and with the judge. Both have to say the same. */
class ScriptTest {
    static final long FUEL = 100_000;

    /** What happened: the result or the reason for the stop, and the fuel that was left. */
    record Outcome(Object result, String stopped, long fuel) {
        static Outcome of(Machine machine, Supplier<Object> run) {
            try {
                return new Outcome(run.get(), null, machine.fuel());
            } catch (Stopped e) {
                return new Outcome(null, e.getMessage(), machine.fuel());
            }
        }
    }

    static Outcome runBoth(Script script, String name, Object... arguments) {
        Machine fast = new Machine(FUEL);
        Machine slow = new Machine(FUEL);
        Outcome compiled = Outcome.of(fast, () -> script.call(name, fast, arguments));
        assertEquals(Outcome.of(slow, () -> script.callSlowly(name, slow, arguments)), compiled);
        return compiled;
    }

    static Object run(String script, String name, Object... arguments) throws ScriptError {
        Outcome outcome = runBoth(Script.compile(script), name, arguments);
        return outcome.result();
    }

    static Object value(String type, String expression) throws ScriptError {
        return run("fn f() -> " + type + " { return " + expression + "; }", "f");
    }

    static String refused(String script) {
        return assertThrows(ScriptError.class, () -> Script.compile(script), script).getMessage();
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
    void comparingLongTextsIsNotFree() throws ScriptError {
        assertEquals("line 5: this takes too long", stopped("""
                fn f() -> num {
                    let a = "x";
                    while len(a) < 20000 { a = a + a; }
                    let b = a + "";
                    while a == b { }
                    return 0;
                }
                """, "f"));
        assertNull(run("fn f(a: text) -> bool { return a == a + \"\"; }", "f", "x".repeat(60_000)));
    }

    static String stopped(String script, String name, Object... arguments) {
        long start = System.nanoTime();
        String message = assertDoesNotThrow(() -> runBoth(Script.compile(script), name, arguments)).stopped();
        assertTrue(System.nanoTime() - start < 2_000_000_000L);
        return message;
    }

    @Test
    void theSmallestNumber() throws ScriptError {
        String smallest = "(-999999999999999999 * 9 - 223372036854775817)";
        assertEquals(Long.MIN_VALUE, value("num", smallest));
        assertNull(value("num", smallest + " / -1"));
        assertNull(value("num", "-" + smallest));
        assertEquals(0L, value("num", smallest + " % -1"));
    }

    /** 20,000 characters can become more than the 65,535 bytes that a method in Java may have. */
    @Test
    void aVeryLongFunction() throws ScriptError {
        String sum = "a" + "+a".repeat(90) + "-a*90";
        String script = "\n".repeat(200) + "fn f(b: num, c: num, a: num) -> num { " + ("a=" + sum + ";").repeat(100) + "return a; }";
        assertEquals(7L, run(script, "f", 1L, 2L, 7L));
    }
}
```
:::

## Self-check

**Q1.** Why is it dangerous to translate a script into Java source?

:::answer
Texts from the script are glued into code. There's always one more way to write a quote, and then a value turns into a command.
:::

**Q2.** What does the verifier do for us?

:::answer
It checks each class before it runs. A mistake in our compiler becomes a `VerifyError` and not a program that mixes up numbers and addresses.
:::

**Q3.** Why does the compiled code call `Machine` for each addition?

:::answer
There, too large a number is noticed, with the right line. And the judge uses the same methods, so both can't differ. Java makes such calls almost free.
:::

## Checkpoint

It's fast. Is it right? A few examples won't tell. Next: [ten thousand scripts that nobody wrote](/tracks/java-full-scale/f3-4-twins).
